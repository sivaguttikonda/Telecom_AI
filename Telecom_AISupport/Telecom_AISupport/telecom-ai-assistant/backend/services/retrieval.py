import argparse
import asyncio
from datetime import date, datetime
from typing import Annotated, Literal, Self

import httpx
from pydantic import (
    BaseModel,
    Field,
    FiniteFloat,
    StringConstraints,
    ValidationError,
    model_validator,
)

from backend.config import AzureOpenAISettings, AzureSearchQuerySettings
from backend.services.embeddings import embed_texts

SEARCH_API_VERSION = "2025-09-01"
ServiceScope = Literal["prepaid", "postpaid"]
QueryText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]


class RetrievalRequest(BaseModel):
    query: QueryText
    scope: ServiceScope
    as_of: date
    limit: int = Field(default=3, ge=1, le=10)
    document_id: str | None = None
    version: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def validate_version_scope(self) -> Self:
        if self.version is not None and not self.document_id:
            raise ValueError("version requires a document_id")
        return self


class Evidence(BaseModel):
    document_id: str
    version: int
    unit_id: str
    title: str
    category: str
    question: str
    answer: str
    approval_status: Literal["approved"]
    effective_from: datetime
    effective_until: datetime | None
    service_scopes: list[ServiceScope]
    source_path: str
    source_publisher: str
    is_synthetic: bool
    score: FiniteFloat = Field(alias="@search.score")


class SearchResponse(BaseModel):
    value: list[Evidence]


def search_filter(request: RetrievalRequest) -> str:
    day = f"{request.as_of.isoformat()}T00:00:00Z"
    conditions = [
        "approval_status eq 'approved'",
        f"effective_from le {day}",
        f"(effective_until eq null or effective_until ge {day})",
        f"service_scopes/any(scope: scope eq '{request.scope}')",
    ]
    if request.document_id is not None:
        escaped = request.document_id.replace("'", "''")
        conditions.append(f"document_id eq '{escaped}'")
    if request.version is not None:
        conditions.append(f"version eq {request.version}")
    return " and ".join(conditions)


async def retrieve_knowledge(
    client: httpx.AsyncClient,
    request: RetrievalRequest,
    search: AzureSearchQuerySettings,
    embedding: AzureOpenAISettings,
) -> list[Evidence]:
    (vector,) = await embed_texts(client, embedding, [request.query])
    endpoint = str(search.endpoint).rstrip("/")
    selected_fields = ",".join(name for name in Evidence.model_fields if name != "score")

    response = await client.post(
        f"{endpoint}/indexes/{search.index_name}/docs/search",
        params={"api-version": SEARCH_API_VERSION},
        headers={"api-key": search.query_key.get_secret_value()},
        json={
            "search": request.query,
            "searchFields": "title,question,answer",
            "vectorQueries": [
                {
                    "kind": "vector",
                    "vector": vector,
                    "fields": "embedding",
                    "k": 20,
                }
            ],
            "filter": search_filter(request),
            "vectorFilterMode": "preFilter",
            "select": selected_fields,
            "top": request.limit,
        },
    )
    response.raise_for_status()
    return SearchResponse.model_validate_json(response.content).value


async def run_query(request: RetrievalRequest) -> list[Evidence]:
    search = AzureSearchQuerySettings()
    embedding = AzureOpenAISettings()
    async with httpx.AsyncClient(timeout=20.0) as client:
        return await retrieve_knowledge(client, request, search, embedding)


def main() -> None:
    parser = argparse.ArgumentParser(description="Retrieve approved telecom evidence")
    parser.add_argument("query")
    parser.add_argument("--scope", choices=["prepaid", "postpaid"], required=True)
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    parser.add_argument("--document-id")
    parser.add_argument("--version", type=int)
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()

    try:
        request = RetrievalRequest.model_validate(vars(args))
    except ValidationError as error:
        parser.error(str(error))

    try:
        evidence = asyncio.run(run_query(request))
    except ValidationError:
        raise SystemExit("Azure settings or service response did not pass validation.") from None
    except httpx.HTTPStatusError as error:
        host = error.request.url.host
        raise SystemExit(f"{host} returned HTTP {error.response.status_code}.") from None
    except httpx.RequestError as error:
        raise SystemExit(f"Azure request failed: {type(error).__name__}.") from None
    except ValueError as error:
        raise SystemExit(str(error)) from None

    print(f"Retrieved {len(evidence)} knowledge units.")
    for item in evidence:
        print(f"{item.document_id} v{item.version} [{item.unit_id}]")
        print(item.answer)
        print(f"Source: {item.source_publisher} | {item.source_path}")


if __name__ == "__main__":
    main()