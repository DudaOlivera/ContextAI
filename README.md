# ContextAI

API de perguntas e respostas sobre os seus próprios documentos (RAG). Roda 100% local: o modelo é servido pelo Ollama, os vetores ficam no PostgreSQL com pgvector, e nenhum dado sai da sua máquina.

## Como funciona

```
Documento (.txt, .pdf ou JSON)
   │  divide em trechos (chunking)
   ▼
Embedding de cada trecho (nomic-embed-text) ──► PostgreSQL + pgvector

Pergunta
   │  embedding da pergunta
   ▼
Busca dos TOP_K trechos mais parecidos (distância de cosseno)
   │  trechos + pergunta
   ▼
LLM (Ollama) responde só com base nesses trechos
```

1. Ao cadastrar um documento, a API o divide em trechos de até 300 caracteres, gera um embedding de cada um e grava no banco.
2. Em `POST /ask`, a pergunta também vira um embedding. O banco devolve os `TOP_K` trechos mais próximos (padrão 3).
3. O LLM recebe só esses trechos. Se a resposta não estiver neles, ele diz que não encontrou.
4. A resposta indica em `sources` os arquivos usados e fica salva em `GET /history`.

## Tecnologias

Python, FastAPI, PostgreSQL + pgvector, SQLAlchemy, Ollama, Docker Compose e pytest.

## Como rodar

Pré-requisitos: [Docker](https://docs.docker.com/get-docker/) e [Ollama](https://ollama.com).

```bash
ollama pull llama3.2
ollama pull nomic-embed-text
```

### Opção 1: API local e banco no Docker

```bash
cp .env.example .env
docker compose up -d db
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Opção 2: tudo no Docker

```bash
docker compose up -d --build
```

O container da API precisa alcançar o Ollama que roda no seu computador. Por padrão o Ollama só escuta em `127.0.0.1`, então inicie-o assim:

```bash
OLLAMA_HOST=0.0.0.0 ollama serve
```

Isso expõe o Ollama para a sua rede local. Use apenas em rede confiável.

A API sobe em `http://localhost:8000` e a documentação interativa fica em `/docs`.

## Configuração

Variáveis de ambiente (veja `.env.example`):

| Variável             | Descrição                              | Padrão                   |
| -------------------- | -------------------------------------- | ------------------------ |
| `DATABASE_URL`       | Conexão com o PostgreSQL (com pgvector) | obrigatória              |
| `OLLAMA_HOST`        | Endereço do Ollama                     | `http://localhost:11434` |
| `OLLAMA_MODEL`       | Modelo que gera as respostas           | `llama3.2`               |
| `OLLAMA_EMBED_MODEL` | Modelo de embeddings                   | `nomic-embed-text`       |
| `TOP_K`              | Trechos enviados ao modelo por pergunta | `3`                      |

Se trocar o modelo de embeddings, ajuste `EMBEDDING_DIM` em `models.py` (o `nomic-embed-text` usa 768) e recrie o banco.

## Exemplo

```bash
curl -X POST http://localhost:8000/documents/upload -F "file=@garantia.pdf"

curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Qual a garantia dos produtos?"}'
```

```json
{
  "id": 2,
  "question": "Qual a garantia dos produtos?",
  "answer": "A garantia dos produtos AI Flow é de 12 meses contra defeitos.",
  "created_at": "2026-12-22T18:55:24.757087",
  "sources": ["garantia.pdf"]
}
```

## Endpoints

| Método | Rota                | Descrição                                              |
| ------ | ------------------- | ------------------------------------------------------ |
| GET    | `/`                 | Status da API                                          |
| POST   | `/ask`              | Pergunta com busca por similaridade nos documentos     |
| GET    | `/history`          | Histórico de perguntas e respostas                     |
| POST   | `/documents`        | Cadastra um documento em JSON (`filename`, `content`)  |
| POST   | `/documents/upload` | Envia um arquivo `.txt` ou `.pdf` (até 5 MB)           |
| POST   | `/documents/chunk`  | Recria os chunks e embeddings de todos os documentos   |

Se o Ollama estiver fora do ar ou faltar um modelo, a API responde 503 com uma mensagem explicando o problema.

## Testes

Os testes de API usam um banco separado (`contextai_test`) e embeddings falsos, então não precisam do Ollama.

```bash
docker compose up -d db
pip install -r requirements-dev.txt
pytest
```

## Estrutura

```
app/
  main.py          rotas da API
  llm_service.py   integração com o Ollama (respostas e embeddings)
  text_utils.py    chunking e leitura de .txt e .pdf
  models.py        tabelas do banco
  schemas.py       modelos de entrada e saída
  database.py      conexão com o PostgreSQL
tests/             testes com pytest
docker-compose.yml, Dockerfile
```

## Limitações

- O primeiro `/ask` após ligar o Ollama é lento, porque o modelo precisa carregar na memória.
- O chunking usa tamanho fixo de caracteres, sem sobreposição entre trechos.
- `sources` lista os arquivos dos trechos recuperados, mesmo quando o trecho tem pouca relação com a pergunta. Com poucos documentos, isso inclui todos.
- Não há autenticação.

## Licença

MIT
