"""Text normalisation. Two levels, deliberately kept apart:

* `nfc()`      is applied to everything that enters the corpus: it only merges true encoding
               duplicates (Arabic yeh/kaf vs. Kurdish ones, presentation quirks). It never merges
               letters that carry a sound contrast, and never rewrites one spelling system into another.
* `skeleton()` is used only for matching (leak checks, retrieval): it folds the spelling systems together.
"""
from __future__ import annotations

import re
import unicodedata

_ENC = str.maketrans({"ي": "ی", "ك": "ک", "\u200f": None, "\u200e": None, "\ufeff": None, "ـ": None,
                      "ھ": "ه", "\u00a0": " "})
# he + zero-width non-joiner is an old way of typing the vowel ae
_AE = re.compile("ه\u200c")
_WS = re.compile(r"\s+")
# Arabic presentation forms (U+FB50-FDFF, U+FE70-FEFC) are display glyphs of ordinary letters, e.g. U+FB86 is ڎ
_PRES = re.compile("[\ufb50-\ufdff\ufe70-\ufefc]")


def nfc(s: str) -> str:
    s = _PRES.sub(lambda m: unicodedata.normalize("NFKC", m[0]), s or "")
    s = unicodedata.normalize("NFC", s).translate(_ENC)
    s = _AE.sub("ە", s)
    return _WS.sub(" ", s).strip()


# letters that different Hawrami spelling systems use for the same sound
_SKEL = str.maketrans({"ڎ": "د", "ڐ": "د", "ڏ": "د", "ۋ": "و", "ۊ": "و", "ۆ": "و", "ۉ": "و", "ې": "ی", "ؽ": "ی",
                       "ێ": "ی", "ۍ": "ی", "ى": "ی", "ڼ": "ن", "ھ": "ه", "ە": "ه", "ة": "ه", "ڵ": "ل", "ڕ": "ر",
                       "أ": "ا", "إ": "ا", "آ": "ا", "\u200c": None})
_MARKS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670]")
_PUNCT = re.compile(r"[^\w\s]|_")


def skeleton(s: str) -> str:
    s = _MARKS.sub("", nfc(s)).translate(_SKEL).lower()
    s = s.replace("وو", "و")
    return _WS.sub(" ", _PUNCT.sub(" ", s)).strip()


def words(s: str) -> list[str]:
    return skeleton(s).split()
