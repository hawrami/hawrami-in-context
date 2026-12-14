"""hic: pack | translate | eval | score | plot | serve"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import client, pack, run_eval, task, tokens

ROOT = Path(__file__).resolve().parent.parent


def cmd_pack(a):
    es = pack.load(sample=True) if a.sample else run_eval.full_entries()
    text = pack.render(es)
    by = {}
    for e in es:
        by.setdefault(e["block"], [0, 0])
        by[e["block"]][0] += 1
        by[e["block"]][1] += tokens.raw(e["text"])
    for k, (n, t) in by.items():
        print(f"{k:5} {n:6,} entries {t:10,} tokens (o200k)")
    print(f"total {len(es):,} entries, {tokens.raw(text):,} o200k tokens, about {tokens.estimate(text):,} Savant tokens")
    print("sha256", pack.digest(text))
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")


def cmd_translate(a):
    es = pack.load(sample=True) if a.sample else run_eval.full_entries()
    if a.mode == "rag":
        from . import retrieve

        row = {"en": a.text, "hac": a.text, "variety": a.variety, "orth": a.orth}
        ctx = pack.render(retrieve.Retriever(es, a.direction).context([row[a.direction.split("-")[0]]], a.budget))
    else:
        ctx = pack.render(es)
    row = {"en": a.text, "hac": a.text, "variety": a.variety, "orth": a.orth}
    msgs = [{"role": "system", "content": task.system(ctx)}, {"role": "user", "content": task.user([row], a.direction)}]
    r = client.complete(msgs, est_tokens=tokens.estimate(ctx) + 3000, effort=a.effort)
    got = task.parse(r.text, 1)
    print(json.dumps(got.get(0, {"raw": r.text}), ensure_ascii=False, indent=1))
    print(f"{r.prompt_tokens:,} prompt tokens ({r.cached_tokens:,} cached), {r.seconds:.0f}s", file=sys.stderr)


def cmd_eval(a):
    for c in a.conditions:
        for d in a.directions:
            run_eval.run(c, d, a.split, a.n, a.batch, a.effort, a.workers, a.tag)


def cmd_score(a):
    from . import report

    report.main(a.split)


def cmd_plot(a):
    from . import plot

    plot.main()


def cmd_serve(a):
    import os

    import uvicorn

    if a.sample:
        os.environ["HIC_SAMPLE"] = "1"
    uvicorn.run("app.server:app", host=a.host, port=a.port)


def cmd_sets(a):
    from . import pack, setqa

    if a.what == "coverage":
        c = setqa.coverage()
        (pack.ROOT / "results/sets_coverage.json").write_text(json.dumps(c, indent=1), encoding="utf-8")
        for cond, v in c.items():
            print(cond, f"mean {sum(v.values()) / len(v):.0%}", v)
    elif a.what == "run":
        for cond in a.cond:
            setqa.run(cond, workers=a.workers if cond != "FULL" else 1)
    else:
        setqa.score()


def main(argv=None):
    p = argparse.ArgumentParser(prog="hic", description=__doc__)
    s = p.add_subparsers(required=True)
    q = s.add_parser("pack", help="build the context and report its size")
    q.add_argument("--sample", action="store_true")
    q.add_argument("--out")
    q.set_defaults(f=cmd_pack)
    q = s.add_parser("translate", help="translate one sentence")
    q.add_argument("text")
    q.add_argument("--direction", choices=["en-hac", "hac-en"], default="en-hac")
    q.add_argument("--variety", default="Lhon")
    q.add_argument("--orth", default="Hawrami")
    q.add_argument("--mode", choices=["full", "rag"], default="full")
    q.add_argument("--budget", type=int, default=128_000)
    q.add_argument("--effort", default="low")
    q.add_argument("--sample", action="store_true")
    q.set_defaults(f=cmd_translate)
    q = s.add_parser("eval", help="run conditions on a held-out split (resumable)")
    q.add_argument("conditions", nargs="+")
    q.add_argument("--directions", nargs="+", default=["hac-en", "en-hac"])
    q.add_argument("--split", default="val", choices=["val", "test", "listen"])
    q.add_argument("--n", type=int, default=300)
    q.add_argument("--batch", type=int, default=25)
    q.add_argument("--effort", default="high")
    q.add_argument("--workers", type=int, default=3)
    q.add_argument("--tag", default="")
    q.set_defaults(f=cmd_eval)
    q = s.add_parser("score", help="score finished runs into results/")
    q.add_argument("--split", default="test", choices=["val", "test", "listen"])
    q.set_defaults(f=cmd_score)
    q = s.add_parser("sets", help="whole-corpus questions (docs/set_questions.md)")
    q.add_argument("what", choices=["coverage", "run", "score"])
    q.add_argument("--cond", nargs="*", default=["FULL", "R128F", "R500F", "R128", "R500"])
    q.add_argument("--workers", type=int, default=1)
    q.set_defaults(f=cmd_sets)
    s.add_parser("plot", help="draw the charts from results/").set_defaults(f=cmd_plot)
    q = s.add_parser("serve", help="run the demo")
    q.add_argument("--host", default="127.0.0.1")
    q.add_argument("--port", type=int, default=8787)
    q.add_argument("--sample", action="store_true")
    q.set_defaults(f=cmd_serve)
    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
