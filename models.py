import uuid
from datetime import datetime

from sqlalchemy import String, Text, DateTime, Integer, ForeignKey, UniqueConstraint, Index, Enum as SAEnum, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector

from enums import DocumentType, DocumentStatus, ChunkSekcija


class Base(DeclarativeBase):
    pass


class Document(Base):

    __tablename__ = "documents"

    __table_args__ = (
        UniqueConstraint("document_name", name="uq_documents_document_name"),
        UniqueConstraint("hash", name="uq_documents_hash"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=func.gen_random_uuid()
    )
    document_name: Mapped[str] = mapped_column(String(512), nullable=False)
    document_location: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[DocumentStatus] = mapped_column(
        SAEnum(DocumentStatus, native_enum=False, length=32), nullable=False
    )
    type: Mapped[DocumentType] = mapped_column(
        SAEnum(DocumentType, native_enum=False, length=64), nullable=False
    )

    hash: Mapped[str] = mapped_column(String(64), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    dnevni_red: Mapped["DnevniRed | None"] = relationship(
        back_populates="document", uselist=False, cascade="all, delete-orphan"
    )
    odluka: Mapped["Odluka | None"] = relationship(
        back_populates="document", uselist=False, cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Document {self.document_name} type={self.type} status={self.status}>"


class DnevniRed(Base):

    __tablename__ = "dnevni_red"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=func.gen_random_uuid(),
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    dan: Mapped[str | None] = mapped_column(String(32), nullable=True)
    datum_sednice: Mapped[str | None] = mapped_column(String(32), nullable=True)
    vreme_sednice: Mapped[str | None] = mapped_column(String(16), nullable=True)
    sala: Mapped[str | None] = mapped_column(String(64), nullable=True)
    institut: Mapped[str | None] = mapped_column(String(255), nullable=True)

    potpisnik: Mapped[str | None] = mapped_column(String(255), nullable=True)
    tacke: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    document: Mapped["Document"] = relationship(back_populates="dnevni_red")
    odluke: Mapped[list["Odluka"]] = relationship(back_populates="dnevni_red")

    def __repr__(self) -> str:
        return f"<DnevniRed doc={self.document_id} ({self.datum_sednice})>"


class Odluka(Base):

    __tablename__ = "odluke"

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

    dnevni_red_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("dnevni_red.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    broj: Mapped[str | None] = mapped_column(String(64), nullable=True)
    datum: Mapped[str | None] = mapped_column(String(32), nullable=True)
    potpisnik: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    document: Mapped["Document"] = relationship(back_populates="odluka")
    dnevni_red: Mapped["DnevniRed | None"] = relationship(back_populates="odluke")

    def __repr__(self) -> str:
        return f"<Odluka doc={self.document_id} broj={self.broj}>"


class Chunk(Base):

    __tablename__ = "chunks"

    __table_args__ = (
        Index("ix_chunks_entity", "entity_type", "entity_id"),
    )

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

    entity_type: Mapped[DocumentType] = mapped_column(
        SAEnum(DocumentType, native_enum=False, length=64), nullable=False
    )
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    sekcija: Mapped[ChunkSekcija] = mapped_column(
        SAEnum(ChunkSekcija, native_enum=False, length=32), nullable=False
    )

    redni_broj: Mapped[int] = mapped_column(Integer, nullable=False)

    text: Mapped[str] = mapped_column(Text, nullable=False)
    embed_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(768), nullable=True)

    meta: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    document: Mapped["Document"] = relationship()

    def __repr__(self) -> str:
        return f"<Chunk doc={self.document_id} {self.entity_type}:{self.entity_id} #{self.redni_broj}>"

