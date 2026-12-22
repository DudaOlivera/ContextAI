import io

from pypdf import PdfReader
from pypdf.errors import PyPdfError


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


def extract_text(filename: str, data: bytes) -> str:
    """Extrai texto de um arquivo .txt ou .pdf. Levanta ValueError se não for possível."""
    name = filename.lower()

    if name.endswith(".txt"):
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("O arquivo .txt precisa estar em UTF-8.") from exc

    if name.endswith(".pdf"):
        try:
            reader = PdfReader(io.BytesIO(data))
            pages = [page.extract_text() or "" for page in reader.pages]
        except (PyPdfError, ValueError, OSError) as exc:
            raise ValueError("Não foi possível ler o PDF.") from exc
        return "\n\n".join(pages)

    raise ValueError("Formato não suportado. Envie um arquivo .txt ou .pdf.")
