from pathlib import Path
from typing import Annotated, ClassVar

from pydantic import AnyUrl, Field, SecretStr, StringConstraints, UrlConstraints
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[1]

HttpsEndpoint = Annotated[AnyUrl, UrlConstraints(allowed_schemes=["https"])]
RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
RequiredSecret = Annotated[SecretStr, Field(min_length=1)]


class ProjectSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8-sig",
        extra="ignore",
        hide_input_in_errors=True,
    )


class AzureOpenAISettings(ProjectSettings):
    model_config = SettingsConfigDict(env_prefix="AZURE_OPENAI_")

    endpoint: HttpsEndpoint
    api_key: RequiredSecret
    embedding_deployment: RequiredText
    embedding_dimensions: ClassVar[int] = 3072


class AzureSearchSettings(ProjectSettings):
    model_config = SettingsConfigDict(env_prefix="AZURE_SEARCH_")

    endpoint: HttpsEndpoint
    index_name: RequiredText = "telecom-knowledge-v1"


class AzureSearchIngestionSettings(AzureSearchSettings):
    admin_key: RequiredSecret


class AzureSearchQuerySettings(AzureSearchSettings):
    query_key: RequiredSecret