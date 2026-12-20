import re
import uuid

from sqlalchemy import select

from db import get_session
from models import DnevniRed, Odluka, Chunk
from enums import DocumentType, ChunkSekcija


def chunk_dnevni_red(document_id: uuid.UUID) -> int:
    with get_session() as session:
        dnevni_red = session.scalars(
            select(DnevniRed).where(DnevniRed.document_id == document_id)
        ).one()

        tacke = dnevni_red.tacke or {}
        ukupan_broj_tacaka = len(tacke)

        sednica_labele = [
            ("Дан", dnevni_red.dan),
            ("Датум", dnevni_red.datum_sednice),
            ("Време", dnevni_red.vreme_sednice),
            ("Сала", dnevni_red.sala),
            ("Институт", dnevni_red.institut),
            ("Потписник", dnevni_red.potpisnik),
        ]
        sednica_tekst = " ".join(
            f"{labela}: {vrednost}." for labela, vrednost in sednica_labele if vrednost
        )

        sednica_meta = {
            "dan": dnevni_red.dan,
            "datum_sednice": dnevni_red.datum_sednice,
            "vreme_sednice": dnevni_red.vreme_sednice,
            "sala": dnevni_red.sala,
            "institut": dnevni_red.institut,
            "potpisnik": dnevni_red.potpisnik,
            "ukupan_broj_tacaka": ukupan_broj_tacaka,
        }

        chunks = []
        redni_broj = 0

        for broj_tacke, tekst in tacke.items():
            redni_broj += 1
            embed_text = f"{sednica_tekst} Тачка {broj_tacke}: {tekst}".strip()

            chunks.append(
                Chunk(
                    document_id=dnevni_red.document_id,
                    entity_type=DocumentType.DNEVNI_RED,
                    entity_id=dnevni_red.id,
                    sekcija=ChunkSekcija.TACKA,
                    redni_broj=redni_broj,
                    text=tekst,
                    embed_text=embed_text,
                    meta={"sekcija": ChunkSekcija.TACKA.value, "broj_tacke": broj_tacke, **sednica_meta},
                )
            )

        if sednica_tekst:
            redni_broj += 1
            chunks.append(
                Chunk(
                    document_id=dnevni_red.document_id,
                    entity_type=DocumentType.DNEVNI_RED,
                    entity_id=dnevni_red.id,
                    sekcija=ChunkSekcija.SEDNICA,
                    redni_broj=redni_broj,
                    text=sednica_tekst,
                    embed_text=sednica_tekst,
                    meta={"sekcija": ChunkSekcija.SEDNICA.value, **sednica_meta},
                )
            )

        session.add_all(chunks)
        return len(chunks)


_MARKER_GRAD = re.compile(r"К\s*р\s*а\s*г\s*у\s*ј\s*е\s*в\s*а\s*ц")
_MARKER_OSNOV = re.compile(r"На\s+основу")
_MARKER_POTPIS = re.compile(r"Д\s*Е\s*К\s*А\s*Н|Digitally\s+signed")
_MARKER_ODLUKU = re.compile(r"О\s*Д\s*Л\s*У\s*К\s*У")
_MARKER_OBRAZ = re.compile(r"Образложење")

_SEKCIJA_LABELE = {
    "uvod": "Увод",
    "odluka": "Одлука",
    "obrazlozenje": "Образложење",
}

_MAX_CHARS = 1000
_OVERLAP_CHARS = 100


def _telo_odluke(content: str) -> str:
    pocetak = 0
    grad = _MARKER_GRAD.search(content)
    osnov = _MARKER_OSNOV.search(content)
    if grad:
        pocetak = grad.end()
    elif osnov:
        pocetak = osnov.start()

    kraj = len(content)
    potpis = _MARKER_POTPIS.search(content, pocetak)
    if potpis:
        kraj = potpis.start()

    return content[pocetak:kraj].strip()


def split_odluka(content: str) -> list[tuple[str, str]]:
    telo = _telo_odluke(content)

    odluku = _MARKER_ODLUKU.search(telo)
    if not odluku:
        return [("odluka", telo)] if telo else []

    uvod = telo[:odluku.start()].strip()
    ostatak = telo[odluku.end():].strip()

    obraz = _MARKER_OBRAZ.search(ostatak)
    if obraz:
        odluka = ostatak[:obraz.start()].strip()
        obrazlozenje = ostatak[obraz.end():].strip()
    else:
        odluka = ostatak
        obrazlozenje = ""

    sekcije = [("uvod", uvod), ("odluka", odluka), ("obrazlozenje", obrazlozenje)]
    return [(naziv, tekst) for naziv, tekst in sekcije if tekst]


def _overlap_rep(tekst: str) -> str:
    rep = tekst[-_OVERLAP_CHARS:]
    razmak = rep.find(" ")
    return rep[razmak + 1:] if razmak != -1 else rep


def _podeli_dugacko(tekst: str) -> list[str]:
    if len(tekst) <= _MAX_CHARS:
        return [tekst]

    recenice = re.split(r"(?<=\.)\s+", tekst)
    delovi = []
    tekuci = ""
    for recenica in recenice:
        kandidat = f"{tekuci} {recenica}".strip()
        if tekuci and len(kandidat) > _MAX_CHARS:
            delovi.append(tekuci)
            tekuci = f"{_overlap_rep(tekuci)} {recenica}".strip()
        else:
            tekuci = kandidat

    if tekuci:
        delovi.append(tekuci)
    return delovi


def chunk_odluke(document_id: uuid.UUID) -> int:
    with get_session() as session:
        odluke = session.scalars(
            select(Odluka).where(Odluka.document_id == document_id)
        ).all()

        chunks = []
        for odluka in odluke:
            prefiks_labele = [
                ("Број", odluka.broj),
                ("Датум", odluka.datum),
                ("Потписник", odluka.potpisnik),
            ]
            prefiks = " ".join(
                f"{labela}: {vrednost}." for labela, vrednost in prefiks_labele if vrednost
            )

            redni_broj = 0
            for sekcija, tekst in split_odluka(odluka.content or ""):
                for deo in _podeli_dugacko(tekst):
                    redni_broj += 1
                    embed_text = f"{prefiks} Секција: {_SEKCIJA_LABELE[sekcija]}. {deo}".strip()

                    chunk = Chunk(
                        document_id=odluka.document_id,
                        entity_type=DocumentType.ODLUKE,
                        entity_id=odluka.id,
                        sekcija=ChunkSekcija(sekcija),
                        redni_broj=redni_broj,
                        text=deo,
                        embed_text=embed_text,
                        meta={
                            "sekcija": sekcija,
                            "broj": odluka.broj,
                            "datum": odluka.datum,
                            "potpisnik": odluka.potpisnik,
                            "dnevni_red_id": str(odluka.dnevni_red_id) if odluka.dnevni_red_id else None,
                        },
                    )
                    chunks.append(chunk)

        session.add_all(chunks)
        return len(chunks)
