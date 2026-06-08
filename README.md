# ContextAI 

Projeto simples criado pra praticar conceitos de RAG (Retrieval-Augmented Generation), chunking de documentos e pgvector com Python, FastAPI, PostgreSQL e Google Gemini.

## Tecnologias

- Python + FastAPI
- PostgreSQL + SQLAlchemy
- Google Gemini (LLM)

## Como rodar

1. Instale as dependências:

```bash
pip install -r requirements.txt
```

2. Configure o `.env`:

```
DATABASE_URL=postgresql://postgres:SUA_SENHA@localhost:5432/mini_ia
GEMINI_API_KEY=SUA_CHAVE_AQUI
```

3. Crie o banco no PostgreSQL:

```bash
sudo -u postgres psql -c "CREATE DATABASE mini_ia;"
```

4. Rode o servidor:

```bash
uvicorn main:app --reload
```

A API sobe em `http://localhost:8000` e a documentação interativa fica em `http://localhost:8000/docs`.

## Endpoints

- `GET /` — Status da API
- `POST /ask` — Faz uma pergunta pra IA (usa os documentos como contexto)
- `GET /history` — Histórico de perguntas e respostas
- `POST /documents` — Cadastra um documento na base de conhecimento
- `POST /documents/chunk` — Divide os documentos em chunks menores
