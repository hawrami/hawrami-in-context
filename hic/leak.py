"""Leak filter: nothing in the context may contain, or nearly contain, a held-out sentence.

An entry is dropped when, on any language side, it
  * shares a word 6-gram with a held-out sentence, or
  * contains a whole held-out sentence of 3-5 words, or equals a shorter one, or
  * reaches chrF >= 80 against a held-out sentence.
Matching runs on `skeleton()` text, so spelling variants do not hide a leak.
"""
from __future__ import annotations

from collections import Counter, defaultdict

from .normalize import words

N = 6


def _grams(s: str, n: int) -> Counter:
    s = s.replace(" ", "")
    return Counter(s[i : i + n] for i in range(len(s) - n + 1))


def chrf(hyp: str, ref: str, order: int = 6) -> float:
    """Plain sentence chrF2 (characters only) for near-duplicate detection; not the reported metric."""
    p = r = 0.0
    k = 0
    for n in range(1, order + 1):
        h, g = _grams(hyp, n), _grams(ref, n)
        th, tg = sum(h.values()), sum(g.values())
        if not th or not tg:
            continue
        m = sum((h & g).values())
        p, r, k = p + m / th, r + m / tg, k + 1
    if not k or p + r == 0:
        return 0.0
    p, r = p / k, r / k
    return 100 * 5 * p * r / (4 * p + r)


class LeakFilter:
    def __init__(self, held_out: list[dict], sides=("en", "hac", "fa")):
        self.sides = sides
        self.gram6: dict[str, dict] = {s: {} for s in sides}
        self.short: dict[str, dict] = {s: {} for s in sides}
        self.full: dict[str, dict] = {s: {} for s in sides}
        self.inv: dict[str, dict] = {s: defaultdict(set) for s in sides}
        for row in held_out:
            for s in sides:
                w = words(row.get(s) or "")
                if not w:
                    continue
                txt = " ".join(w)
                self.full[s][txt] = row["id"]
                if len(w) >= N:
                    for i in range(len(w) - N + 1):
                        self.gram6[s][tuple(w[i : i + N])] = row["id"]
                elif len(w) >= 3:
                    self.short[s][tuple(w)] = row["id"]
                for t in set(w):
                    self.inv[s][t].add(txt)

    def check(self, entry: dict) -> tuple[str, str] | None:
        """Return (held-out id, reason) if the entry leaks, else None."""
        for s in self.sides:
            w = words(entry.get(s) or "")
            if not w:
                continue
            txt = " ".join(w)
            if txt in self.full[s]:
                return self.full[s][txt], f"{s}:exact"
            for i in range(len(w) - N + 1):
                hit = self.gram6[s].get(tuple(w[i : i + N]))
                if hit:
                    return hit, f"{s}:6gram"
            for n in (3, 4, 5):
                for i in range(len(w) - n + 1):
                    hit = self.short[s].get(tuple(w[i : i + n]))
                    if hit:
                        return hit, f"{s}:contains"
            if len(w) >= 3:
                votes = Counter(t for x in set(w) for t in self.inv[s].get(x, ()) if len(self.inv[s][x]) < 400)
                # every candidate that shares half its words, in a fixed order, so that two runs always agree
                for cand in sorted(c for c, v in votes.items() if v * 2 >= len(c.split())):
                    if 0.6 < len(cand) / max(1, len(txt)) < 1.67 and chrf(txt, cand) >= 80:
                        return self.full[s][cand], f"{s}:chrf80"
        return None
