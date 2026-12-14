"""Whole-corpus questions: answers that are complete sets or absences (docs/set_questions.md).

    uv run hic sets coverage|run|score
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import re
import unicodedata

import numpy as np

from . import client, pack, retrieve, run_eval, task, tokens

FILE = pack.ROOT / "corpus/eval/set_questions.jsonl"
BUDGET = {"R128": 128_000, "R500": 500_000, "R128F": 128_000, "R500F": 500_000}  # F: with the metadata filter
CONDS = ["FULL", "R128F", "R500F", "R128", "R500"]
DEPTH = 4000
WEIGHTS = {"words": 1.0, "chars": 0.3, "xscript": 0.7, "dense": 0.3}  # chosen to put the most evidence in view


def questions() -> list[dict]:
    return [json.loads(x) for x in open(FILE, encoding="utf-8")]


def norm(kind: str, s: str) -> str:
    """Light normalisation only: a wrong letter stays wrong."""
    s = unicodedata.normalize("NFC", str(s)).strip().strip("\"'`.,;:[]").replace("‌", "")
    if kind == "ar":
        return s.translate(str.maketrans({"ي": "ی", "ك": "ک"})).strip("ـ")
    if kind == "id":
        m = re.search(r"(\d+)$", s)
        return m[1] if m else s
    if kind == "code":
        return s.split(".")[0].split()[-1].upper() if s else s
    if kind == "gloss":
        return re.sub(r"\.(M|F).*$", "", s).lower().replace(" ", "_")
    s = s.lower()
    if kind == "stem":
        s = re.split(r"[,(/ ]", s)[0]
    s = "".join(c for c in unicodedata.normalize("NFD", s) if c != "́")  # accent marks
    return re.sub(r"[-=∅ø()\s]", "", unicodedata.normalize("NFC", s))


class Retriever:
    """The translation baseline's four rankers over the full text of every entry, ID included, in one shared ranking."""

    def __init__(self, entries: list[dict]):
        self.entries = entries
        docs = [f"{e['id']} {e['text']}" for e in entries]
        self.cost = np.array([tokens.estimate(d) + 6 for d in docs])
        self.bm = {"words": retrieve.BM25([self.terms(d) for d in docs]),
                   "chars": retrieve.BM25([retrieve.grams(d.lower()) for d in docs]),
                   "xscript": retrieve.BM25([[c for w in d.split() if len(c := retrieve.cons(w)) > 1] for d in docs])}
        self.vec = retrieve.embed(docs, cache=True)
        self.guide = np.array([retrieve.GROUP.get(e["kind"]) == "guide" for e in entries])

    @staticmethod
    def terms(s: str) -> list[str]:
        return [retrieve.stem(w) if w.isascii() else w for w in re.findall(r"\w+", s.lower())]

    def named(self, question: str) -> np.ndarray:
        """Self-query filter: the entries whose block, variety and spelling label the question names."""
        blocks = {b for b in ("PAR", "NAR", "IGT", "VRB", "HLX", "HEW", "NT", "MONO") if re.search(rf"\b{b}\b", question)}
        vs = [v for v in ("Jawaru", "Lhon", "Takht") if v in question]
        lab = re.search(r"label (H|V1)\b", question)
        lab = {"H": "Hawrami", "V1": "Hawrami_var_1"}[lab[1]] if lab else None

        def ok(e):
            if e["block"] not in blocks:
                return False
            return e["block"] != "PAR" or ((not vs or any(v in (e.get("variety") or "") for v in vs)) and (not lab or e.get("orth") == lab))

        return np.array([ok(e) for e in self.entries])

    def context(self, question: str, budget: int, use_filter: bool = False) -> list[dict]:
        w = WEIGHTS
        sc = {"words": self.bm["words"].scores(self.terms(question)),
              "chars": self.bm["chars"].scores(retrieve.grams(question.lower())),
              "xscript": self.bm["xscript"].scores([c for x in question.split() if len(c := retrieve.cons(x)) > 1]),
              "dense": self.vec @ retrieve.embed([question])[0]}
        fused = np.zeros(len(self.entries))
        for name, s in sc.items():
            i = retrieve._top(s, DEPTH)
            fused[i] += w[name] / (retrieve.CONFIG["rrf_k"] + np.arange(1, len(i) + 1))
        if use_filter:  # named entries first, everything else after them
            fused += 10 * self.named(question)
        take = set(np.flatnonzero(self.guide).tolist())
        left = budget - tokens.estimate(pack.render([])) - 900 - int(sum(self.cost[i] for i in take))
        for i in np.argsort(-fused, kind="stable").tolist():
            if i not in take and self.cost[i] <= left:
                take.add(i)
                left -= self.cost[i]
                if left < 40:
                    break
        return [self.entries[i] for i in sorted(take)]


_R: list = []


def _retriever(entries: list[dict]) -> Retriever:
    if not _R:
        _R.append(Retriever(entries))
    return _R[0]


def prompt(q: dict) -> str:
    return (task.P / "sets.txt").read_text(encoding="utf-8").strip().format(question=q["question"])


def contexts(cond: str, qs: list[dict]) -> dict[str, list[dict]]:
    entries = run_eval.full_entries()
    if cond == "FULL":
        return {q["id"]: entries for q in qs}
    r = _retriever(entries)
    return {q["id"]: r.context(q["question"], BUDGET[cond], cond.endswith("F")) for q in qs}


def covered(q: dict, ids: set[str]) -> float:
    """Share of the true items whose evidence is in view. Every group needs one entry in view."""
    return float(np.mean([all(any(i in ids for i in g) for g in it["ev"]) for it in q["items"]]))


def parse(text: str) -> list[dict] | None:
    a, b = text.find("{"), text.rfind("}")
    try:
        items = json.loads(text[a : b + 1])["items"]
    except (ValueError, KeyError, TypeError):
        return None
    return [{"item": str(x.get("item", "")), "cites": [str(c).strip("[] ") for c in x.get("cites") or []]}
            for x in items if isinstance(x, dict)]


def path(cond: str):
    p = pack.private_dir() / f"runs/sets/{cond}.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def run(cond: str, effort: str = "low", workers: int = 1) -> None:
    out, qs = path(cond), questions()
    done = {json.loads(x)["id"] for x in open(out, encoding="utf-8")} if out.exists() else set()
    qs = [q for q in qs if q["id"] not in done]
    ctx = contexts(cond, qs) if qs else {}
    same = pack.render(run_eval.full_entries()) if cond == "FULL" else None

    def one(q: dict):
        msgs = [{"role": "system", "content": task.system(same or pack.render(ctx[q["id"]]))}, {"role": "user", "content": prompt(q)}]
        for _ in range(3):
            r = client.complete(msgs, est_tokens=tokens.estimate(msgs[0]["content"]) + 3000, effort=effort, tag=f"sets/{cond}/{q['id']}",
                                log_path=pack.private_dir() / "usage.jsonl")
            got = parse(r.text)
            if got is not None:
                break
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps({"id": q["id"], "items": got or [], "parsed": got is not None, "prompt_tokens": r.prompt_tokens,
                                "cached_tokens": r.cached_tokens, "seconds": r.seconds, "reply": r.text}, ensure_ascii=False) + "\n")
        print(f"sets {cond} {q['id']}: {len(got or [])} items, {r.prompt_tokens:,} in ({r.cached_tokens:,} cached), "
              f"{r.completion_tokens:,} out, {r.seconds:.0f}s", flush=True)

    with cf.ThreadPoolExecutor(workers) as ex:
        for f in cf.as_completed([ex.submit(one, q) for q in qs]):
            f.result()


def grade(q: dict, items: list[dict]) -> dict:
    n = lambda s: norm(q["kind"], s)  # noqa: E731
    truth = {n(x["key"]): x for x in q["items"]}
    either = {n(a) for a in q["accept"]}
    got = {}
    for x in items:
        got.setdefault(n(x["item"]), []).extend(x["cites"])
    got.pop("", None)
    hit = [k for k in got if k in truth]
    wrong = [k for k in got if k not in truth and k not in either]
    # a citation holds if it names an entry that shows the item (any one of the item's evidence entries)
    good = [k for k in hit if {i for g in truth[k]["ev"] for i in g} & set(got[k])]
    p = len(hit) / (len(hit) + len(wrong)) if hit or wrong else 0.0
    r = len(hit) / len(truth)
    return {"true": len(truth), "given": len(got), "correct": len(hit), "wrong": len(wrong), "recall": r, "precision": p,
            "f1": 2 * p * r / (p + r) if p + r else 0.0, "cited": len(good) / len(hit) if hit else 0.0}


def boot(a: list[float], b: list[float], n: int = 10000) -> tuple[float, float, float]:
    d = np.array(a) - np.array(b)
    m = d[np.random.default_rng(0).integers(0, len(d), (n, len(d)))].mean(1)
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def coverage() -> dict:
    qs = questions()
    out = {}
    for cond in BUDGET:
        c = contexts(cond, qs)
        out[cond] = {q["id"]: round(covered(q, {e["id"] for e in c[q["id"]]}), 3) for q in qs}
    return out


def score() -> None:
    qs = questions()
    cov_file = pack.ROOT / "results/sets_coverage.json"
    cov = json.loads(cov_file.read_text()) if cov_file.exists() else {}
    res = {}
    published = not any(path(c).exists() for c in CONDS)  # a fresh clone: score the published answers, change nothing
    where = (lambda c: pack.ROOT / f"results/runs/sets/{c}.jsonl") if published else path
    for cond in CONDS:
        if where(cond).exists():
            got = {r["id"]: r for r in map(json.loads, open(where(cond), encoding="utf-8"))}
            if all(q["id"] in got for q in qs):  # a condition that is still running is left out
                res[cond] = {q["id"]: grade(q, got[q["id"]]["items"]) for q in qs}
    conds = [c for c in CONDS if c in res]
    if not conds:
        raise SystemExit("No finished runs to score: run `hic sets run` first. results/ was left unchanged.")
    ids = [q["id"] for q in qs if all(q["id"] in res[c] for c in conds)]
    L = ["# Whole-corpus questions", "", f"{len(ids)} questions, frozen before any call (docs/set_questions.md). Task added after validation.", "",
         "| Condition | Recall | Precision | F1 | Citation shows the item | Evidence in view |", "| --- | --- | --- | --- | --- | --- |"]
    mean = lambda c, k: float(np.mean([res[c][i][k] for i in ids]))  # noqa: E731
    for c in conds:
        cv = "100%" if c == "FULL" else f"{np.mean([cov[c][i] for i in ids]):.0%}" if c in cov else "-"
        L.append(f"| {c} | {mean(c, 'recall'):.0%} | {mean(c, 'precision'):.0%} | {mean(c, 'f1'):.0%} | {mean(c, 'cited'):.0%} | {cv} |")
    blank = {c: [i for i in ids if not res[c][i]["given"]] for c in conds}
    L += ["", "Empty or unreadable answers count as zero above. They are counted here, with the means over the questions each condition did answer:", "",
          "| Condition | Empty | Recall when answered | Precision when answered | Wrong items, all questions |", "| --- | ---: | --- | --- | ---: |"]
    for c in conds:
        a = [i for i in ids if i not in blank[c]]
        m = {k: np.mean([res[c][i][k] for i in a]) if a else 0 for k in ("recall", "precision")}
        L.append(f"| {c} | {len(blank[c])} | {m['recall']:.0%} | {m['precision']:.0%} | {sum(res[c][i]['wrong'] for i in ids)} |")
    L += ["", "Means over questions. Paired bootstrap over questions, 95% interval:", ""]
    for c in conds[1:]:
        for k in ("recall", "precision", "f1"):
            d, lo, hi = boot([res["FULL"][i][k] for i in ids], [res[c][i][k] for i in ids])
            L.append(f"- FULL minus {c}, {k}: {d * 100:+.0f} points ({lo * 100:+.0f} to {hi * 100:+.0f})")
    rag = [c for c in conds if c != "FULL"]
    if "FULL" in conds and rag:  # the rule written down before scoring
        best = max(rag, key=lambda c: mean(c, "f1"))
        d, lo, hi = boot([res["FULL"][i]["f1"] for i in ids], [res[best][i]["f1"] for i in ids])
        verdict = "win" if lo > 0 else "loss" if hi < 0 else "tie" + (", inconclusive" if max(-lo, hi) > 0.10 else "")
        L += ["", f"Verdict by the rule in docs/set_questions.md, against the best retrieval version ({best}): **{verdict}**."]
    L += ["", "| Question | True items | " + " | ".join(f"{c} recall / precision" for c in conds) + " | R128 / R500 evidence in view |",
          "| --- | --- | " + "--- | " * (len(conds) + 1)]
    for i in ids:
        cv = " / ".join(f"{cov[c][i]:.0%}" if c in cov else "-" for c in ("R128", "R500"))
        L.append(f"| {i} | {res[conds[0]][i]['true']} | " + " | ".join(
            f"{res[c][i]['recall']:.0%} / {res[c][i]['precision']:.0%}" for c in conds) + f" | {cv} |")
    if published:
        print("\n".join(L) + "\n\nScored from the published answers in results/runs/sets. results/ was left unchanged.")
        return
    (pack.ROOT / "results/sets.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (pack.ROOT / "results/sets.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("\n".join(L))


def frozen_hash() -> str:
    return hashlib.sha256(FILE.read_bytes()).hexdigest()[:12]
