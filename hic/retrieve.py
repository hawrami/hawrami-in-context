"""Hybrid retriever: the baseline the full context has to beat.

It searches the same entries the full context contains (grammars, glossaries and all parallel text) with four
rankers, fuses them with reciprocal rank fusion, and fills a token budget per batch:

  words    BM25 over words of the source language (Hawrami spelling systems folded together, English stemmed)
  chars    BM25 over character 4-grams, which catches Hawrami inflection and spelling variation
  xscript  BM25 over consonant skeletons, so an Arabic-script query finds Latin-script glossaries and narratives
  dense    multilingual sentence embeddings (ONNX on CPU)

Lexicon and grammar get their own share of the budget so that sentence pairs cannot crowd them out.
Settings in CONFIG were chosen on the validation split (numbers in results/val_tuning.json).
"""
from __future__ import annotations

import hashlib
import math
import os
import re
from collections import Counter, defaultdict
from functools import lru_cache

import numpy as np

from . import pack, tokens
from .normalize import skeleton

BUDGET = {"R32": 32_000, "R128": 128_000}
EMBED = os.environ.get("HIC_EMBED", "minishlab/potion-multilingual-128M")
GROUP = {"guide": "guide", "grammar": "grammar", "lexicon": "lexicon", "parallel": "pairs", "mono": "pairs"}
CONFIG = {"share": {"grammar": 0.06, "lexicon": 0.12, "pairs": 0.82}, "rrf_k": 60, "depth": 400,
          "weights": {"words": 1.0, "chars": 1.0, "xscript": 0.7, "dense": 1.2},
          # spelling label of the target: a mild preference for pairs that carry a label, so the style is visible
          "par_bonus": 1.15}

_LAT = str.maketrans({"š": "ʃ", "ş": "ʃ", "č": "ʧ", "ç": "ʧ", "ǰ": "ʤ", "j": "ʒ", "ž": "ʒ", "c": "ʤ", "ḏ": "d", "ḍ": "d",
                      "đ": "d", "ṯ": "t", "ẖ": "h", "ħ": "h", "ḥ": "h", "ł": "l", "ř": "r", "γ": "ɣ", "ğ": "ɣ", "ʿ": None,
                      "ʷ": None, "ŋ": "n"})
_ARA = {"ب": "b", "پ": "p", "ت": "t", "ط": "t", "ج": "ʤ", "چ": "ʧ", "ح": "h", "خ": "x", "د": "d", "ر": "r", "ز": "z",
        "ذ": "z", "ض": "z", "ظ": "z", "ژ": "ʒ", "س": "s", "ص": "s", "ث": "s", "ش": "ʃ", "غ": "ɣ", "ف": "f", "ڤ": "v",
        "ق": "q", "ک": "k", "گ": "g", "ل": "l", "م": "m", "ن": "n"}
_CONS = set("bptʤʧhxdrzʒsʃɣfvqkglmn")


def cons(word: str) -> str:
    """Consonant skeleton shared by Arabic script and the Hewrami Latin alphabet.

    w, y and h are left out: the scripts write them too differently (h is also the vowel 'ae' in older spelling)."""
    import unicodedata

    if re.search(r"[؀-ۿ]", word):
        s = "".join(_ARA.get(c, "") for c in skeleton(word))
    else:
        s = word.lower()
        s = s.translate(_LAT)
        s = "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))
        s = "".join(c for c in s if c in _CONS)
    s = s.replace("h", "").replace("v", "w")
    return re.sub(r"(.)\1+", r"\1", s)


_STOP = set("the a an of to in and is was were be been it its that this he she they his her their i you we my your our "
            "for on at by with as from had has have not but so or if then there what who which when will would him them "
            "me us do did does are am no".split())


def stem(w: str) -> str:
    for suf in ("ingly", "edly", "ing", "ied", "ies", "ed", "es", "s", "ly"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[: -len(suf)]
            return w[:-1] if len(w) > 3 and w[-1] == w[-2] and w[-1] not in "ls" else w.rstrip("e")
    return w.rstrip("e") if len(w) > 3 else w


def en_terms(s: str) -> list[str]:
    ws = re.findall(r"[a-z]+", s.lower().replace("'s", " "))
    return [stem(w) for w in ws if w not in _STOP] or ws


def grams(s: str, n: int = 4) -> list[str]:
    out = []
    for w in s.split():
        w = f"#{w}#"
        out += [w[i : i + n] for i in range(max(1, len(w) - n + 1))]
    return out


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.2, b: float = 0.6):
        self.n = len(docs)
        ln = np.array([len(d) for d in docs], np.float32)
        avg = ln[ln > 0].mean() if (ln > 0).any() else 1.0
        post = defaultdict(list)
        for i, d in enumerate(docs):
            for t, c in Counter(d).items():
                post[t].append((i, c))
        self.post = {}
        for t, p in post.items():
            ids = np.fromiter((x[0] for x in p), np.int32, len(p))
            tf = np.fromiter((x[1] for x in p), np.float32, len(p))
            idf = math.log(1 + (self.n - len(p) + 0.5) / (len(p) + 0.5))
            self.post[t] = ids, idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * ln[ids] / avg))

    def scores(self, q: list[str]) -> np.ndarray:
        s = np.zeros(self.n, np.float32)
        for t in set(q):
            if t in self.post:
                ids, w = self.post[t]
                s[ids] += w
        return s


@lru_cache(maxsize=1)
def _model():
    from fastembed import TextEmbedding

    return TextEmbedding(EMBED, cache_dir=str(pack.private_dir() / "cache/fastembed"), threads=2)


def embed(texts: list[str], cache: bool = False) -> np.ndarray:
    p = None
    if cache:
        h = hashlib.sha256("\0".join([EMBED, *texts]).encode()).hexdigest()[:16]
        p = pack.private_dir() / f"cache/emb-{h}.npy"
        if p.exists():
            return np.load(p)
    uniq = {t: i for i, t in enumerate(sorted({t[:300] for t in texts}, key=len))}  # sorted: less padding
    u = np.stack(list(_model().embed(list(uniq), batch_size=32))).astype(np.float32)
    v = u[[uniq[t[:300]] for t in texts]]
    v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
    if p:
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p, v)
    return v


def _top(s: np.ndarray, k: int) -> np.ndarray:
    k = min(k, int((s > 0).sum()))
    if k == 0:
        return np.empty(0, int)
    i = np.argpartition(-s, k - 1)[:k]
    return i[np.lexsort((i, -s[i]))]


class Retriever:
    def __init__(self, entries: list[dict], direction: str, dense: bool = True):
        self.entries, self.src = entries, direction.split("-")[0]
        self.cost = np.array([tokens.estimate(e["text"]) + 6 for e in entries])
        self.group = np.array([GROUP.get(e["kind"], "pairs") for e in entries])
        self.par = np.array([e["block"] == "PAR" for e in entries])
        self.head = tokens.estimate(pack.render([])) + 900  # block headers
        if self.src == "en":
            key = [e.get("en") or (e["text"] if e["kind"] in ("grammar", "guide") else "") for e in entries]
            self.bm = {"words": BM25([en_terms(k) for k in key]), "chars": BM25([grams(k.lower()) for k in key])}
        else:
            key = [e.get("hac") or (e["text"] if e["kind"] in ("grammar", "guide", "lexicon") else "") for e in entries]
            sk = [skeleton(k) if re.search(r"[؀-ۿ]", k) else "" for k in key]
            self.bm = {"words": BM25([s.split() for s in sk]), "chars": BM25([grams(s) for s in sk])}
            lat = [e.get("lat") or (e["text"] if e["kind"] in ("grammar", "guide") else "") for e in entries]
            self.bm["xscript"] = BM25([[c for w in x.split() if len(c := cons(w)) > 1] for x in lat])
        self.dense = None
        if dense:
            self.has = np.array([bool(k.strip()) for k in key])
            self.dense = embed([k if k.strip() else "-" for k in key], cache=True)

    def rank(self, q: str, qv: np.ndarray | None) -> np.ndarray:
        w, sc = CONFIG["weights"], {}
        if self.src == "en":
            sc["words"], sc["chars"] = self.bm["words"].scores(en_terms(q)), self.bm["chars"].scores(grams(q.lower()))
        else:
            s = skeleton(q)
            sc["words"], sc["chars"] = self.bm["words"].scores(s.split()), self.bm["chars"].scores(grams(s))
            sc["xscript"] = self.bm["xscript"].scores([c for x in q.split() if len(c := cons(x)) > 1])
        if qv is not None:
            sc["dense"] = (self.dense @ qv) * self.has
        fused = np.zeros(len(self.entries), np.float32)
        # ranks are taken inside each group: a glossary line and a sentence pair are not comparable
        for g in ("pairs", "lexicon", "grammar"):
            m = self.group == g
            for name, s in sc.items():
                i = _top(np.where(m, s, 0), CONFIG["depth"])
                fused[i] += w[name] / (CONFIG["rrf_k"] + np.arange(1, len(i) + 1))
        fused[self.par] *= CONFIG["par_bonus"]
        return fused

    def context(self, queries: list[str], budget: int) -> list[dict]:
        """Round-robin over the sentences of the batch so that each gets an equal share of the budget."""
        take = set(np.flatnonzero(self.group == "guide").tolist())
        left = budget - self.head - int(sum(self.cost[i] for i in take))
        qv = embed(queries) if self.dense is not None else [None] * len(queries)
        fused = [self.rank(q, v) for q, v in zip(queries, qv)]
        spare = 0.0
        for g in ("grammar", "lexicon", "pairs"):
            room = left * CONFIG["share"][g] + spare
            order = [iter(_top(np.where(self.group == g, f, 0), 4000).tolist()) for f in fused]
            while order and room > 30:
                for it in list(order):
                    for i in it:
                        if i not in take and self.cost[i] <= room:
                            take.add(i)
                            room -= self.cost[i]
                            break
                    else:
                        order.remove(it)
            spare = room
        return [self.entries[i] for i in sorted(take)]


_cache: dict = {}


def retriever(entries: list[dict], direction: str) -> Retriever:
    k = (direction, len(entries))
    if k not in _cache:
        _cache[k] = Retriever(entries, direction)
    return _cache[k]


def context(cond: str, rows: list[dict], direction: str, entries: list[dict]) -> str:
    r = retriever(entries, direction)
    return pack.render(r.context([x[direction.split("-")[0]] for x in rows], BUDGET[cond.split("@")[0]]))
