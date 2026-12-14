import json

import pytest
from fastapi.testclient import TestClient

from app import server
from hic import client

c = TestClient(server.app)


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setenv("SUBQ_API_KEY", "test-only")  # client.complete is faked below, so nothing is ever sent


def test_without_a_key_the_page_points_to_recorded_runs(monkeypatch):
    monkeypatch.delenv("SUBQ_API_KEY")
    r = c.post("/api/translate", json={"text": "apple", "mode": "full"})
    assert r.status_code == 400 and "recorded runs" in r.json()["detail"]


def events(r):
    return [(b.split("\n")[0][7:], json.loads(b.split("\n")[1][6:])) for b in r.text.strip().split("\n\n") if b.startswith("event")]


def test_pages_and_stats():
    assert c.get("/").status_code == 200
    s = c.get("/api/stats").json()
    assert s["entries"] > 4000 and s["sample"] is True and {b["key"] for b in s["blocks"]} >= {"LRN", "PAR"}


def test_entry_lookup():
    e = c.get("/api/entry", params={"id": "LRN 2"}).json()
    assert e["block"] == "LRN" and e["text"] and len(e["near"]) == 2
    assert c.get("/api/entry", params={"id": "PAR 99999999"}).status_code == 404


def test_translate_drops_invented_citations(monkeypatch):
    def fake(messages, **k):
        assert "<corpus>" in messages[0]["content"]
        o = {"translation": "ساوی", "latin": "sawî", "gloss": [{"w": "ساوی", "m": "apple", "cite": "LRN 15"}],
             "evidence": [{"id": "LRN 15", "why": "word for apple"}, {"id": "LRN 777", "why": "made up"}], "unsure": ""}
        return client.Reply(json.dumps(o, ensure_ascii=False), "stop", prompt_tokens=10)

    monkeypatch.setattr(client, "complete", fake)
    k, v = events(c.post("/api/translate", json={"text": "apple", "mode": "full"}))[-1]
    assert k == "done" and v["latin"] == "sawî" and [e["id"] for e in v["evidence"]] == ["LRN 15"] and v["bad_ids"] == ["LRN 777"]


def test_errors_do_not_leak_details(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("secret-key-123")

    monkeypatch.setattr(client, "complete", boom)
    r = c.post("/api/translate", json={"text": "apple", "mode": "full"})
    assert events(r)[-1][0] == "error" and "secret" not in r.text


def test_input_limits():
    assert c.post("/api/translate", json={"text": ""}).status_code == 422
    assert c.post("/api/translate", json={"text": "x" * 601}).status_code == 422


def test_public_mode_hides_closed_text(monkeypatch):
    monkeypatch.setattr(server, "PUBLIC", True)
    server.stats()
    e = dict(server.entries()[0])
    e["block"] = "BIT"
    assert server.public_entry(e)["text"] is None


def test_whole_corpus_question(monkeypatch):
    def fake(messages, **k):
        assert "not translation" in messages[1]["content"] and "mention money" in messages[1]["content"]
        return client.Reply(json.dumps({"items": [{"item": "ZB", "cites": ["LRN 1", "LRN 777"]}]}), "stop", prompt_tokens=10)

    monkeypatch.setattr(client, "complete", fake)
    k, v = events(c.post("/api/translate", json={"text": "Which stories mention money?", "direction": "ask"}))[-1]
    assert k == "done" and v["items"] == [{"item": "ZB", "cites": ["LRN 1"]}] and v["bad_ids"] == ["LRN 777"]
