import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.llm_service import LLMUnavailableError, ask_llm, embed_texts
from app.models import ChatHistory, Document, DocumentChunk
from app.schemas import AskRequest, AskResponse, AskResult, DocumentRequest
from app.text_utils import extract_text, split_text_into_chunks

TOP_K = int(os.getenv("TOP_K", "3"))
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI):
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="ContextAI",
    description="Perguntas e respostas sobre documentos (RAG) com Ollama e PostgreSQL + pgvector",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def index_document(db: Session, doc: Document) -> int:
    """Divide o documento em chunks, gera os embeddings e adiciona na sessão."""
    chunks = split_text_into_chunks(doc.content or "")
    for chunk, vector in zip(chunks, embed_texts(chunks)):
        db.add(
            DocumentChunk(
                document_id=doc.id,
                filename=doc.filename,
                chunk_text=chunk,
                embedding=vector,
            )
        )
    return len(chunks)


def save_document(db: Session, filename: str, content: str) -> dict:
    if not content.strip():
        raise HTTPException(status_code=400, detail="O documento está vazio.")

    doc = Document(filename=filename, content=content)
    db.add(doc)
    db.flush()
    try:
        total_chunks = index_document(db, doc)
    except LLMUnavailableError as exc:
        db.rollback()
        raise HTTPException(status_code=503, detail=str(exc))
    db.commit()
    return {"message": "Documento salvo", "id": doc.id, "chunks": total_chunks}


@app.get("/")
def home():
    return {"message": "ContextAI rodando!"}


@app.post("/ask", response_model=AskResult)
def ask(request: AskRequest, db: Session = Depends(get_db)):
    try:
        query_vector = embed_texts([request.question], kind="query")[0]
        chunks = (
            db.query(DocumentChunk)
            .order_by(DocumentChunk.embedding.cosine_distance(query_vector))
            .limit(TOP_K)
            .all()
        )
        context = "\n\n".join(
            f"Arquivo: {c.filename}\nTrecho:\n{c.chunk_text}" for c in chunks
        )
        answer = ask_llm(question=request.question, context=context)
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    chat = ChatHistory(question=request.question, answer=answer)
    db.add(chat)
    db.commit()
    db.refresh(chat)

    sources = list(dict.fromkeys(c.filename for c in chunks))
    return AskResult.model_validate(chat).model_copy(update={"sources": sources})


@app.get("/history", response_model=list[AskResponse])
def get_history(db: Session = Depends(get_db)):
    return db.query(ChatHistory).order_by(ChatHistory.id.desc()).all()


@app.post("/documents")
def create_document(request: DocumentRequest, db: Session = Depends(get_db)):
    return save_document(db, request.filename, request.content)


@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Arquivo maior que 5 MB.")

    filename = file.filename or "sem_nome"
    try:
        content = extract_text(filename, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return save_document(db, filename, content)


@app.post("/documents/chunk")
def rebuild_chunks(db: Session = Depends(get_db)):
    """Recria os chunks e embeddings de todos os documentos."""
    db.query(DocumentChunk).delete()
    total_chunks = 0
    try:
        for doc in db.query(Document).all():
            total_chunks += index_document(db, doc)
    except LLMUnavailableError as exc:
        db.rollback()
        raise HTTPException(status_code=503, detail=str(exc))
    db.commit()
    return {"message": "Chunks recriados com sucesso", "total_chunks": total_chunks}
