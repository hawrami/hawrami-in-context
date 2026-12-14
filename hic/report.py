"""Score every finished run of a split into results/<split>.json and a Markdown table.

All systems in one direction are scored on the same sentences: the longest common prefix of the fixed evaluation
order that FULL and the retrieval baseline have finished. Conditions that stopped earlier are scored on their own prefix and
compared with FULL on that prefix, and the table says so.

Runs come from $HIC_PRIVATE_DIR/runs. Without any, the published outputs in results/runs are scored and printed, and results/ is not touched."""
from __future__ import annotations

import json

from . import pack, run_eval, score

ORDER = ["C0", "R32", "R128", "T128", "T512", "T1M", "T2M", "FULL", "FULL+R32", "FULL-bundled", "FULL-noGRAM", "FULL-noLRN", "FULL-noLEX",
         "FULL-noNEW", "FULL-noPAR", "FULL-noBIT", "FULL-noNT", "FULL-noNAR", "FULL-noMONO", "Glimmer-base", "Glimmer-v1", "Glimmer-v2"]


def name_key(n: str):
    return (ORDER.index(n) if n in ORDER else 99, n)


def main(split: str = "test", base: str = "FULL", out_name: str | None = None) -> dict:
    try:
        refs = score.references(split)
    except FileNotFoundError as e:
        raise SystemExit(f"The reference sentences for {split!r} are not in the repository ({e.filename}). results/ was left unchanged.") from None
    order = [r["id"] for r in run_eval.split_rows(split)]
    res: dict = {"split": split, "metric": "chrF++ (sacrebleu, word order 2)", "directions": {}}
    folder = pack.private_dir() / "runs" / split
    published = not any(folder.glob("*.jsonl"))
    if published:
        folder = pack.ROOT / "results/runs" / split
        if not any(folder.glob("*.jsonl")):
            raise SystemExit(f"No runs to score for {split!r}: run `hic eval` first. results/ was left unchanged.")
    for d in ("hac-en", "en-hac"):
        files = {p.name[: -len(f".{d}.jsonl")]: p for p in folder.glob(f"*.{d}.jsonl")}
        runs = {n: score.hyps(p) for n, p in files.items()}
        prefix = {}
        for n, h in runs.items():
            k = next((i for i, x in enumerate(order) if x not in h), len(order))
            if k:
                prefix[n] = k
        if not prefix:
            continue
        main_n = prefix.get(base) or max(prefix.values())
        tgt = d.split("-")[1]
        table = {}
        for n in sorted(prefix, key=name_key):
            k = min(prefix[n], main_n)
            ids = order[:k]
            h = {i: runs[n][i]["hyp"] for i in ids}
            row = score.system_table({n: h}, refs, d, ids)[n]
            toks = [runs[n][i]["prompt_tokens"] for i in ids if runs[n][i].get("prompt_tokens")]
            if toks:
                row["prompt_tokens_mean"] = round(sum(toks) / len(toks))
            if n != base and base in runs:
                row["full_minus_this"] = score.paired([runs[base][i]["hyp"] for i in ids], [h[i] for i in ids],
                                                      [refs[i][tgt] for i in ids])
            table[n] = row
        res["directions"][d] = {"n": main_n, "systems": table}
        parts = [n for n in prefix if n in run_eval.SIZES]
        parts = [n for n in parts if 2 * prefix[n] > max(prefix[m] for m in parts)]  # leave out a size that has barely started: it would cut every point short
        if parts and base in runs:  # context-size curve: every point on the same sentences, FULL included
            k = min([prefix[n] for n in parts if n in prefix] + [main_n])
            ids = order[:k]
            names = [n for n in ("C0", "R128", *run_eval.SIZES, base, "Glimmer-v2") if prefix.get(n, 0) >= k]
            curve = {}
            for n in names:
                h = {i: runs[n][i]["hyp"] for i in ids}
                curve[n] = score.system_table({n: h}, refs, d, ids)[n]
                toks = [runs[n][i]["prompt_tokens"] for i in ids if runs[n][i].get("prompt_tokens")]
                if toks:
                    curve[n]["prompt_tokens_mean"] = round(sum(toks) / len(toks))
            res["directions"][d]["curve"] = {"n": k, "systems": curve}
        if base in runs and "R128" in runs:  # looked at after the fact: exploratory, not a tested claim
            ids = [i for i in order[:main_n] if i in runs["R128"]]
            cut = lambda i: len(refs[i]["en"].split())
            groups = {f"variety {v}": [i for i in ids if refs[i]["variety"] == v] for v in sorted({refs[i]["variety"] for i in ids})}
            groups |= {"1 to 6 words": [i for i in ids if cut(i) <= 6], "7 to 11 words": [i for i in ids if 6 < cut(i) <= 11],
                       "12 or more words": [i for i in ids if cut(i) > 11]}
            res["directions"][d]["exploratory_full_vs_r128"] = {
                g: {"n": len(x), "full": round(score.corpus([runs[base][i]["hyp"] for i in x], [refs[i][tgt] for i in x])["chrf"], 1),
                    "r128": round(score.corpus([runs["R128"][i]["hyp"] for i in x], [refs[i][tgt] for i in x])["chrf"], 1),
                    "full_minus_r128": score.paired([runs[base][i]["hyp"] for i in x], [runs["R128"][i]["hyp"] for i in x],
                                                    [refs[i][tgt] for i in x])} for g, x in groups.items() if len(x) > 5}
    if published:
        print(table_md(res, base))
        print("Scored from the published outputs in results/runs, without the Glimmer rows. results/ was left unchanged.")
        return res
    out = pack.ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / f"{out_name or split}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    md = table_md(res, base)
    (out / f"{out_name or split}.md").write_text(md, encoding="utf-8")
    print(md)
    return res


def table_md(res: dict, base: str) -> str:
    L = []
    for d, x in res["directions"].items():
        a, b = ("Hawrami", "English") if d == "hac-en" else ("English", "Hawrami")
        L += [f"### {a} to {b} ({res['split']})", "",
              f"| System | Sentences | Context tokens | chrF++ (95% CI) | BLEU | {base} minus this (95% CI) | p |",
              "| --- | ---: | ---: | --- | ---: | --- | ---: |"]
        for n, r in x["systems"].items():
            f = r.get("full_minus_this")
            L.append(f"| {n} | {r['n']} | {r.get('prompt_tokens_mean', 0) or '-':,} | ".replace("'-'", "-")
                     if r.get("prompt_tokens_mean") else f"| {n} | {r['n']} | - | ")
            L[-1] += (f"{r['chrf']:.1f} ({r['ci95'][0]:.1f} to {r['ci95'][1]:.1f}) | {r['bleu']:.1f} | "
                      + (f"{f['diff']:+.1f} ({f['ci95'][0]:+.1f} to {f['ci95'][1]:+.1f}) | {f['p']:.3f} |" if f else "- | - |"))
        g = x.get("exploratory_full_vs_r128")
        if g:
            L += ["", "Exploratory breakdown (groups looked at after the run, no correction for multiple looks):", "",
                  "| Group | Sentences | FULL | R128 | FULL minus R128 (95% CI) |", "| --- | ---: | ---: | ---: | --- |"]
            L += [f"| {k} | {v['n']} | {v['full']} | {v['r128']} | {v['full_minus_r128']['diff']:+.1f} "
                  f"({v['full_minus_r128']['ci95'][0]:+.1f} to {v['full_minus_r128']['ci95'][1]:+.1f}) |" for k, v in g.items()]
        L.append("")
    return "\n".join(L)
