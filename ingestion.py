import re
import hashlib
from pathlib import Path

from sqlalchemy import select

from db import get_session
from enums import DocumentType, DocumentStatus
from models import Document, DnevniRed, Odluka
from sednica_utils import extract_sednica_info
from pdf_ocr_loader import load_text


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


_DNEVNI_RED_BLOK = re.compile(r"Д\s*Н\s*Е\s*В\s*Н\s*И\s*Р\s*Е\s*Д(.*?)Седница", re.S)
_TACKA_START = re.compile(r"^\s*(?:\d+\s*[.:)]|[·•—–-])\s+")


def parse_tacke(content: str) -> dict[str, str]:
    blok = _DNEVNI_RED_BLOK.search(content)
    region = blok.group(1) if blok else content
    tacke: list[str] = []
    for linija in region.splitlines():
        if _TACKA_START.match(linija):
            tacke.append(_TACKA_START.sub("", linija).strip())
        elif tacke and linija.strip():
            tacke[-1] = f"{tacke[-1]} {linija.strip()}"
    return {str(i): re.sub(r"\s+", " ", t).strip() for i, t in enumerate(tacke, 1)}


# Sidro = zaglavlje odluke. [\s\S]{0,40}? toleriše \x03 i varijabilne razmake koje
# ubacuje sloj digitalnog potpisa (zbog čega su se susedne odluke spajale u jednu).
_ODLUKA_HDR = re.compile(
    r"Универзитет\s+у\s+Крагујевцу[\s\S]{0,40}?"
    r"ПРИРОДНО-МАТЕМАТИЧКИ\s+ФАКУЛТЕТ[\s\S]{0,40}?"
    r"Број:"
)
_POTPIS = re.compile(r"(?:Проф\.|Ванр\. проф\.|Доц\.|Др|Мр)[^\n]*")


def _ocisti(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_odluke(content: str) -> list[dict]:
    starts = [m.start() for m in _ODLUKA_HDR.finditer(content)]
    granice = starts + [len(content)]

    odluke: list[dict] = []
    for i in range(len(starts)):
        seg = content[granice[i]:granice[i + 1]]

        broj_match = re.search(r"Број:\s*([^\n]+)", seg)
        broj = re.sub(r"\s+", "", broj_match.group(1)).rstrip(".") if broj_match else None

        datum_match = re.search(r"Број:[^\n]*\n\s*(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})", seg)
        datum = (
            f"{datum_match.group(1).zfill(2)}.{datum_match.group(2).zfill(2)}.{datum_match.group(3)}"
            if datum_match else None
        )

        potpisi = list(_POTPIS.finditer(seg))
        potpisnik = _ocisti(potpisi[-1].group(0)) if potpisi else None

        kraj = potpisi[-1].end() if potpisi else len(seg)
        text = _ocisti(seg[:kraj])

        odluke.append({"broj": broj, "datum": datum, "potpisnik": potpisnik, "content": text})

    return odluke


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
        datum_sednice=sednica.datum,
        vreme_sednice=sednica.vreme,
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


def _find_dnevni_red_id(session, datum):
    if datum is None:
        return None
    return session.execute(
        select(DnevniRed.id).where(DnevniRed.datum_sednice == datum)
    ).scalars().first()


def process_odluke(document: Document) -> list[Odluka]:
    _set_status(document.id, DocumentStatus.CONTENT_PARSING)

    content = load_text(document.document_location)
    stavke = parse_odluke(content)

    odluke = []
    for stavka in stavke:
        odluka = Odluka(
            document_id=document.id,
            broj=stavka["broj"],
            datum=stavka["datum"],
            potpisnik=stavka["potpisnik"],
            content=stavka["content"],
        )
        odluke.append(odluka)

    with get_session() as session:
        kes_dnevni_red: dict = {}
        for odluka in odluke:
            if odluka.datum not in kes_dnevni_red:
                kes_dnevni_red[odluka.datum] = _find_dnevni_red_id(session, odluka.datum)
            odluka.dnevni_red_id = kes_dnevni_red[odluka.datum]

        session.add_all(odluke)
        session.get(Document, document.id).status = DocumentStatus.CONTENT_PARSED
        session.flush()
        for odluka in odluke:
            session.refresh(odluka)
        return odluke


def run(file_path: str):
    document = ingest(file_path)
    if document.type == DocumentType.DNEVNI_RED:
        process_dnevni_red(document)
        return document.id
    if document.type == DocumentType.ODLUKE:
        process_odluke(document)
        return document.id
    raise NotImplementedError(f"obrada za tip {document.type} nije implementirana")
