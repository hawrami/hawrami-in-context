"""Review sheet for the new sentences, for someone who speaks Hawrami but does not read the script.

  python scripts/review_sentences.py build     review/new_sentences.csv and review/new_sentences.html
  python scripts/review_sentences.py serve     open the page on http://127.0.0.1:8772 (clips: review/audio/new-N.wav)"""
import csv, functools, http.server, json, re, sys

from hic import pack

OUT = pack.ROOT / "review"
C = {"ب": "b", "پ": "p", "ت": "t", "ج": "j", "چ": "ch", "ح": "h", "خ": "kh", "د": "d", "ڎ": "d", "ر": "r", "ڕ": "rr", "ز": "z", "ژ": "zh",
     "س": "s", "ش": "sh", "ع": "'", "غ": "gh", "ف": "f", "ڤ": "v", "ق": "q", "ک": "k", "گ": "g", "ل": "l", "ڵ": "ll", "م": "m", "ن": "n", "ه": "h"}
V = {"ا": "aa", "ە": "a", "ێ": "e", "ۆ": "o"}


def latin(word: str) -> str:
    """A rough reading aid: aa long a, a short, e as in bed, o, oo, u, i. The short i that the script leaves out is added by rule."""
    w = word.replace("ئ", "").replace("وو", "W")
    seq = []
    for i, c in enumerate(w):
        prev_v = bool(seq) and seq[-1][1] == "v"
        next_v = i + 1 < len(w) and (w[i + 1] in V or w[i + 1] == "W")
        if c == "W":
            seq.append(("woo" if prev_v or not seq else "oo", "v"))
        elif c in V:
            seq.append((V[c], "v"))
        elif c == "و":
            cons = not seq or prev_v or next_v
            seq.append(("w", "c") if cons else ("u", "v"))
        elif c == "ی":
            glide = (not seq and next_v) or (prev_v and (next_v or i + 1 < len(w))) or (next_v and bool(seq))
            seq.append(("y", "c") if glide else ("i", "v"))
        elif c in C:
            seq.append((C[c], "c"))
    out, run = [], 0  # run: consonants since the last vowel, written or added
    for i, (s, k) in enumerate(seq):
        if k == "v":
            run = 0
        else:
            prev, last = seq[i - 1][0] if run else "", i == len(seq) - 1
            if run and (len(out) == 1 or run == 2 or s == prev or (last and s in ("m", "sh", "n"))
                        or (last and s == "t" and prev not in ("r", "s"))):
                out.append("i")
                run = 0
            run += 1
        out.append(s)
    return "".join(out)


def reading(s: str) -> str:
    return re.sub(r"[ؠ-ۿ]+", lambda m: "u" if m[0] == "و" else latin(m[0]), s.replace("،", ",").replace("؟", "?"))


def build():
    rows = [json.loads(x) for x in open(pack.ROOT / "corpus/open/NEW.jsonl", encoding="utf-8")]
    OUT.mkdir(exist_ok=True)
    with open(OUT / "new_sentences.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "english", "hawrami", "pronunciation", "grammar_point", "audio", "verdict", "correction"])
        for r in rows:
            w.writerow([r["id"], r["en"], r["hac"], reading(r["hac"]), r["point"], f"audio/{r['id'].lower().replace(' ', '-')}.wav", "", ""])
    items = [{"id": r["id"], "en": r["en"], "hac": r["hac"], "lat": reading(r["hac"]), "point": r["point"],
              "audio": f"audio/{r['id'].lower().replace(' ', '-')}.wav"} for r in rows]
    page = (pack.ROOT / "scripts/review_sentences.html").read_text(encoding="utf-8")
    (OUT / "new_sentences.html").write_text(page.replace("/*ITEMS*/[]", json.dumps(items, ensure_ascii=False)), encoding="utf-8")
    missing = [i["id"] for i in items if not (OUT / i["audio"]).exists()]
    print(len(items), "sentences;", len(missing), "clips missing")


def serve(port=8772):
    print(f"http://127.0.0.1:{port}/new_sentences.html")
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
    http.server.ThreadingHTTPServer(("127.0.0.1", port), h).serve_forever()


if __name__ == "__main__":
    {"build": build, "serve": serve}[sys.argv[1]]()
