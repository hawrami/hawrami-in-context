"""A fresh clone has no private runs: scoring must use the published outputs and leave results/ alone."""
import json

from hic import pack, report, setqa


def snapshot():
    return {p.name: p.read_bytes() for p in (pack.ROOT / "results").glob("*.*")}


def test_scoring_published_outputs_changes_nothing(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(pack, "private_dir", lambda: tmp_path)
    before = snapshot()
    got = report.main("test")["directions"]["en-hac"]["systems"]
    want = json.loads(before["test.json"])["directions"]["en-hac"]["systems"]
    assert {k: v["chrf"] for k, v in got.items()} == {k: v["chrf"] for k, v in want.items() if k in got}
    assert {"FULL", "R128", "C0"} <= set(got)
    setqa.score()
    assert before["sets.md"].decode().strip() in capsys.readouterr().out
    assert snapshot() == before
