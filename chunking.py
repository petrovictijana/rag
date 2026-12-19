import uuid

from sqlalchemy import select

from db import get_session
from models import DnevniRed, Chunk
from enums import DocumentType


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
        sednica_prefiks = " ".join(
            f"{labela}: {vrednost}." for labela, vrednost in sednica_labele if vrednost
        )

        chunks = []
        for redni_broj, (broj_tacke, tekst) in enumerate(tacke.items(), start=1):
            embed_text = f"{sednica_prefiks} Тачка {broj_tacke}: {tekst}".strip()

            chunk = Chunk(
                document_id=dnevni_red.document_id,
                entity_type=DocumentType.DNEVNI_RED,
                entity_id=dnevni_red.id,
                redni_broj=redni_broj,
                text=tekst,
                embed_text=embed_text,
                meta={
                    "broj_tacke": broj_tacke,
                    "dan": dnevni_red.dan,
                    "datum_sednice": dnevni_red.datum_sednice,
                    "vreme_sednice": dnevni_red.vreme_sednice,
                    "sala": dnevni_red.sala,
                    "institut": dnevni_red.institut,
                    "potpisnik": dnevni_red.potpisnik,
                    "ukupan_broj_tacaka": ukupan_broj_tacaka,
                },
            )
            chunks.append(chunk)

        session.add_all(chunks)
        return len(chunks)
