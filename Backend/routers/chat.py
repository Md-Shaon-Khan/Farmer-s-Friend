from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from rag import documents, llm, retriever

router = APIRouter()


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    label: str | None = None  # classifier key, e.g. "blast"


@router.post("/chat")
def chat(req: ChatRequest):
    context, sources = retriever.retrieve(req.question, req.label)
    detected = req.label if req.label in retriever.labels() else None
    try:
        answer = llm.ask(req.question, context, detected)
    except llm.LLMError as e:
        raise HTTPException(status_code=503, detail=str(e))
    if answer in (llm.NO_INFO, llm.BLOCKED):
        sources = []
    return {"answer": answer, "sources": sources,
            "references": documents.references(sources)}