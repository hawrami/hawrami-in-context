from hic.leak import LeakFilter


def test_leak_filter_catches_copies_and_near_copies():
    import inspect

    held = [{"id": "t1", "en": "She waited a long time by the old stone bridge before leaving", "fa": "", "hac": "ئاد فرە وەختێ چەمەڕاو پردی کۆنی بی"}]
    f = LeakFilter(held)
    name = "check" if hasattr(f, "check") else next(n for n, m in inspect.getmembers(f, callable) if not n.startswith("_"))
    g = getattr(f, name)
    assert g({"en": "she waited a long time by the old stone bridge before leaving.", "hac": "x"})
    assert g({"en": "y", "hac": "ئاد فرە وەختێ چەمەڕاو پردی کۆنی بێ"})
    assert not g({"en": "The cat sat on a chair", "hac": "گوربەکە سەرو کورسی بی"})


def test_near_duplicate_is_found_among_many_equal_candidates():
    names = "Ann Bob Cid Dan Eve Fay Gus Hal Ida Jon Kim Lee".split()
    f = LeakFilter([{"id": n, "en": f"{n} looked round", "hac": "", "fa": ""} for n in names] + [{"id": "x", "en": "I looked round", "hac": "", "fa": ""}])
    assert f.check({"en": "He looked round"})
