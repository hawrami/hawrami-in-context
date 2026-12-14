import pytest

from hic import retrieve, score


def test_consonant_skeleton_matches_across_scripts():
    assert retrieve.cons("کناچێ") == retrieve.cons("kinaçê")
    assert retrieve.cons("کەرد") == retrieve.cons("kerd")


@pytest.fixture(scope="module")
def en(entries):
    return retrieve.Retriever(entries, "en-hac", dense=False)


def test_retrieval_respects_budget_and_finds_the_word(entries, en):
    got = en.context(["The girl wants an apple."], 16_000)
    from hic import pack, tokens

    assert tokens.estimate(pack.render(got)) <= 16_500
    assert any("apple" in e["text"] for e in got) and any(e["block"] == "LRN" for e in got)
    assert {"grammar", "lexicon", "pairs"} <= {retrieve.GROUP[e["kind"]] for e in got}


def test_retrieval_gives_every_sentence_a_share(en):
    got = en.context(["apple", "wolf"], 12_000)
    for w in ("apple", "wolf"):
        assert any(w in e["text"].lower() for e in got)


def test_hawrami_query_reaches_latin_glossary(entries):
    r = retrieve.Retriever(entries, "hac-en", dense=False)
    got = r.context(["کناچێ"], 12_000)
    assert any(e["block"] == "HLX" and "girl" in e["text"] for e in got)


def test_corpus_score_and_paired_bootstrap():
    refs = [f"the number {i} is written here" for i in range(40)]
    assert score.corpus(refs, refs)["chrf"] == 100
    worse = [r.replace("written", "xx") for r in refs]
    p = score.paired(refs, worse, refs, n_boot=200)
    assert p["diff"] > 0 and p["ci95"][0] > 0 and p["p"] < 0.05
    same = score.paired(refs, refs, refs, n_boot=200)
    assert same["diff"] == 0 and same["p"] == 1.0


def test_scorer_refuses_missing_sentences():
    with pytest.raises(ValueError):
        score.system_table({"a": {}}, {"x": {"en": "a", "variety": "Lhon"}}, "hac-en", ["x"])


def test_citation_check_counts_invented_ids():
    r = score.citation_ids([{"cites": ["PAR 1", "PAR 999999"]}, {"cites": []}], {"PAR 1"})
    assert (r["cited"], r["exist"], r["with_citation"]) == (2, 1, 1)


def test_curve_uses_the_same_sentences_for_every_point(tmp_path, monkeypatch):
    import json

    from hic import pack, plot, report, run_eval

    monkeypatch.setattr(pack, "private_dir", lambda: tmp_path)
    monkeypatch.setattr(pack, "ROOT", tmp_path)
    rows = [{"id": f"v{i}", "variety": "Lhon", "en": f"the goat number {i} went home", "hac": f"بز {i} لوا"} for i in range(30)]
    monkeypatch.setattr(pack, "held_out", lambda split: rows)
    order = [r["id"] for r in run_eval.split_rows("val")]
    d = tmp_path / "runs/val"
    d.mkdir(parents=True)
    for name, n, size in (("FULL", 30, 3_600_000), ("R128", 30, 128_000), ("T128", 12, 128_000), ("T512", 10, 512_000), ("C0", 30, 900)):
        for way in ("hac-en", "en-hac"):
            (d / f"{name}.{way}.jsonl").write_text("".join(json.dumps(
                {"id": i, "hyp": f"the goat went {name}", "cites": [], "prompt_tokens": size}) + "\n" for i in order[:n]))
    c = report.main("val")["directions"]["hac-en"]
    assert c["n"] == 30 and c["curve"]["n"] == 10
    assert {v["n"] for v in c["curve"]["systems"].values()} == {10} and set(c["curve"]["systems"]) == {"C0", "R128", "T128", "T512", "FULL"}
    plot.context_curve(json.loads((tmp_path / "results/val.json").read_text()), tmp_path / "c.png")
    assert (tmp_path / "c.png").stat().st_size > 10_000
