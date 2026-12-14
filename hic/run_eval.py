"""Condition x direction grid. Resumable: finished sentences are never sent twice.

Outputs go to $HIC_PRIVATE_DIR/runs/<split>/<condition>.<direction>.jsonl (full text, private);
`hic score` writes the publishable numbers to results/.
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import random
import threading
from collections import defaultdict
from pathlib import Path

from . import client, pack, retrieve, task, tokens

SIZES = {"T32": 32_000, "T128": 128_000, "T512": 512_000, "T1M": 1_000_000, "T2M": 2_000_000}
# blocks left out of FULL: NEWS does not fit in the window beside the rest
FULL_WITHOUT = {"NEWS"}
ABLATE = {"noGRAM": {"LHN", "HEW"}, "noLRN": {"LRN"}, "noLEX": {"HLX", "VRB"}, "noPAR": {"PAR"},
          "noNT": {"NT"}, "noNAR": {"NAR", "IGT"}, "noMONO": {"MONO"}, "noBIT": {"BIT"}, "noNEW": {"NEW"}}


def split_rows(split: str, n: int | None = None) -> list[dict]:
    """Held-out rows in a fixed order that is balanced by variety and length, so every prefix is a fair subset."""
    rows = pack.held_out(split)
    groups = defaultdict(list)
    for r in sorted(rows, key=lambda r: r["id"]):
        k = len(r["en"].split())
        groups[(r["variety"], 0 if k <= 6 else 1 if k <= 11 else 2)].append(r)
    rng = random.Random(2026)
    keyed = []
    for g in sorted(groups):
        rng.shuffle(groups[g])
        m = len(groups[g])
        keyed += [((i + rng.random()) / m, r) for i, r in enumerate(groups[g])]
    out = [r for _, r in sorted(keyed, key=lambda x: x[0])]
    return out[:n] if n else out


def full_entries(cond: str = "FULL") -> list[dict]:
    drop = set(FULL_WITHOUT)
    if cond.startswith("FULL-"):
        drop |= ABLATE[cond.split("-", 1)[1]]
    return [e for e in pack.load() if e["block"] not in drop]


def context_for(cond: str, rows: list[dict], direction: str) -> str | None:
    """The only thing that differs between conditions."""
    if cond == "C0":
        return None
    if cond.startswith("FULL"):  # includes FULL+R32, which adds its passages to the question instead
        return pack.render(full_entries(cond))
    if cond in SIZES:
        return pack.render(pack.subset(full_entries(), SIZES[cond], tokens.estimate))
    if cond.startswith("R"):
        base, _, without = cond.partition("-")  # "R128-noNEW": retrieve from the corpus minus one block
        return retrieve.context(base, rows, direction, full_entries(f"FULL-{without}" if without else "FULL"))
    raise ValueError(cond)


_w = threading.Lock()


def run(cond: str, direction: str, split: str = "test", n: int | None = 300, batch: int = 25, effort: str = "high",
        workers: int = 3, tag: str = "") -> Path:
    out = pack.private_dir() / "runs" / split / f"{cond}{tag}.{direction}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = split_rows(split, n)
    done = {json.loads(x)["id"] for x in open(out, encoding="utf-8")} if out.exists() else set()
    static = None if cond.startswith("R") else context_for(cond, [], direction)

    def one(chunk: list[dict], depth: int = 0):
        ctx = static if not cond.startswith("R") else context_for(cond, chunk, direction)
        ask = task.user(chunk, direction, ctx is not None)
        extra = 0
        if "+R" in cond:  # whole corpus in the cached prefix, the retriever's best matches repeated beside the question
            near = context_for("R" + cond.split("+R")[1], chunk, direction)
            extra = tokens.estimate(near)
            ask = task.P.joinpath("pointers.txt").read_text(encoding="utf-8").format(near=near, ask=ask)
        msgs = [{"role": "system", "content": task.system(ctx)}, {"role": "user", "content": ask}]
        est = tokens.estimate(msgs[0]["content"]) if cond.startswith("R") or ctx is None else one.est
        r = client.complete(msgs, est_tokens=est + extra + 3000, effort=effort, tag=f"{split}/{cond}{tag}/{direction}",
                            log_path=pack.private_dir() / "usage.jsonl")
        got = task.parse(r.text, len(chunk))
        with _w, open(out, "a", encoding="utf-8") as f:
            for i, g in sorted(got.items()):
                f.write(json.dumps({"id": chunk[i]["id"], "hyp": g["translation"], "cites": g["cites"],
                                    "prompt_tokens": r.prompt_tokens}, ensure_ascii=False) + "\n")
        miss = [c for i, c in enumerate(chunk) if i not in got]
        if miss:  # kept for inspection: is it a format slip, a cut-off answer or a refusal?
            with _w, open(pack.private_dir() / "runs/incomplete.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"run": f"{split}/{cond}{tag}/{direction}", "missing": len(miss), "reply": r.text}, ensure_ascii=False) + "\n")
        print(f"{split} {cond}{tag} {direction}: {len(got)}/{len(chunk)} ok, {r.prompt_tokens:,} in "
              f"({r.cached_tokens:,} cached), {r.completion_tokens:,} out, {r.seconds:.0f}s, {r.finish_reason}", flush=True)
        if miss and depth < 3:
            one(miss, depth + 1)

    one.est = tokens.estimate(static) if static else 0
    # fixed batches, so a resumed run sends the same groups
    chunks = [[r for r in rows[i : i + batch] if r["id"] not in done] for i in range(0, len(rows), batch)]
    chunks = [c for c in chunks if c]
    if not chunks:
        return out
    with cf.ThreadPoolExecutor(workers) as ex:
        if static and len(chunks) > 1:  # first call warms the prefix cache
            one(chunks.pop(0))
        for f in cf.as_completed([ex.submit(one, c) for c in chunks]):
            f.result()
    return out
