"""Fixtures dos testes.

Os testes de API usam um banco PostgreSQL com pgvector separado (`contextai_test`).
Suba o banco com `docker compose up -d db` ou defina TEST_DATABASE_URL.
Sem banco disponível, esses testes são pulados.
"""
import os
import re
import sys
import zlib
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5434/contextai_test",
)
# Precisa ser definido antes de importar `database` e `main`.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

EMBEDDING_DIM = 768


def fake_embed(texts, kind="document"):
    """Embedding falso e determinístico: contagem de palavras em um vetor normalizado.

    Textos com palavras em comum ficam próximos, o que permite testar a busca.
    """
    vectors = []
    for t in texts:
        vec = [0.0] * EMBEDDING_DIM
        for word in re.findall(r"\w+", t.lower()):
            vec[zlib.crc32(word.encode()) % EMBEDDING_DIM] += 1.0
        norm = sum(x * x for x in vec) ** 0.5 or 1.0
        vectors.append([x / norm for x in vec])
    return vectors


@pytest.fixture(scope="session")
def _database():
    admin_url = TEST_DATABASE_URL.rsplit("/", 1)[0] + "/postgres"
    try:
        admin = create_engine(admin_url, isolation_level="AUTOCOMMIT")
        with admin.connect() as conn:
            name = TEST_DATABASE_URL.rsplit("/", 1)[1]
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": name}
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{name}"'))
    except OperationalError:
        pytest.skip("PostgreSQL de teste indisponível (rode: docker compose up -d db)")


@pytest.fixture
def client(_database, monkeypatch):
    from fastapi.testclient import TestClient

    from app import main
    from app.database import Base, engine

    monkeypatch.setattr(main, "embed_texts", fake_embed)
    monkeypatch.setattr(
        main,
        "ask_llm",
        lambda question, context="": f"RESPOSTA\n{context}",
    )

    with TestClient(main.app) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=engine)
