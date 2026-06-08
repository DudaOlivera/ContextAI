from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from models import ChatHistory, Document, DocumentChunk
from sqlalchemy.orm import Session
from models import ChatHistory, Document

from database import Base, engine, get_db
from models import ChatHistory, Document
from schemas import AskRequest, AskResponse, DocumentRequest
from llm_service import ask_llm

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="IA Flow API",
    description="API de atendimento com IA e base de conhecimento em PostgreSQL",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Mini IA com PostgreSQL rodando!"
    }


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, db: Session = Depends(get_db)):
    documents = db.query(Document).all()

    context = "\n\n".join([
        f"Arquivo: {doc.filename}\nConteúdo:\n{doc.content}"
        for doc in documents
    ])

    answer = ask_llm(
        question=request.question,
        context=context
    )

    chat = ChatHistory(
        question=request.question,
        answer=answer
    )

    db.add(chat)
    db.commit()
    db.refresh(chat)

    return chat


@app.get("/history", response_model=list[AskResponse])
def get_history(db: Session = Depends(get_db)):
    history = db.query(ChatHistory).order_by(ChatHistory.id.desc()).all()
    return history

@app.post("/documents")
def create_document(
    request: DocumentRequest,
    db: Session = Depends(get_db)
):
    doc = Document(
        filename=request.filename,
        content=request.content
    )

    db.add(doc)
    db.commit()

    return {"message": "Documento salvo"}

def split_text_into_chunks(text: str, max_chars: int = 300):
    chunks = []

    paragraphs = text.split("\n\n")

    current_chunk = ""

    for paragraph in paragraphs:
        if len(current_chunk) + len(paragraph) <= max_chars:
            current_chunk += paragraph + "\n\n"
        else:
            chunks.append(current_chunk.strip())
            current_chunk = paragraph + "\n\n"

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks
@app.post("/documents/chunk")
def create_chunks(db: Session = Depends(get_db)):
    documents = db.query(Document).all()

    total_chunks = 0

    for doc in documents:
        chunks = split_text_into_chunks(doc.content)

        for chunk in chunks:
            document_chunk = DocumentChunk(
                document_id=doc.id,
                filename=doc.filename,
                chunk_text=chunk
            )

            db.add(document_chunk)
            total_chunks += 1

    db.commit()

    return {
        "message": "Chunks criados com sucesso",
        "total_chunks": total_chunks
    }