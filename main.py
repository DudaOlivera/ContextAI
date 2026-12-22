from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from llm_service import LLMUnavailableError, ask_llm
from models import ChatHistory, Document, DocumentChunk
from schemas import AskRequest, AskResponse, DocumentRequest

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ContextAI",
    description="API de perguntas e respostas sobre documentos, com Ollama e PostgreSQL",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "ContextAI rodando!"}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, db: Session = Depends(get_db)):
    documents = db.query(Document).all()
    context = "\n\n".join(
        f"Arquivo: {doc.filename}\nConteúdo:\n{doc.content}" for doc in documents
    )

    try:
        answer = ask_llm(question=request.question, context=context)
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    chat = ChatHistory(question=request.question, answer=answer)
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat


@app.get("/history", response_model=list[AskResponse])
def get_history(db: Session = Depends(get_db)):
    return db.query(ChatHistory).order_by(ChatHistory.id.desc()).all()


@app.post("/documents")
def create_document(request: DocumentRequest, db: Session = Depends(get_db)):
    doc = Document(filename=request.filename, content=request.content)
    db.add(doc)
    db.commit()
    return {"message": "Documento salvo", "id": doc.id}


def split_text_into_chunks(text: str, max_chars: int = 300) -> list[str]:
    """Agrupa parágrafos em chunks de até max_chars caracteres.

    Parágrafos maiores que max_chars são cortados em pedaços de tamanho fixo.
    """
    chunks = []
    current = ""

    for paragraph in text.split("\n\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        pieces = [
            paragraph[i : i + max_chars] for i in range(0, len(paragraph), max_chars)
        ]
        for piece in pieces:
            if current and len(current) + len(piece) + 2 > max_chars:
                chunks.append(current)
                current = piece
            else:
                current = f"{current}\n\n{piece}" if current else piece

    if current:
        chunks.append(current)
    return chunks


@app.post("/documents/chunk")
def create_chunks(db: Session = Depends(get_db)):
    # Recria todos os chunks, evitando duplicatas ao chamar a rota mais de uma vez.
    db.query(DocumentChunk).delete()

    total_chunks = 0
    for doc in db.query(Document).all():
        for chunk in split_text_into_chunks(doc.content or ""):
            db.add(
                DocumentChunk(
                    document_id=doc.id, filename=doc.filename, chunk_text=chunk
                )
            )
            total_chunks += 1

    db.commit()
    return {"message": "Chunks criados com sucesso", "total_chunks": total_chunks}
