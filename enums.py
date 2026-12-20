from enum import Enum


class DocumentType(str, Enum):
    DNEVNI_RED = "DNEVNI_RED"
    ODLUKE = "ODLUKE"


class DocumentStatus(str, Enum):
    CREATED = "CREATED"
    CONTENT_PARSING = "CONTENT_PARSING"
    CONTENT_PARSED = "CONTENT_PARSED"


class ChunkSekcija(str, Enum):
    SEDNICA = "sednica"
    TACKA = "tacka"
    UVOD = "uvod"
    ODLUKA = "odluka"
    OBRAZLOZENJE = "obrazlozenje"
