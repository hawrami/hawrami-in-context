"""Blind listening sheet for a judge who understands spoken Hawrami but does not read the script.

  python scripts/make_review.py pick       choose the sentences and shuffle the systems, once
  python scripts/make_review.py build      fill the sheet with the outputs, write texts.txt (id|text) for the voice
  python scripts/make_review.py check      every clip is there and not silent
  python scripts/make_review.py serve      open the sheet on http://127.0.0.1:8771 (audio files go in <out>/audio/<id>.wav)
  python scripts/make_review.py score CSV  unblind the saved scores and compare systems

Everything is written under $HIC_PRIVATE_DIR/review. The key is in key.json; the page never loads it."""
import csv, functools, hashlib, http.server, json, random, sys

from hic import pack, run_eval, score

OUT = pack.private_dir() / "review"
SYSTEMS = ["FULL", "R128", "Glimmer-v2"]
N = {"en-hac": 34, "hac-en": 26}  # about 40 minutes of listening


def pick():
    """Freeze which sentences are judged and which letter hides which system. Needs no system output, so it can be done before the test is scored."""
    if (OUT / "key.json").exists():
        raise SystemExit("already frozen: " + str(OUT / "key.json"))
    rng = random.Random(41)
    by, key = {}, {}
    for r in run_eval.split_rows("test", 150):  # the first blocks of the test order, which every system has answered
        if 4 <= len(r["en"].split()) <= 12:
            by.setdefault(r["variety"], []).append(r["id"])
    kinds = sorted(by)
    for d, n in N.items():  # each sentence is used in one direction only
        for j in range(n):
            order = SYSTEMS[:]
            rng.shuffle(order)
            q = f"{'a' if d == 'en-hac' else 'b'}{len(key) + 1:02d}"
            key[q] = {"test_id": by[kinds[j % len(kinds)]].pop(0), "dir": d, **{"ABC"[k]: s for k, s in enumerate(order)}}
    (OUT / "audio").mkdir(parents=True, exist_ok=True)
    (OUT / "key.json").write_text(json.dumps(key, indent=1))
    print(len(key), "sentences frozen, key sha256", hashlib.sha256((OUT / "key.json").read_bytes()).hexdigest()[:12])


def build():
    """Put the systems' outputs into the frozen sheet."""
    refs = score.references("test")
    key = json.loads((OUT / "key.json").read_text())
    runs = {(s, d): score.hyps(pack.private_dir() / f"runs/test/{s}.{d}.jsonl") for s in SYSTEMS for d in N}
    items, texts = [], []
    for q, x in key.items():
        i, d = x["test_id"], x["dir"]
        it = {"id": q, "dir": d, "variety": refs[i]["variety"], "options": []}
        if d == "en-hac":
            it["en"] = refs[i]["en"]
        else:
            texts.append((f"{q}-src", refs[i]["hac"]))
            it["audio"] = f"{q}-src"
        for k in "ABC":
            hyp = runs[x[k], d][i]["hyp"]
            if d == "en-hac":
                texts.append((f"{q}-{k}", hyp))
                it["options"].append({"k": k, "audio": f"{q}-{k}"})
            else:
                it["options"].append({"k": k, "text": hyp})
        items.append(it)
    (OUT / "texts.txt").write_text("".join(f"{a}|{b}\n" for a, b in texts), encoding="utf-8")
    page = (pack.ROOT / "scripts/review_page.html").read_text(encoding="utf-8")
    data = json.dumps(items, ensure_ascii=False).replace("<", "\\u003c")
    (OUT / "index.html").write_text(page.replace("/*ITEMS*/[]", data), encoding="utf-8")
    print(len(items), "sentences,", len(texts), "clips needed:", OUT / "texts.txt")


def check():
    """Every clip exists, is a sane length and is not silent."""
    import struct

    import numpy as np

    def read(p):  # the voice writes 32-bit float mono, which the wave module does not open
        b = p.read_bytes()
        assert b[:4] == b"RIFF" and struct.unpack("<HH", b[20:24]) == (3, 1), "not float mono"
        i = b.index(b"data")
        return struct.unpack("<I", b[24:28])[0], np.frombuffer(b[i + 8:], "<f4")

    ids = [x.split("|", 1)[0] for x in open(OUT / "texts.txt", encoding="utf-8")]
    bad = []
    for i in ids:
        try:
            rate, a = read(OUT / f"audio/{i}.wav")
            if not 0.3 < len(a) / rate < 40 or np.abs(a).max() < 0.01:
                bad.append(i)
        except (OSError, ValueError, AssertionError):
            bad.append(i)
    print(len(ids) - len(bad), "of", len(ids), "clips are fine")
    if bad:
        raise SystemExit("missing or broken: " + ", ".join(bad))


def serve(port=8771):
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
    print(f"http://127.0.0.1:{port}")
    http.server.ThreadingHTTPServer(("127.0.0.1", port), h).serve_forever()


def result(path):
    key = json.loads((OUT / "key.json").read_text())
    got = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r["score"] != "":
            k = key[r["id"]]
            got.setdefault(k["dir"], {}).setdefault(r["id"], {})[k[r["option"]]] = int(r["score"])
    rng = random.Random(3)
    out = {}
    for d, q in got.items():
        full = [v for v in q.values() if len(v) == len(SYSTEMS)]
        if not full:
            continue
        o = out[d] = {"sentences": len(full)}
        for s in SYSTEMS:
            x = [v[s] for v in full]
            o[s] = {"mean": round(sum(x) / len(x), 2), "fully_right": sum(v == 4 for v in x), "wrong": sum(v <= 2 for v in x)}
        for s in SYSTEMS[1:]:
            diff = [v["FULL"] - v[s] for v in full]
            b = sorted(sum(rng.choices(diff, k=len(diff))) / len(diff) for _ in range(5000))
            o[f"FULL minus {s}"] = {"mean": round(sum(diff) / len(diff), 2), "ci95": [round(b[125], 2), round(b[4874], 2)]}
    (pack.ROOT / "results/listening.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    {"pick": pick, "build": build, "check": check, "serve": serve}.get(cmd, lambda: result(sys.argv[2]))()
