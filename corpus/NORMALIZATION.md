# Text handling

Two functions in `hic/normalize.py`, kept apart on purpose.

**`nfc()` runs on everything that enters the corpus.** It only merges encoding duplicates:

- Arabic ي and ك become Kurdish ی and ک.
- Presentation forms (U+FB50-FDFF, U+FE70-FEFC) become the letters they display. PARME contains U+FB86, the display
  glyph of ڎ. An early build mapped it to گ and turned the pronoun ئاڎ into a non-word; `tests/test_text.py` now covers it.
- ه + zero-width non-joiner, an old way to type the vowel, becomes ە.
- Direction marks and tatweel are removed.

It never rewrites one spelling system into another. PARME labels two ("Hawrami" and "Hawrami_var_1"), the label stays
on every pair, and the model is asked for a specific one.

**`skeleton()` is for matching only** (leak checks and retrieval). It folds ڎ ڐ to د, ې ێ ۍ to ی, ۊ ۆ to و, and so on.

**Latin sources stay in Latin.** Mohammadirad's notation is not converted.

**Held-out data.** Every entry is checked against all 1,998 PARME validation and test rows on the English, Hawrami and
Persian sides: exact match, shared word 6-gram, a contained 3-5 word sentence, or character similarity of 80 or more.
Matches are dropped before packing.
