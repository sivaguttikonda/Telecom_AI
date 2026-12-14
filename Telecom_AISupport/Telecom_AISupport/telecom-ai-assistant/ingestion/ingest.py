import argparse
import asyncio
import hashlib
import json
import re
from datetime import date

import httpx
from pydantic import BaseModel, ValidationError

from backend.config import AzureOpenAISettings, AzureSearchIngestionSettings
from ingestion.knowledge import load_documents
from ingestion.prepare import PublishedUnit, embed_units, select_publishable_units

SEARCH_API_VERSION = "2025-09-01"
UPLOAD_BATCH_SIZE = 16


class IndexingResult(BaseModel):
    key: str
    status: bool
    statusCode: int


class IndexingResponse(BaseModel):
    value: list[IndexingResult]


def field(name: str, data_type: str = "Edm.String", **attributes: object) -> dict:
    return {
        "name": name,
        "type": data_type,
        "searchable": False,
        "filterable": False,
        "sortable": False,
        "facetable": False,
        "retrievable": True,
        **attributes,
    }


def index_definition(index_name: str, dimensions: int) -> dict:
    return {
        "name": index_name,
        "fields": [
            field("id", key=True, filterable=True),
            field("document_id", filterable=True),
            field("version", "Edm.Int32", filterable=True),
            field("unit_id", filterable=True),
            field("title", searchable=True),
            field("category", filterable=True),
            field("question", searchable=True),
            field("answer", searchable=True),
            field("approval_status", filterable=True),
            field("effective_from", "Edm.DateTimeOffset", filterable=True),
            field("effective_until", "Edm.DateTimeOffset", filterable=True),
            field("service_scopes", "Collection(Edm.String)", filterable=True),
            field("source_path"),
            field("source_publisher"),
            field("is_synthetic", "Edm.Boolean", filterable=True),
            field(
                "embedding",
                "Collection(Edm.Single)",
                searchable=True,
                retrievable=False,
                dimensions=dimensions,
                vectorSearchProfile="telecom-cosine",
            ),
        ],
        "vectorSearch": {
            "algorithms": [
                {"name": "telecom-hnsw", "kind": "hnsw", "hnswParameters": {"metric": "cosine"}}
            ],
            "profiles": [{"name": "telecom-cosine", "algorithm": "telecom-hnsw"}],
        },
    }


def search_document(item: PublishedUnit) -> dict:
    document, unit = item.document, item.unit
    identity = json.dumps([document.document_id, document.version, unit.unit_id])
    return {
        "id": hashlib.sha256(identity.encode("utf-8")).hexdigest(),
        "document_id": document.document_id,
        "version": document.version,
        "unit_id": unit.unit_id,
        "title": document.title,
        "category": unit.category,
        "question": unit.question,
        "answer": unit.answer,
        "approval_status": document.approval_status,
        "effective_from": f"{document.effective_from.isoformat()}T00:00:00Z",
        "effective_until": (
            f"{document.effective_until.isoformat()}T00:00:00Z"
            if document.effective_until is not None
            else None
        ),
        "service_scopes": item.service_scopes,
        "source_path": document.source.path,
        "source_publisher": document.source.publisher,
        "is_synthetic": document.is_synthetic,
    }


async def ensure_index(client: httpx.AsyncClient, schema: dict) -> None:
    path = f"indexes/{schema['name']}"
    response = await client.get(path)
    if response.status_code == 404:
        created = await client.post("indexes", json=schema)
        if created.status_code != 409:
            created.raise_for_status()
            print(f"Created Search index {schema['name']}.")
            return
        response = await client.get(path)

    response.raise_for_status()
    if response.json().get("description") != schema["description"]:
        raise ValueError("Index belongs to a different corpus or schema. Choose a new index name.")
    print(f"Reusing Search index {schema['name']} for the same snapshot.")


async def upload_documents(client: httpx.AsyncClient, index_name: str, rows: list[dict]) -> None:
    for start in range(0, len(rows), UPLOAD_BATCH_SIZE):
        batch = rows[start : start + UPLOAD_BATCH_SIZE]
        response = await client.post(f"indexes/{index_name}/docs/index", json={"value": batch})
        response.raise_for_status()
        outcomes = IndexingResponse.model_validate_json(response.content).value

        if sorted(item.key for item in outcomes) != sorted(row["id"] for row in batch):
            raise ValueError("Search returned unexpected document keys in the upload response")

        failures = [f"{item.key}: {item.statusCode}" for item in outcomes if not item.status]
        if failures:
            raise ValueError(f"Search rejected {len(failures)} documents: {', '.join(failures)}")


async def ingest(as_of: date) -> None:
    units = select_publishable_units(load_documents(), as_of)
    if not units:
        raise ValueError(f"No approved knowledge is effective on {as_of}")

    search = AzureSearchIngestionSettings()
    embedding = AzureOpenAISettings()
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9]|[-_](?=[a-z0-9])){1,127}", search.index_name):
        raise ValueError("AZURE_SEARCH_INDEX_NAME is not a valid Search index name")

    rows = [search_document(unit) for unit in units]
    schema = index_definition(search.index_name, embedding.embedding_dimensions)
    snapshot = json.dumps({"schema": schema, "documents": rows}, sort_keys=True)
    schema["description"] = f"Telecom snapshot {hashlib.sha256(snapshot.encode('utf-8')).hexdigest()}"

    async with httpx.AsyncClient(
        base_url=f"{str(search.endpoint).rstrip('/')}/",
        headers={"api-key": search.admin_key.get_secret_value()},
        params={"api-version": SEARCH_API_VERSION},
        timeout=30.0,
    ) as client:
        await ensure_index(client, schema)
        vectors = await embed_units(units, embedding)
        batch = [
            {"@search.action": "upload", **row, "embedding": vector}
            for row, vector in zip(rows, vectors, strict=True)
        ]
        await upload_documents(client, search.index_name, batch)

    print(f"Azure AI Search accepted {len(rows)} knowledge documents.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish the approved corpus to Azure AI Search")
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()

    try:
        asyncio.run(ingest(args.as_of))
    except ValidationError:
        raise SystemExit("Azure settings or service response did not pass validation.") from None
    except httpx.HTTPStatusError as error:
        host = error.request.url.host
        raise SystemExit(f"{host} returned HTTP {error.response.status_code}.") from None
    except httpx.RequestError as error:
        raise SystemExit(f"Azure request failed: {type(error).__name__}.") from None
    except ValueError as error:
        raise SystemExit(str(error)) from None


if __name__ == "__main__":
    main()