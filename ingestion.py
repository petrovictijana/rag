import re
import hashlib
from pathlib import Path
from datetime import datetime

from sqlalchemy import select
from langchain_community.document_loaders import PyPDFLoader

from db import get_session
from enums import DocumentType, DocumentStatus
from models import Document, DnevniRed
from sednica_utils import extract_sednica_info


def compute_hash(file_path: str) -> str:
    sha = hashlib.sha256()
    with open(file_path, "rb") as f:
        for blok in iter(lambda: f.read(8192), b""):
            sha.update(blok)
    return sha.hexdigest()


def detect_type(file_name: str) -> DocumentType:
    if file_name.lower().startswith("dnevnired"):
        return DocumentType.DNEVNI_RED
    return DocumentType.ODLUKE


def load_text(file_path: str) -> str:
    pages = PyPDFLoader(file_path=file_path).load()
    content = "\n".join(page.page_content for page in pages)
    return re.sub(r"[\x00-\x09\x0b-\x1f]", " ", content)


def parse_tacke(content: str) -> dict[str, str]:
    parovi = re.findall(r"(?ms)^\s*(\d+)\.\s+(.*?)(?=^\s*\d+\.\s|\Z)", content)
    return {broj: re.sub(r"\s+", " ", tekst).strip() for broj, tekst in parovi}


def _parse_date(value: str | None):
    return datetime.strptime(value, "%d.%m.%Y").date() if value else None


def _parse_time(value: str | None):
    return datetime.strptime(value, "%H:%M").time() if value else None


def _extract_potpisnik(content: str) -> str | None:
    potpisnici = re.findall(r"((?:Проф\.|Ванр\. проф\.|Доц\.|Др|Мр)[^\n]*)", content)
    return re.sub(r"\s+", " ", potpisnici[-1]).strip() if potpisnici else None


def _extract_recenica_sednice(content: str) -> str | None:
    match = re.search(r"(Седница ће бити одржана.*?)(?=\n\s*\n|\Z)", content, re.S)
    return re.sub(r"\s+", " ", match.group(1)).strip() if match else None


def ingest(file_path: str) -> Document:
    file_name = Path(file_path).name
    file_hash = compute_hash(file_path)

    with get_session() as session:
        existing = session.execute(
            select(Document).where(Document.document_name == file_name)
        ).scalar_one_or_none()

        if existing is not None:
            if existing.hash == file_hash:
                raise ValueError(f"{file_name}: file already processed")
            # TODO: reingest izmenjenog sadržaja — brisanje/ažuriranje postojećeg pada zbog stranih ključeva, smisliti strategiju kasnije
            raise NotImplementedError(f"{file_name}: sadržaj je izmenjen, reingest još nije podržan")

        document = Document(
            document_name=file_name,
            document_location=file_path,
            type=detect_type(file_name),
            status=DocumentStatus.CREATED,
            hash=file_hash,
        )
        session.add(document)
        session.flush()
        session.refresh(document)
        return document


def _set_status(document_id, status: DocumentStatus) -> None:
    with get_session() as session:
        document = session.get(Document, document_id)
        document.status = status


def process_dnevni_red(document: Document) -> DnevniRed:
    _set_status(document.id, DocumentStatus.CONTENT_PARSING)

    content = load_text(document.document_location)
    recenica = _extract_recenica_sednice(content)
    sednica = extract_sednica_info(recenica or content)

    dnevni_red = DnevniRed(
        document_id=document.id,
        dan=sednica.dan,
        datum_sednice=_parse_date(sednica.datum),
        vreme_sednice=_parse_time(sednica.vreme),
        sala=sednica.sala,
        institut=sednica.institut,
        potpisnik=_extract_potpisnik(content),
        tacke=parse_tacke(content),
    )

    with get_session() as session:
        session.add(dnevni_red)
        session.get(Document, document.id).status = DocumentStatus.CONTENT_PARSED
        session.flush()
        session.refresh(dnevni_red)
        return dnevni_red


def run(file_path: str):
    document = ingest(file_path)
    if document.type == DocumentType.DNEVNI_RED:
        return process_dnevni_red(document)
    raise NotImplementedError(f"obrada za tip {document.type} nije implementirana")
