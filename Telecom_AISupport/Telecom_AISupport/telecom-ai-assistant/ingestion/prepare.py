import argparse
import asyncio
from dataclasses import dataclass
from datetime import date

import httpx
from pydantic import ValidationError

from backend.config import AzureOpenAISettings
from backend.services.embeddings import embed_texts
from ingestion.knowledge import KnowledgeDocument, KnowledgeUnit, ServiceScope, load_documents

EMBEDDING_BATCH_SIZE = 16


@dataclass(frozen=True, slots=True)
class PublishedUnit:
    document: KnowledgeDocument
    unit: KnowledgeUnit

    @property
    def service_scopes(self) -> list[ServiceScope]:
        scope = self.unit.service_scope
        if scope == "all":
            return self.document.service_scopes
        return [scope]

    @property
    def embedding_text(self) -> str:
        return f"{self.unit.question}\n{self.unit.answer}"


def select_publishable_units(
    documents: list[KnowledgeDocument], as_of: date
) -> list[PublishedUnit]:
    current: dict[str, KnowledgeDocument] = {}
    for document in documents:
        if document.approval_status != "approved" or document.effective_from > as_of:
            continue
        if document.effective_until is not None and document.effective_until < as_of:
            continue

        previous = current.get(document.document_id)
        if previous is None or document.version > previous.version:
            current[document.document_id] = document

    selected = sorted(current.values(), key=lambda document: document.document_id)
    return [PublishedUnit(document, unit) for document in selected for unit in document.units]


async def embed_units(
    units: list[PublishedUnit], settings: AzureOpenAISettings
) -> list[list[float]]:
    vectors: list[list[float]] = []
    async with httpx.AsyncClient(timeout=30.0) as client:
        for start in range(0, len(units), EMBEDDING_BATCH_SIZE):
            batch = units[start : start + EMBEDDING_BATCH_SIZE]
            vectors.extend(
                await embed_texts(client, settings, [item.embedding_text for item in batch])
            )
    return vectors


def main() -> None:
    parser = argparse.ArgumentParser(description="Select and embed the approved knowledge corpus")
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    try:
        units = select_publishable_units(load_documents(), args.as_of)
        if not units:
            raise ValueError(f"No approved knowledge is effective on {args.as_of}")

        print(f"Selected {len(units)} publishable knowledge units for {args.as_of}.")
        if args.dry_run:
            return

        settings = AzureOpenAISettings()
        vectors = asyncio.run(embed_units(units, settings))
    except ValidationError:
        raise SystemExit("Azure settings or embedding response did not pass validation.") from None
    except httpx.HTTPStatusError as error:
        raise SystemExit(f"Azure OpenAI returned HTTP {error.response.status_code}.") from None
    except httpx.RequestError as error:
        raise SystemExit(f"Azure OpenAI request failed: {type(error).__name__}.") from None
    except ValueError as error:
        raise SystemExit(str(error)) from None

    print(f"Generated {len(vectors)} embeddings of {settings.embedding_dimensions} dimensions.")


if __name__ == "__main__":
    main()