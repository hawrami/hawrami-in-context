#!/usr/bin/env python
"""Download the aligned literary sentence pairs and write them as blocks BIT and CKB.

The dataset (Ahmadi, Hameed and Sennrich, IWSLT 2025) is CC BY 4.0 with one more term: "Use of the data to reconstruct any
original literary work is not permitted." So this repo does not carry the text. This script fetches a pinned commit, checks
the files, removes every row that overlaps the PARME validation or test rows, and shuffles the rest with a fixed seed so
that no book can be read in running order. The result goes to $HIC_PRIVATE_DIR/blocks, which git ignores.
"""
import hashlib, json, random, re, sys, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hic import pack  # noqa: E402
from hic.leak import LeakFilter  # noqa: E402
from hic.normalize import nfc, skeleton  # noqa: E402

COMMIT = "6e09a0ff4a813779f3b6fdf4d0b5b58c093f25c9"
URL = "https://raw.githubusercontent.com/DOLMA-NLP/bitext-mining/{}/datasets/manually-aligned/{}.tsv"
SHA = {"HAC-EN": "49f163d15229554bcbedb99451cacd2d06d98ccebf50e455d12a88404eef5929",
       "HAC-CKB": "0176478beee93703ebbc7806b573d87a93b73e04f11d4aff42670a487b821730"}
SEED = 2025


def rows(name):
    with urllib.request.urlopen(URL.format(COMMIT, name), timeout=120) as r:
        raw = r.read()
    if hashlib.sha256(raw).hexdigest() != SHA[name]:
        raise SystemExit(f"{name}.tsv is not the file this project was built with")
    lines = raw.decode("utf-8-sig").replace("\r\n", "\n").split("\n")
    head = lines[0].split("\t")
    return [dict(zip(head, x.split("\t"))) for x in lines[1:] if x.strip()]


def jsonl(p):
    return [json.loads(x) for x in open(p, encoding="utf-8")]


def soft_d(s):
    # d + U+065A is a typist's soft d. These rows follow no PARME spelling label, and the pack header says so.
    return nfc(re.sub("دٚ", "ڎ", s))


def pairs():
    seen = {(skeleton(r["en"]), skeleton(r["hac"])) for r in jsonl(pack.ROOT / "corpus/open/PAR.jsonl")}
    for r in rows("HAC-EN"):
        en, hac = nfc(r["en_sentence"]), soft_d(r["translation"])
        k = (skeleton(en), skeleton(hac))
        if not en or not hac or k in seen or (len(en) > 20 and not 0.35 <= len(hac) / len(en) <= 2.2):
            continue  # empty, already in PARME, or an implausible alignment
        seen.add(k)
        tag = "(Lhon/Tawella/V1) " if r["orthography"] == "Hawrami_var_1" else ""
        yield {"src": "dolma-bitext", "en": en, "hac": hac, "text": f"{tag}HAC: {hac} | EN: {en}"}


def sorani():
    for r in rows("HAC-CKB"):
        a, b = nfc(r["ckb_sentence"]), nfc(r["translation"])
        if a and b:
            yield {"src": "dolma-bitext-ckb", "hac": b, "text": f"HAC: {b} | SORANI: {a}"}


def main():
    held = [r for s in ("val", "test") for r in jsonl(pack.ROOT / f"corpus/eval/parme_{s}.jsonl")]
    leak = LeakFilter(held)
    out = pack.private_dir() / "blocks"
    out.mkdir(parents=True, exist_ok=True)
    for key, got in (("BIT", list(pairs())), ("CKB", list(sorani()))):
        keep = [r for r in got if not leak.check(r)]
        random.Random(SEED).shuffle(keep)
        with open(out / f"{key}.jsonl", "w", encoding="utf-8") as f:
            for i, r in enumerate(keep, 1):
                f.write(json.dumps({"id": f"{key} {i}"} | r, ensure_ascii=False) + "\n")
        print(f"{key}: {len(keep):,} pairs, {len(got) - len(keep)} removed for overlap with held-out rows")
    from hic import run_eval

    text = pack.render(run_eval.full_entries())
    print("context hash:", pack.digest(text))


if __name__ == "__main__":
    main()
