import os

import ollama
from dotenv import load_dotenv

load_dotenv()

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

SYSTEM_PROMPT = (
    "Você é um assistente de atendimento da empresa AI Flow Studio. "
    "Responda usando SOMENTE as informações do contexto fornecido. "
    "Se a resposta não estiver no contexto, diga: "
    '"Não encontrei essa informação nos documentos da empresa."'
)


class LLMUnavailableError(Exception):
    """Ollama não está acessível ou o modelo não foi baixado."""


def ask_llm(question: str, context: str = "") -> str:
    client = ollama.Client(host=OLLAMA_HOST)
    try:
        response = client.chat(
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
        raise LLMUnavailableError(
            f"Falha ao acessar o Ollama em {OLLAMA_HOST} "
            f"(modelo '{OLLAMA_MODEL}'). Ele está rodando e o modelo foi baixado? "
            f"Detalhe: {exc}"
        ) from exc
    return response["message"]["content"]
