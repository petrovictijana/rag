from pydantic import BaseModel, Field
from langchain_cohere import ChatCohere
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from config import cohere_config


class SednicaInfo(BaseModel):
    dan: str | None = Field(
        ...,
        description=(
            "dan u nedelji kada se održava sednica, u NOMINATIVU na ćirilici "
            "(npr. 'среда', 'четвртак'). null ako dan nije naveden u tekstu."
        ),
    )
    datum: str | None = Field(
        ...,
        description="datum održavanja sednice u formatu DD.MM.YYYY (npr. '14.01.2026'). null ako nije naveden.",
    )
    vreme: str | None = Field(
        ...,
        description=(
            "vreme početka sednice u 24-časovnom formatu HH:MM (npr. '12:00', '16:00'; "
            "nikako '4PM'). null ako nije navedeno."
        ),
    )
    sala: str | None = Field(
        ...,
        description="oznaka sale u kojoj se održava sednica, kako piše u tekstu (npr. 'А-II-1'). null ako nije navedena.",
    )
    institut: str | None = Field(
        ...,
        description=(
            "pun naziv instituta na kom se održava sednica, u NOMINATIVU na ćirilici "
            "(npr. 'Институт за математику и информатику'). null ako nije naveden."
        ),
    )


_SYSTEM_PROMPT = """\
Ti si precizan asistent za izvlačenje strukturisanih podataka iz zvaničnih \
dokumenata Nastavno-naučnog veća fakulteta (srpski jezik, ćirilica).

Iz prosleđenog teksta izvuci ISKLJUČIVO podatke o održavanju sednice: \
dan u nedelji, datum, vreme početka, salu i institut.

Prati opise pojedinačnih polja (format datuma/vremena, nominativ, null kad podatak \
ne postoji). Ništa ne izmišljaj i budi otporan na sitne slovne greške u tekstu.

Primeri:

Primer 1:
    tekst: "Седница ће бити одржана у среду 14.01.2026. године са почетком у 12:00 часова у сали А-II-1 на Институту за математику и информатику Факултета."
    rezultat: {{"dan": "среда", "datum": "14.01.2026", "vreme": "12:00", "sala": "А-II-1", "institut": "Институт за математику и информатику"}}

Primer 2:
    tekst: "Седница ће бити одржана 23.05.2026. године у 16:00 часова у сали А-II-1 на Институту за математику и информатику."
    rezultat: {{"dan": null, "datum": "23.05.2026", "vreme": "16:00", "sala": "А-II-1", "institut": "Институт за математику и информатику"}}"""


_extractor = None


def _get_extractor():
    global _extractor
    if _extractor is None:
        llm = ChatCohere(
            model=cohere_config.model,
            cohere_api_key=cohere_config.api_key,
            temperature=0,
        )
        prompt = ChatPromptTemplate.from_messages(
            [("system", _SYSTEM_PROMPT), ("human", "{tekst}")]
        )

        response_format = {"type": "json_object", "schema": SednicaInfo.model_json_schema()}
        _extractor = (
            prompt
            | llm.bind(response_format=response_format, thinking={"type": "disabled"})
            | PydanticOutputParser(pydantic_object=SednicaInfo)
        )
    return _extractor


def extract_sednica_info(tekst: str) -> SednicaInfo:
    return _get_extractor().invoke({"tekst": tekst})
