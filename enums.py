from enum import Enum


class DocumentType(str, Enum):
    DNEVNI_RED = "DNEVNI_RED"
    ODLUKE = "ODLUKE"


class DocumentStatus(str, Enum):
    CREATED = "CREATED"
    CONTENT_PARSING = "CONTENT_PARSING"
    CONTENT_PARSED = "CONTENT_PARSED"
