import os
from dotenv import load_dotenv

load_dotenv()


def ask_llm(question: str, context: str = "") -> str:
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return f"Resposta fake com contexto:\n\nContexto usado:\n{context}\n\nPergunta: {question}"

    import google.generativeai as genai

    genai.configure(api_key=api_key)

    model = genai.GenerativeModel("gemini-2.5-flash")

    prompt = f"""
Você é um assistente de atendimento da empresa AI Flow Studio.

Responda usando SOMENTE as informações do contexto abaixo.
Se a resposta não estiver no contexto, diga:
"Não encontrei essa informação nos documentos da empresa."

CONTEXTO:
{context}

PERGUNTA:
{question}
"""

    response = model.generate_content(prompt)

    return response.text