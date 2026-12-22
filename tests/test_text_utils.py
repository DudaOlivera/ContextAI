import pytest

from app.text_utils import extract_text, split_text_into_chunks


def test_junta_paragrafos_pequenos_em_um_chunk():
    assert split_text_into_chunks("um\n\ndois\n\ntres") == ["um\n\ndois\n\ntres"]


def test_separa_quando_passa_do_limite():
    chunks = split_text_into_chunks("a" * 200 + "\n\n" + "b" * 200, max_chars=300)
    assert chunks == ["a" * 200, "b" * 200]


def test_corta_paragrafo_maior_que_o_limite():
    chunks = split_text_into_chunks("a" * 700, max_chars=300)
    assert [len(c) for c in chunks] == [300, 300, 100]


def test_nao_gera_chunk_vazio():
    assert split_text_into_chunks("") == []
    assert split_text_into_chunks("\n\n\n\n") == []
    chunks = split_text_into_chunks("a" * 400 + "\n\nb")
    assert all(chunks)


def test_extrai_txt_utf8():
    assert extract_text("a.txt", "olá".encode("utf-8")) == "olá"


def test_txt_fora_de_utf8_da_erro():
    with pytest.raises(ValueError):
        extract_text("a.txt", "olá".encode("latin-1"))


def test_pdf_invalido_da_erro():
    with pytest.raises(ValueError):
        extract_text("a.pdf", b"isso nao e um pdf")


def test_formato_nao_suportado():
    with pytest.raises(ValueError):
        extract_text("a.docx", b"x")
