from app import main
from app.llm_service import LLMUnavailableError


def add_doc(client, filename, content):
    response = client.post("/documents", json={"filename": filename, "content": content})
    assert response.status_code == 200, response.text
    return response.json()


def test_home(client):
    assert client.get("/").status_code == 200


def test_criar_documento_gera_chunks(client):
    body = add_doc(client, "a.txt", "Atendemos de segunda a sexta.")
    assert body["chunks"] == 1


def test_documento_vazio_e_rejeitado(client):
    response = client.post("/documents", json={"filename": "a.txt", "content": "  "})
    assert response.status_code == 400


def test_ask_usa_o_trecho_mais_relevante(client, monkeypatch):
    monkeypatch.setattr(main, "TOP_K", 1)
    add_doc(client, "horarios.txt", "Nosso horario de atendimento e de segunda a sexta, das 9h as 18h.")
    add_doc(client, "preco.txt", "O plano premium custa cem reais por mes.")

    response = client.post("/ask", json={"question": "Qual o horario de atendimento?"})

    assert response.status_code == 200
    body = response.json()
    assert body["sources"] == ["horarios.txt"]
    assert "segunda a sexta" in body["answer"]
    assert "premium" not in body["answer"]


def test_historico_guarda_as_perguntas(client):
    add_doc(client, "a.txt", "conteudo qualquer")
    client.post("/ask", json={"question": "primeira"})
    client.post("/ask", json={"question": "segunda"})

    history = client.get("/history").json()

    assert [h["question"] for h in history] == ["segunda", "primeira"]


def test_rebuild_nao_duplica_chunks(client):
    add_doc(client, "a.txt", "um texto curto")
    first = client.post("/documents/chunk").json()["total_chunks"]
    second = client.post("/documents/chunk").json()["total_chunks"]
    assert first == second == 1


def test_upload_txt(client):
    response = client.post(
        "/documents/upload",
        files={"file": ("nota.txt", "Conteúdo do arquivo".encode(), "text/plain")},
    )
    assert response.status_code == 200
    assert response.json()["chunks"] == 1


def test_upload_formato_invalido(client):
    response = client.post(
        "/documents/upload", files={"file": ("a.docx", b"x", "application/octet-stream")}
    )
    assert response.status_code == 400


def test_upload_grande_demais(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_UPLOAD_BYTES", 10)
    response = client.post(
        "/documents/upload", files={"file": ("a.txt", b"x" * 50, "text/plain")}
    )
    assert response.status_code == 413


def test_ollama_fora_do_ar_retorna_503_e_nao_salva(client, monkeypatch):
    def broken(texts, kind="document"):
        raise LLMUnavailableError("fora do ar")

    monkeypatch.setattr(main, "embed_texts", broken)

    response = client.post("/documents", json={"filename": "a.txt", "content": "texto"})
    assert response.status_code == 503

    monkeypatch.undo()
    assert client.post("/documents/chunk").json()["total_chunks"] == 0
