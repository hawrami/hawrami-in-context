"""Build the context string: fixed order, stable IDs, byte-identical on every run."""
from __future__ import annotations

import hashlib
import json
import os
import random
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def private_dir() -> Path:
    p = Path(os.environ.get("HIC_PRIVATE_DIR", "private"))
    return p if p.is_absolute() else ROOT / p


def path(b: dict) -> Path:
    """Openly licensed blocks are part of this repo; the rest only ever exist on the machine that built them."""
    return (ROOT / "corpus/open" if b["publish"] else private_dir() / "blocks") / b["file"]


# a cheaper context (about 300K tokens) for trying things out: every entry of the small blocks, part of the big ones
SAMPLE = {"NT": 0, "MONO": 0, "HEW": 60, "PAR": 1500, "NAR": 500, "IGT": 150}


def _thin(rows: list[dict], n: int) -> list[dict]:
    """A fixed random sample that keeps every row of the two smaller varieties."""
    small = [i for i, r in enumerate(rows) if r.get("variety", "Lhon") != "Lhon"][:n]
    rest = [i for i, r in enumerate(rows) if r.get("variety", "Lhon") == "Lhon"]
    take = small + random.Random(5).sample(rest, min(len(rest), n - len(small)))
    return [rows[i] for i in sorted(take)]


def manifest() -> list[dict]:
    return yaml.safe_load((ROOT / "corpus/manifest.yaml").read_text(encoding="utf-8"))["blocks"]


def load(keys: list[str] | None = None, sample: bool = False) -> list[dict]:
    """All entries in packing order. Each has id, block, kind, text."""
    out = []
    which = os.environ.get("HIC_PACK", "")  # "bundled": only what is in this repo; "all": unclear rights too
    sample = sample or bool(os.environ.get("HIC_SAMPLE"))
    for b in manifest():
        if (b.get("pack") == "ask" and which != "all") or ((sample or which == "bundled") and not b["publish"]):
            continue
        p = path(b)
        if (keys and b["key"] not in keys) or not p.exists():
            continue
        rows = [json.loads(line) for line in open(p, encoding="utf-8")]
        if sample and b["key"] in SAMPLE:
            rows = _thin(rows, SAMPLE[b["key"]])
        for r in rows:
            r["block"], r["kind"] = b["key"], b.get("kind")
            out.append(r)
    return out


def render(entries: list[dict]) -> str:
    """Group entries under their block headers, keeping the order they come in."""
    heads = {b["key"]: b for b in manifest()}
    parts, cur = [], None
    for e in entries:
        if e["block"] != cur:
            cur = e["block"]
            h = heads[cur]
            note = f"\n{h['note']}" if h.get("note") else ""
            parts.append(f"\n=== {cur}: {h['title']} ==={note}")
        parts.append(f"[{e['id']}] {e['text']}")
    return "\n".join(parts).strip()


def subset(entries: list[dict], budget: int, count, seed: int = 17) -> list[dict]:
    """Truncation curve: the first `budget` tokens of a fixed random order, then put back in corpus order.

    One seed gives nested subsets: everything in the 128K context is also in the 512K one."""
    idx = list(range(len(entries)))
    random.Random(seed).shuffle(idx)
    used, take = 0, []
    for i in idx:
        n = count(entries[i]["text"]) + 6
        if used + n > budget:
            continue
        used += n
        take.append(i)
        if budget - used < 40:
            break
    return [entries[i] for i in sorted(take)]


def held_out(split: str) -> list[dict]:
    """val and test are PARME's; listen is a small private set of sentences approved by ear (scripts/build_listening.py)."""
    p = private_dir() / "listening.jsonl" if split == "listen" else ROOT / f"corpus/eval/parme_{split}.jsonl"
    return [json.loads(x) for x in open(p, encoding="utf-8")]


@lru_cache(maxsize=4)
def index(sample: bool = False) -> dict[str, dict]:
    return {e["id"]: e for e in load(sample=sample)}


def digest(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:12]
