import os

import ollama
from dotenv import load_dotenv

load_dotenv()

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

SYSTEM_PROMPT = (
    "Você é um assistente de atendimento da empresa AI Flow Studio. "
    "Responda usando SOMENTE as informações do contexto fornecido. "
    "Se a resposta não estiver no contexto, diga: "
    '"Não encontrei essa informação nos documentos da empresa."'
)


class LLMUnavailableError(Exception):
    """Ollama não está acessível ou o modelo não foi baixado."""


def _client() -> ollama.Client:
    return ollama.Client(host=OLLAMA_HOST)


def _unavailable(model: str, exc: Exception) -> LLMUnavailableError:
    return LLMUnavailableError(
        f"Falha ao acessar o Ollama em {OLLAMA_HOST} (modelo '{model}'). "
        f"Ele está rodando e o modelo foi baixado? Detalhe: {exc}"
    )


def ask_llm(question: str, context: str = "") -> str:
    try:
        response = _client().chat(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"CONTEXTO:\n{context}\n\nPERGUNTA:\n{question}",
                },
            ],
        )
    except (ConnectionError, ollama.ResponseError) as exc:
        raise _unavailable(OLLAMA_MODEL, exc) from exc
    return response["message"]["content"]


def embed_texts(texts: list[str], kind: str = "document") -> list[list[float]]:
    """Gera embeddings com o Ollama.

    `kind` é "document" para trechos a indexar ou "query" para perguntas.
    O nomic-embed-text funciona melhor com esses prefixos.
    """
    if not texts:
        return []
    prefix = "search_query: " if kind == "query" else "search_document: "
    try:
        response = _client().embed(
            model=OLLAMA_EMBED_MODEL, input=[prefix + t for t in texts]
        )
    except (ConnectionError, ollama.ResponseError) as exc:
        raise _unavailable(OLLAMA_EMBED_MODEL, exc) from exc
    return [list(v) for v in response["embeddings"]]
