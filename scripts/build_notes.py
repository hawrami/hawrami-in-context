"""Build the LRN block (from corpus/learnings.md) and the LHN block (corpus/luhon.md with PARME examples)
and the NEW block (corpus/new_sentences.txt)."""
import json, re
from pathlib import Path

from hic import pack

ROOT = Path(__file__).resolve().parent.parent


def write(name, rows):
    p = pack.ROOT / "corpus/open" / f"{name}.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(name, len(rows), sum(len(r["text"]) for r in rows), "chars")


def learnings():
    t = (ROOT / "corpus/learnings.md").read_text(encoding="utf-8")
    for m in re.finditer(r"(?ms)^## (\d+) (.+?)\n(.*?)(?=^## |\Z)", t):
        yield {"id": f"LRN {m[1]}", "src": "learnings", "text": f"{m[2]}\n{m[3].strip()}"}


def luhon():
    """Sections of corpus/luhon.md; {{PAR n}} becomes that row, word for word."""
    par = {}
    for line in open(pack.ROOT / "corpus/open/PAR.jsonl", encoding="utf-8"):
        r = json.loads(line)
        par[r["id"]] = r

    def quote(m):
        r = par[m[1]]
        assert r["variety"] == "Lhon", m[1]
        return f"\n- {r['hac']} = {r['en']} ({r['id']})"

    t = (ROOT / "corpus/luhon.md").read_text(encoding="utf-8")
    for m in re.finditer(r"(?ms)^## (\d+) (.+?)\n(.*?)(?=^## |\Z)", t):
        body = re.sub(r" ?\{\{(PAR \d+)\}\}", quote, m[3].strip())
        yield {"id": f"LHN {m[1]}", "src": "luhon", "text": f"{m[2]}\n{body}"}


def new_sentences():
    rows = [x for x in open(ROOT / "corpus/new_sentences.txt", encoding="utf-8") if x.strip() and not x.startswith("#")]
    for i, x in enumerate(rows, 1):
        point, en, hac = (y.strip() for y in x.split(" | "))
        yield {"id": f"NEW {i}", "src": "new-sentences", "point": point, "en": en, "hac": hac, "variety": "Lhon", "orth": "Hawrami",
               "text": f"({point}) HAC: {hac} | EN: {en}"}


if __name__ == "__main__":
    write("LRN", list(learnings()))
    write("LHN", list(luhon()))
    write("NEW", list(new_sentences()))
