# ContextAI

API que responde perguntas com base em documentos da sua própria base de conhecimento. Usa um LLM local (Ollama), então roda sem chave de API e sem enviar dados para fora.

Projeto de estudo sobre RAG (Retrieval-Augmented Generation) e chunking de documentos.

## Tecnologias

- Python e FastAPI
- PostgreSQL e SQLAlchemy
- Ollama (LLM local, modelo padrão `llama3.2`)

## Como funciona

1. Você cadastra documentos em `POST /documents`.
2. Em `POST /ask`, a API junta os documentos como contexto e envia ao modelo junto com a pergunta.
3. O modelo responde só com base nesse contexto. Se a informação não estiver nos documentos, ele diz que não encontrou.
4. Pergunta e resposta ficam salvas e podem ser lidas em `GET /history`.
5. `POST /documents/chunk` divide os documentos em trechos de até 300 caracteres e grava na tabela `document_chunks`. Essa é a base para a busca por similaridade (veja Próximos passos).

## Como rodar

1. Instale o [Ollama](https://ollama.com) e baixe um modelo:

```bash
ollama pull llama3.2
```

2. Instale as dependências:

```bash
pip install -r requirements.txt
```

3. Copie `.env.example` para `.env` e ajuste os valores:

```bash
cp .env.example .env
```

| Variável       | Descrição                         | Padrão                   |
| -------------- | --------------------------------- | ------------------------ |
| `DATABASE_URL` | Conexão com o PostgreSQL          | (obrigatória)            |
| `OLLAMA_HOST`  | Endereço do servidor Ollama       | `http://localhost:11434` |
| `OLLAMA_MODEL` | Modelo usado nas respostas        | `llama3.2`               |

4. Crie o banco:

```bash
sudo -u postgres psql -c "CREATE DATABASE mini_ia;"
```

5. Suba a API:

```bash
uvicorn main:app --reload
```

A documentação interativa fica em `http://localhost:8000/docs`.

## Exemplo de uso

```bash
curl -X POST http://localhost:8000/documents \
  -H "Content-Type: application/json" \
  -d '{"filename": "horarios.txt", "content": "Atendemos de segunda a sexta, das 9h às 18h."}'

curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Qual o horário de atendimento?"}'
```

## Endpoints

| Método | Rota                | Descrição                                          |
| ------ | ------------------- | -------------------------------------------------- |
| GET    | `/`                 | Status da API                                      |
| POST   | `/ask`              | Faz uma pergunta usando os documentos como contexto |
| GET    | `/history`          | Histórico de perguntas e respostas                 |
| POST   | `/documents`        | Cadastra um documento                              |
| POST   | `/documents/chunk`  | Recria os chunks de todos os documentos            |

Se o Ollama estiver fora do ar ou o modelo não tiver sido baixado, `/ask` responde com status 503 e uma mensagem explicando o problema.

## Estrutura

```
main.py          rotas da API e chunking
llm_service.py   integração com o Ollama
models.py        tabelas do banco
schemas.py       modelos de entrada e saída
database.py      conexão com o PostgreSQL
```

## Próximos passos

- Gerar embeddings dos chunks (por exemplo com `nomic-embed-text` no Ollama) e guardá-los com pgvector.
- Em `/ask`, enviar ao modelo só os chunks mais parecidos com a pergunta, em vez de todos os documentos.
