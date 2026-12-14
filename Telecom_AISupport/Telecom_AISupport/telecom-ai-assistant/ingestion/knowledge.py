from datetime import date
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    model_validator,
)

from backend.config import PROJECT_ROOT

NonBlank = Annotated[str, StringConstraints(pattern=r"\S")]
ServiceScope = Literal["prepaid", "postpaid"]


class SourceMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    publisher: NonBlank
    path: NonBlank


class KnowledgeUnit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    unit_id: NonBlank
    category: NonBlank
    service_scope: Literal["prepaid", "postpaid", "all"]
    question: NonBlank
    answer: NonBlank


class KnowledgeDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: NonBlank
    version: int = Field(ge=1, strict=True)
    title: NonBlank
    approval_status: Literal["draft", "approved", "retired"]
    effective_from: date
    effective_until: date | None
    is_synthetic: bool
    service_scopes: list[ServiceScope] = Field(min_length=1)
    source: SourceMetadata
    units: list[KnowledgeUnit] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_document(self) -> Self:
        if self.effective_until is not None and self.effective_until < self.effective_from:
            raise ValueError("effective_until must be on or after effective_from")

        if len(set(self.service_scopes)) != len(self.service_scopes):
            raise ValueError("service_scopes must be unique")

        if len({unit.unit_id for unit in self.units}) != len(self.units):
            raise ValueError("unit IDs must be unique within a document")

        for unit in self.units:
            if unit.service_scope != "all" and unit.service_scope not in self.service_scopes:
                raise ValueError(f"unit {unit.unit_id} has a scope outside the document")
        return self


def load_documents(project_root: Path = PROJECT_ROOT) -> list[KnowledgeDocument]:
    knowledge_dir = project_root / "data" / "knowledge"
    paths = sorted(knowledge_dir.glob("*.json"))
    if not paths:
        raise ValueError(f"No JSON documents found in {knowledge_dir}")

    documents: list[KnowledgeDocument] = []
    seen_versions: set[tuple[str, int]] = set()

    for path in paths:
        try:
            document = KnowledgeDocument.model_validate_json(
                path.read_text(encoding="utf-8-sig")
            )
        except (OSError, UnicodeError, ValidationError) as error:
            raise ValueError(f"{path.name}: {error}") from error

        expected_path = path.relative_to(project_root).as_posix()
        if document.source.path != expected_path:
            raise ValueError(f"{path.name}: source.path must be {expected_path}")

        identity = (document.document_id, document.version)
        if identity in seen_versions:
            raise ValueError(f"{path.name}: duplicate document ID and version {identity}")
        seen_versions.add(identity)
        documents.append(document)

    return documents


if __name__ == "__main__":
    try:
        documents = load_documents()
    except ValueError as error:
        raise SystemExit(str(error)) from error

    unit_count = sum(len(document.units) for document in documents)
    print(f"Loaded {len(documents)} knowledge documents and {unit_count} complete units.")