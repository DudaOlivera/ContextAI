from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question: str
    answer: str
    created_at: datetime


class AskResult(AskResponse):
    """Resposta do /ask, com os trechos usados como contexto."""

    sources: list[str] = []


class DocumentRequest(BaseModel):
    filename: str
    content: str
