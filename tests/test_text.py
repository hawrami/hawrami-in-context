from hic import normalize, task
from hic.latex import __doc__ as _  # the converter must import without the private corpus


def test_nfc_decodes_presentation_forms():
    # U+FB86 is the isolated glyph of ڎ. An earlier version mapped it to گ and corrupted the pronoun ئاڎ.
    assert normalize.nfc("ئاﮆ") == "ئاڎ"


def test_nfc_keeps_sound_contrasts_but_merges_encodings():
    assert normalize.nfc("ي ك") == "ی ک"
    for c in "ڎڐېێؽۊۆۋۍڼ":
        assert normalize.nfc(c) == c


def test_skeleton_folds_spelling_systems():
    assert normalize.skeleton("وېم") == normalize.skeleton("وێم") == normalize.skeleton("وؽم")
    assert normalize.skeleton("کەرۊ") == normalize.skeleton("کەروو")


def test_parse_tolerates_fences_order_and_junk():
    t = '```json\n{"id": "s2", "translation": "b  c", "cites": ["[PAR 1]"]}\n{"id":"s1","translation":"a"}\n{"id":"s9","translation":"x"}\n```'
    got = task.parse(t, 2)
    assert got[0] == {"translation": "a", "cites": []}
    assert got[1] == {"translation": "b c", "cites": ["PAR 1"]}
    assert set(got) == {0, 1}


def test_parse_skips_empty_and_truncated():
    assert task.parse('{"id":"s1","translation":""}\n{"id":"s2","transl', 2) == {}


def test_zero_shot_prompt_mentions_no_corpus():
    s = task.system(None)
    assert "below" not in s and "<corpus>" not in s
    for d in ("en-hac", "hac-en"):
        u = task.user([{"en": "x", "hac": "y", "variety": "Lhon", "orth": "Hawrami"}], d, with_context=False)
        assert not any(w in u for w in ("cites", "PAR", "glossar", "corpus", "rows")), u


def test_user_prompt_never_contains_the_reference():
    r = {"en": "the secret answer", "hac": "سەوای", "fa": "فارسی", "variety": "Lhon", "county": "Biyare", "orth": "Hawrami"}
    u = task.user([r], "hac-en")
    assert "سەوای" in u and "secret" not in u and "فارسی" not in u
