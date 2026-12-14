from typing import Literal

import httpx
from pydantic import BaseModel, Field, FiniteFloat

from backend.config import AzureOpenAISettings


class EmbeddingItem(BaseModel):
    index: int = Field(ge=0, strict=True)
    embedding: list[FiniteFloat]


class EmbeddingResponse(BaseModel):
    model: Literal["text-embedding-3-large"]
    data: list[EmbeddingItem]


async def embed_texts(
    client: httpx.AsyncClient,
    settings: AzureOpenAISettings,
    texts: list[str],
) -> list[list[float]]:
    if not texts:
        return []

    endpoint = str(settings.endpoint).rstrip("/")
    response = await client.post(
        f"{endpoint}/openai/v1/embeddings",
        headers={"api-key": settings.api_key.get_secret_value()},
        json={
            "model": settings.embedding_deployment,
            "input": texts,
            "dimensions": settings.embedding_dimensions,
            "encoding_format": "float",
        },
    )
    response.raise_for_status()
    result = EmbeddingResponse.model_validate_json(response.content)

    ordered = sorted(result.data, key=lambda item: item.index)
    if [item.index for item in ordered] != list(range(len(texts))):
        raise ValueError("Azure OpenAI returned unexpected embedding indexes")

    if any(len(item.embedding) != settings.embedding_dimensions for item in ordered):
        raise ValueError("Azure OpenAI returned an unexpected embedding dimension")

    return [item.embedding for item in ordered]