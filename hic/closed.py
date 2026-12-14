"""Refuse to pack or send text from sources we may not pass on.

MacKenzie's 1966 grammar (and anything else put in $HIC_PRIVATE_DIR/do_not_send) is a reference this project cites but
must never send or publish. `check` compares a prompt with those private files:

  * any shared run of 8 words, in any script, or
  * any shared run of 3 words that contains a word of 3+ letters in that book's notation (catches short glossary lines).

Without the private files there is nothing to compare with, and nothing to leak either.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from . import pack

LONG, SHORT = 8, 3
WORD = re.compile("[^\\W\\d_]+(?:['\u2019\u0300-\u036f]+[^\\W\\d_]*)*")
NOTATION = re.compile(r"[āēīōūɪʊɛɔǰžšč̱̄ḏẖṯγł]")
STRESS = re.compile("[\u02c8\u02cc]")


class ClosedText(RuntimeError):
    """A prompt contains text that must not leave this machine."""


def _runs(text: str, n: int):
    w = WORD.findall(STRESS.sub("", text.lower()))
    for i in range(len(w) - n + 1):
        yield " ".join(w[i:i + n])


def _notation(run: str) -> bool:
    return any(len(w) >= 3 and NOTATION.search(w) for w in run.split())


def _texts(d: Path):
    for p in sorted(d.rglob("*")):
        if p.suffix == ".jsonl":
            for line in open(p, encoding="utf-8"):
                r = json.loads(line)
                yield " ".join(str(v) for k, v in r.items() if k not in ("id", "src", "page") and isinstance(v, str))
        elif p.suffix in (".md", ".txt"):
            yield from re.split(r"\n\s*\n", p.read_text(encoding="utf-8"))


@lru_cache(maxsize=2)
def fingerprints(d: Path | None = None) -> tuple[frozenset, frozenset]:
    d = d or pack.private_dir() / "do_not_send"
    long, short = set(), set()
    if d.is_dir():
        for t in _texts(d):
            long.update(_runs(t, LONG))
            short.update(r for r in _runs(t, SHORT) if _notation(r))
    return frozenset(long), frozenset(short)


def overlaps(text: str, limit: int = 20) -> list[str]:
    long, short = fingerprints()
    if not long and not short:
        return []
    hits = []
    for line in text.split("\n"):  # entries are lines; runs never span two of them
        hits += [r for r in _runs(line, LONG) if r in long]
        hits += [r for r in _runs(line, SHORT) if r in short]
        if len(hits) >= limit:
            break
    return hits[:limit]


@lru_cache(maxsize=64)
def _clean(text: str) -> bool:
    hits = overlaps(text)
    if hits:
        raise ClosedText(f"prompt repeats do-not-send text: {hits[:3]}")
    return True


def check(messages: list[dict]) -> None:
    for m in messages:
        _clean(m["content"])
