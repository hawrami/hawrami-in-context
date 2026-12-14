from hic import setqa as S


def test_normalisation_keeps_letters_apart():
    assert S.norm("ar", "ئاڎ") != S.norm("ar", "ئاڐ")
    assert S.norm("form", "Bi-zán-e") == "bizane"
    assert S.norm("code", "ZB.04") == "ZB" and S.norm("id", "PAR 1746") == "1746"
    assert S.norm("gloss", "day.M") == "day"


def test_grading():
    q = {"kind": "code", "accept": ["XX"], "items": [{"key": "ZB", "ev": [["NAR 1"]]}, {"key": "DP", "ev": [["NAR 2"], ["NAR 3"]]}]}
    g = S.grade(q, [{"item": "ZB", "cites": ["NAR 1"]}, {"item": "XX", "cites": []}, {"item": "QQ", "cites": []}])
    assert (g["recall"], g["precision"], g["cited"]) == (0.5, 0.5, 1.0)
    assert S.covered(q, {"NAR 1", "NAR 2"}) == 0.5


def test_questions_are_complete():
    qs = S.questions()
    assert len(qs) == 13 and all(5 <= len(q["items"]) <= 25 for q in qs)
    assert all(S.grade(q, [{"item": x["key"], "cites": [x["ev"][0][0]]} for x in q["items"]])["f1"] == 1.0 for q in qs)


def test_parse():
    assert S.parse('```json\n{"items": [{"item": "ZB", "cites": ["[NAR 1]"]}]}\n```') == [{"item": "ZB", "cites": ["NAR 1"]}]
    assert S.parse("no") is None
