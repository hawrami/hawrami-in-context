"""Scoring: corpus chrF++ and BLEU (sacrebleu), per variety, with a paired bootstrap between systems.

Also checks citations: does every cited ID exist in the corpus, and was it in the context of that call?
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sacrebleu.metrics import BLEU, CHRF

from . import pack

CHRFPP = CHRF(word_order=2)
BLEU_ = BLEU(effective_order=True)


def _stats(metric, hyps: list[str], refs: list[str]) -> np.ndarray:
    """Per-sentence sufficient statistics; corpus scores are a function of their column sums."""
    return np.array(metric._extract_corpus_statistics(hyps, [refs]), dtype=np.float64)


def _agg(metric, s: np.ndarray) -> float:
    return metric._compute_score_from_stats([int(x) for x in s]).score


def corpus(hyps: list[str], refs: list[str]) -> dict:
    return {"n": len(hyps), "chrf": round(_agg(CHRFPP, _stats(CHRFPP, hyps, refs).sum(0)), 2),
            "bleu": round(_agg(BLEU_, _stats(BLEU_, hyps, refs).sum(0)), 2)}


def interval(hyps: list[str], refs: list[str], b: int = 2000, seed: int = 1) -> list[float]:
    s = _stats(CHRFPP, hyps, refs)
    rng = np.random.default_rng(seed)
    n = len(hyps)
    v = [_agg(CHRFPP, s[rng.integers(0, n, n)].sum(0)) for _ in range(b)]
    return [round(float(x), 2) for x in np.percentile(v, [2.5, 97.5])]


def paired(a: list[str], b: list[str], refs: list[str], n_boot: int = 5000, seed: int = 2) -> dict:
    """Paired bootstrap of chrF++(a) - chrF++(b) over sentences. p is two-sided."""
    sa, sb = _stats(CHRFPP, a, refs), _stats(CHRFPP, b, refs)
    d0 = _agg(CHRFPP, sa.sum(0)) - _agg(CHRFPP, sb.sum(0))
    rng = np.random.default_rng(seed)
    n = len(refs)
    d = np.empty(n_boot)
    for k in range(n_boot):
        i = rng.integers(0, n, n)
        d[k] = _agg(CHRFPP, sa[i].sum(0)) - _agg(CHRFPP, sb[i].sum(0))
    lo, hi = np.percentile(d, [2.5, 97.5])
    p = 2 * min((np.sum(d <= 0) + 1) / (n_boot + 1), (np.sum(d >= 0) + 1) / (n_boot + 1))
    return {"n": n, "diff": round(d0, 2), "ci95": [round(float(lo), 2), round(float(hi), 2)], "p": round(min(float(p), 1.0), 4)}


def references(split: str) -> dict[str, dict]:
    return {r["id"]: r for r in pack.held_out(split)}


def hyps(path: Path) -> dict[str, dict]:
    return {r["id"]: r for r in map(json.loads, open(path, encoding="utf-8"))}


def system_table(systems: dict[str, dict[str, str]], refs: dict[str, dict], direction: str, ids: list[str]) -> dict:
    """systems: name -> {id: hypothesis}. Every system is scored on exactly `ids`."""
    tgt = direction.split("-")[1]
    out = {}
    for name, h in systems.items():
        miss = [i for i in ids if i not in h]
        if miss:
            raise ValueError(f"{name} {direction}: {len(miss)} sentences missing, e.g. {miss[:3]}")
        H, R = [h[i] for i in ids], [refs[i][tgt] for i in ids]
        out[name] = corpus(H, R) | {"ci95": interval(H, R), "by_variety": {}}
        for v in sorted({refs[i]["variety"] for i in ids}):
            k = [j for j, i in enumerate(ids) if refs[i]["variety"] == v]
            out[name]["by_variety"][v] = corpus([H[j] for j in k], [R[j] for j in k])
    return out


def citation_ids(rows: list[dict], allowed: set[str]) -> dict:
    """Existence check: share of cited IDs that name a real entry of the context."""
    cited = [c for r in rows for c in r["cites"]]
    ok = sum(c in allowed for c in cited)
    return {"sentences": len(rows), "with_citation": sum(bool(r["cites"]) for r in rows), "cited": len(cited),
            "exist": ok, "exist_rate": round(ok / len(cited), 4) if cited else None}
