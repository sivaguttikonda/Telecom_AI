from fastapi import FastAPI

from backend.schemas import ChatRequest, ChatResponse

app = FastAPI(title="Telecom Support API")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    return ChatResponse(received_message=request.message)