import uuid
from datetime import datetime, date, time

from sqlalchemy import String, Text, DateTime, Date, Time, Integer, ForeignKey, Enum as SAEnum, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector

from enums import DocumentType, DocumentStatus

# dimenzija embedding vektora — MORA da odgovara embedding modelu
# (Cohere embed-multilingual-v3.0 = 1024)
EMBEDDING_DIM = 1024


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=func.gen_random_uuid()
    )
    document_name: Mapped[str] = mapped_column(String(512), nullable=False)
    document_location: Mapped[str] = mapped_column(Text, nullable=False)
    # čuvaju se kao VARCHAR (native_enum=False) + Python enum za validaciju —
    # dodavanje novih vrednosti ne zahteva migraciju
    status: Mapped[DocumentStatus] = mapped_column(
        SAEnum(DocumentStatus, native_enum=False, length=32), nullable=False
    )
    type: Mapped[DocumentType] = mapped_column(
        SAEnum(DocumentType, native_enum=False, length=64), nullable=False
    )

    # podaci o održavanju sednice (izvučeni LLM-om) — nullable (npr. odluke ih nemaju)
    dan: Mapped[str | None] = mapped_column(String(32), nullable=True)
    datum_sednice: Mapped[date | None] = mapped_column(Date, nullable=True)
    vreme_sednice: Mapped[time | None] = mapped_column(Time, nullable=True)
    sala: Mapped[str | None] = mapped_column(String(64), nullable=True)
    institut: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # ko je potpisao dokument/odluku (npr. dekan) — nullable
    potpisnik: Mapped[str | None] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    chunks: Mapped[list["Chunk"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Document {self.document_name} ({self.datum_sednice}) status={self.status}>"


class Chunk(Base):
    __tablename__ = "chunks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=func.gen_random_uuid(),
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    broj_tacke: Mapped[int | None] = mapped_column(Integer, nullable=True)

    text: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_metadata: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)

    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    document: Mapped["Document"] = relationship(back_populates="chunks")

    def __repr__(self) -> str:
        return f"<Chunk doc={self.document_id} tacka={self.broj_tacke}>"
