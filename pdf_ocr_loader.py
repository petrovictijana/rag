import contextlib
import os
import re
import shutil

import pymupdf


OCR_DPI = 300


@contextlib.contextmanager
def _utisaj_stderr():
    cuvar = os.dup(2)
    with open(os.devnull, "w") as nul:
        os.dup2(nul.fileno(), 2)
        try:
            yield
        finally:
            os.dup2(cuvar, 2)
            os.close(cuvar)


def _nadji_tessdata():
    prefix = os.environ.get("TESSDATA_PREFIX")
    if prefix and os.path.exists(os.path.join(prefix, "srp.traineddata")):
        return prefix
    binarni = shutil.which("tesseract")
    if binarni:
        koren = os.path.dirname(os.path.dirname(os.path.realpath(binarni)))
        putanja = os.path.join(koren, "share", "tessdata")
        if os.path.exists(os.path.join(putanja, "srp.traineddata")):
            return putanja
    return prefix


TESSDATA = _nadji_tessdata()


def _reci(page):
    reci = page.get_text("words")
    if reci:
        return reci
    with _utisaj_stderr():
        textpage = page.get_textpage_ocr(language="srp", dpi=OCR_DPI, tessdata=TESSDATA, full=True)
    return page.get_text("words", textpage=textpage)


def _linije(page, y_tol=4.0):
    reci = sorted(_reci(page), key=lambda w: (w[1], w[0]))
    linije, tekuca, baza_y = [], [], None
    for rec in reci:
        x0, y0, tekst = rec[0], rec[1], rec[4]
        if baza_y is None or abs(y0 - baza_y) <= y_tol:
            tekuca.append((x0, tekst))
            if baza_y is None:
                baza_y = y0
        else:
            linije.append(tekuca)
            tekuca, baza_y = [(x0, tekst)], y0
    if tekuca:
        linije.append(tekuca)
    return [" ".join(t for _, t in sorted(linija)) for linija in linije]


def load_text(file_path: str, y_tol: float = 4.0) -> str:
    doc = pymupdf.open(file_path)
    try:
        linije = []
        for page in doc:
            linije.extend(_linije(page, y_tol))
    finally:
        doc.close()
    content = "\n".join(linije)
    return re.sub(r"[\x00-\x09\x0b-\x1f]", " ", content)
