"""Text from do-not-send sources must never reach a prompt."""
import json

import pytest

from hic import client, closed, pack, retrieve, run_eval, task

PRIVATE = pack.private_dir() / "do_not_send"
LINE = "the miller counted seven grey sacks beside the frozen river before dawn"


@pytest.fixture
def fake(tmp_path, monkeypatch):
    (tmp_path / "book.jsonl").write_text(json.dumps({"id": "X 1", "src": "book", "text": LINE}) + "\n")
    (tmp_path / "gloss.jsonl").write_text(json.dumps({"id": "X 2", "head": "zˈābałā", "en": "tin cup"}) + "\n")
    fp = closed.fingerprints(tmp_path)
    monkeypatch.setattr(closed, "fingerprints", lambda d=None: fp)
    closed._clean.cache_clear()
    yield
    closed._clean.cache_clear()


def test_long_and_glossary_overlaps_are_caught(fake):
    assert closed.overlaps(f"[PAR 1] He said {LINE}.")
    assert closed.overlaps("zābałā tin cup")  # stress marks do not hide it
    assert not closed.overlaps("the miller counted seven sheep; a tin cup stood by the river before dawn")


def test_client_refuses_before_sending(fake, monkeypatch):
    monkeypatch.setattr(client, "_client", lambda t: pytest.fail("a request was about to be sent"))
    with pytest.raises(closed.ClosedText):
        client.complete([{"role": "user", "content": LINE}], est_tokens=10)


def test_book_blocks_are_gone():
    assert not {"MK", "MKT", "LEX", "IDX"} & {b["key"] for b in pack.manifest()}


@pytest.mark.skipif(not PRIVATE.is_dir(), reason="nothing private on this machine to compare with")
def test_real_prompts_hold_no_book_text(monkeypatch):
    monkeypatch.delenv("HIC_SAMPLE", raising=False)
    long, short = closed.fingerprints()
    assert len(long) > 30_000 and len(short) > 10_000  # the comparison is really on
    es = run_eval.full_entries()
    assert len(es) > 15_000 and not any(e.get("src") == "mackenzie1966" for e in es)
    assert closed.overlaps(task.system(pack.render(es))) == []
    rows = run_eval.split_rows("val", 25)
    for d in ("en-hac", "hac-en"):
        got = pack.render(retrieve.Retriever(es, d, dense=False).context([x[d.split("-")[0]] for x in rows], 32_000))
        assert len(got) > 20_000 and closed.overlaps(got + task.user(rows, d)) == []
