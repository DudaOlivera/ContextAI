from pydantic import BaseModel
from datetime import datetime

class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    id: int
    question: str
    answer: str
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentRequest(BaseModel):
    filename: str
    content: str