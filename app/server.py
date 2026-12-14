"""Demo server. The API key stays here; the browser only ever sees translations and corpus entries.

  HIC_SAMPLE=1   use a small sample of the corpus (about 300K tokens)
  HIC_PUBLIC=1   never send the text of entries whose source is not openly licensed (they show as references only)
  HIC_MAX_CALLS  live calls allowed per process (default 200), so a public link cannot drain the account
"""
from __future__ import annotations

import json
import os
import queue
import threading
import time
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from hic import client, pack, retrieve, run_eval, setqa, task, tokens

HERE = Path(__file__).resolve().parent
PUBLIC = bool(os.environ.get("HIC_PUBLIC"))
MAX_CALLS = int(os.environ.get("HIC_MAX_CALLS", "200"))
LABELS = {"Lhon": ("Lhon", "Biyare"), "Jawaru": ("Jawaru", "Dagaga"), "Takht": ("Hawraman Takht", "Zalm")}
app = FastAPI(title="Hawrami In-Context", docs_url=None, redoc_url=None)
_calls = 0
_lock = threading.Lock()
_index_lock = threading.Lock()


def sample() -> bool:
    return bool(os.environ.get("HIC_SAMPLE"))


@lru_cache(maxsize=1)
def entries() -> list[dict]:
    es = pack.load(sample=True) if sample() else run_eval.full_entries()
    if not es:
        raise RuntimeError("no corpus found in corpus/open")
    return es


@lru_cache(maxsize=1)
def by_id() -> dict[str, int]:
    return {e["id"]: i for i, e in enumerate(entries())}


@lru_cache(maxsize=1)
def full_context() -> tuple[str, int]:
    s = pack.render(entries())
    return s, tokens.estimate(s)


@lru_cache(maxsize=1)
def heads() -> dict[str, dict]:
    return {b["key"]: b for b in pack.manifest()}


@lru_cache(maxsize=1)
def stats() -> dict:
    blocks, pos = [], 0
    f = tokens.factor()
    for e in entries():
        if not blocks or blocks[-1]["key"] != e["block"]:
            h = heads()[e["block"]]
            blocks.append({"key": e["block"], "title": h["title"], "source": h.get("source"), "licence": h.get("licence"),
                           "open": bool(h.get("publish")), "entries": 0, "tokens": 0})
        n = int((tokens.raw(e["text"]) + 6) * f)
        e["_at"], e["_n"] = pos, n
        blocks[-1]["entries"] += 1
        blocks[-1]["tokens"] += n
        pos += n
    return {"blocks": blocks, "tokens": pos, "entries": len(entries()), "model": client.MODEL, "sample": sample()}


def public_entry(e: dict) -> dict:
    stats()
    h = heads()[e["block"]]
    hidden = PUBLIC and not h.get("publish")
    return {"id": e["id"], "block": e["block"], "title": h["title"], "source": h.get("source"),
            "licence": h.get("licence"), "page": e.get("page"), "at": e["_at"], "n": e["_n"],
            "text": None if hidden else e["text"][:6000]}


class Ask(BaseModel):
    text: str = Field(min_length=1, max_length=600)
    direction: str = Field("en-hac", pattern="^(en-hac|hac-en|ask)$")
    variety: str = Field("Lhon", pattern="^(Lhon|Jawaru|Takht)$")
    mode: str = Field("full", pattern="^(full|rag)$")
    effort: str = Field("low", pattern="^(low|high)$")


def build(a: Ask) -> tuple[list[dict], int, list[dict]]:
    """Messages, estimated tokens, and the entries the model can see."""
    v, county = LABELS[a.variety]
    row = {"variety": v, "county": county, "orth": "Hawrami"}
    if a.mode == "full":
        ctx, est = full_context()
        seen = entries()
    else:
        with _index_lock:
            seen = setqa._retriever(entries()).context(a.text, setqa.BUDGET["R128F"], True) if a.direction == "ask" else \
                 retrieve.retriever(entries(), a.direction).context([a.text], retrieve.BUDGET["R128"])
        ctx = pack.render(seen)
        est = tokens.estimate(ctx)
    if a.direction == "ask":
        return [{"role": "system", "content": task.system(ctx)}, {"role": "user", "content": setqa.prompt({"question": a.text})}], est + 1500, seen
    src, tgt = a.direction.split("-")
    u = (task.P / "demo.txt").read_text(encoding="utf-8").format(
        src=task.NAMES[src], tgt=task.NAMES[tgt], label=task.label(row), text=json.dumps(a.text, ensure_ascii=False),
        extra=(task.P / f"extra_{a.direction}.txt").read_text(encoding="utf-8").strip())
    return [{"role": "system", "content": task.system(ctx)}, {"role": "user", "content": u}], est + 1500, seen


def resolve(text: str, seen: list[dict]) -> dict:
    """Parse the model's JSON and check every cited id against what it was shown."""
    i = text.find("{")
    try:
        o = json.JSONDecoder().raw_decode(text[i:])[0] if i >= 0 else {}
    except json.JSONDecodeError:
        o = {}
    if not isinstance(o.get("translation"), str):
        raise ValueError("the model's answer was not in the expected format")
    ids = {e["id"]: e for e in seen}

    def ok(c):
        return c.strip("[] ") if isinstance(c, str) and c.strip("[] ") in ids else None

    ev, bad = [], []
    for x in o.get("evidence") or []:
        c = ok(x.get("id")) if isinstance(x, dict) else None
        if c:
            ev.append(public_entry(ids[c]) | {"why": str(x.get("why") or "")})
        elif isinstance(x, dict):
            bad.append(str(x.get("id")))
    gl = [{"w": str(g.get("w", "")), "m": str(g.get("m", "")), "cite": ok(g.get("cite"))}
          for g in o.get("gloss") or [] if isinstance(g, dict)]
    return {"translation": o["translation"].strip(), "latin": str(o.get("latin") or "").strip(), "gloss": gl, "evidence": ev, "bad_ids": bad,
            "unsure": str(o.get("unsure") or "")}


def resolve_set(text: str, seen: list[dict]) -> dict:
    """A complete-set answer: the same citation check, per item."""
    got = setqa.parse(text)
    if got is None:
        raise ValueError("the model's answer was not in the expected format")
    ids = {e["id"]: e for e in seen}
    # a story line can also be cited by its own number, such as JP.103, which is printed at the start of its NAR entry
    line = {e["text"].split(" ", 1)[0]: e["id"] for e in seen if e["block"] == "NAR"}
    items, bad, ev = [], [], {}
    for x in got:
        cites = [c if c in ids else line.get(c, c) for c in x["cites"]]
        good = list(dict.fromkeys(c for c in cites if c in ids))
        bad += [c for c in cites if c not in ids]
        items.append({"item": x["item"], "cites": good})
        ev |= {c: ids[c] for c in good}
    stats()
    return {"translation": "", "gloss": [], "items": items, "unsure": "", "bad_ids": bad,
            "evidence": [{"id": e["id"], "at": e["_at"], "n": e["_n"]} for e in ev.values()]}


def answer(a: Ask, note=lambda s: None) -> dict:
    note("Finding passages" if a.mode == "rag" else "Loading the corpus")
    msgs, est, seen = build(a)
    stats()
    spans = [] if a.mode == "full" else [[e["_at"], e["_n"]] for e in seen]
    note(f"Savant is reading {est:,} tokens")
    r = client.complete(msgs, est_tokens=est, effort=a.effort, retries=3, log_path=None)
    out = (resolve_set if a.direction == "ask" else resolve)(r.text, seen)
    return out | {"ask": a.model_dump(), "prompt_tokens": r.prompt_tokens, "cached_tokens": r.cached_tokens,
                  "seconds": r.seconds, "entries_seen": len(seen), "spans": spans, "recorded_at": time.strftime("%Y-%m-%d %H:%M")}


@app.post("/api/translate")
def translate(a: Ask):
    global _calls
    if not os.environ.get("SUBQ_API_KEY"):
        raise HTTPException(400, "This page is running without a SubQ key, so live requests are off. Pick one of the recorded runs instead.")
    with _lock:
        if _calls >= MAX_CALLS:
            raise HTTPException(429, "This demo has used up its live calls. The recorded runs still work.")
        _calls += 1
    q: queue.Queue = queue.Queue()

    def work():
        try:
            q.put(("done", answer(a, lambda s: q.put(("stage", s)))))
        except Exception as e:  # shown to the user in plain words, logged for the operator
            print("translate failed:", type(e).__name__, str(e)[:300], flush=True)
            msg = str(e) if isinstance(e, ValueError) else "Savant did not answer. Try again in a minute."
            q.put(("error", msg))

    threading.Thread(target=work, daemon=True).start()

    def events():
        while True:
            try:
                k, v = q.get(timeout=10)
            except queue.Empty:
                yield ": waiting\n\n"
                continue
            yield f"event: {k}\ndata: {json.dumps(v, ensure_ascii=False)}\n\n"
            if k != "stage":
                return

    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@app.get("/api/stats")
def get_stats():
    return stats()


@app.get("/api/entry")
def get_entry(id: str):
    i = by_id().get(id)
    if i is None:
        raise HTTPException(404, "No entry with that ID")
    es = entries()
    near = [es[j] for j in (i - 1, i + 1) if 0 <= j < len(es) and es[j]["block"] == es[i]["block"]]
    return public_entry(es[i]) | {"near": [public_entry(x) for x in near]}


@app.get("/api/recorded")
def recorded():
    """Saved real runs, so the page has something to show while a live call is running."""
    out = []
    for p in (HERE / "recorded.json", pack.private_dir() / "demo/recorded.json"):
        if p.exists() and not (PUBLIC and p.parent != HERE):
            out += json.loads(p.read_text(encoding="utf-8"))
    return out


@app.get("/")
def home():
    return FileResponse(HERE / "static/index.html")


app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
