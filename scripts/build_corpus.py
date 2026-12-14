#!/usr/bin/env python3
"""Turn the raw sources into uniform JSONL blocks: open ones in corpus/open, the rest in $HIC_PRIVATE_DIR/blocks (never published).

Every record: {id, block, src, text, [en, hac, fa]}. `text` is what the model sees after the "[ID] ".
Run:  uv run python scripts/build_corpus.py
"""
import collections
import csv
import glob
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hic import latex, pack  # noqa: E402
from hic.leak import LeakFilter  # noqa: E402
from hic.normalize import nfc, skeleton, words  # noqa: E402

PRIV = Path(os.environ.get("HIC_PRIVATE_DIR", "private"))
RAW = PRIV / "raw"
OLD = Path(os.environ.get("HIC_OLD_RUN", Path.home() / "hawrami-run"))
PARME = next(OLD.glob("src/*/hawrami-fireworks-sft/sources/parme/datasets"))
DEST = {b["key"]: pack.path(b) for b in pack.manifest()}
drops: list[dict] = []


def tsv(p, enc="utf-8-sig"):
    with open(p, encoding=enc, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


VAR = "variety (Hawraman Takht|Lhon|Jawaru)"
LAB = {"Hawrami": "H", "Hawrami_var_1": "V1"}


def parme(split):
    out = []
    for i, r in enumerate(tsv(PARME / f"HAC-{split}.tsv"), 2):
        out.append({"id": f"hac-{split}-{i:05d}", "en": nfc(r["en_sentence"]), "fa": nfc(r["fa_sentence"]),
                    "hac": nfc(r["translation"]), "variety": r[VAR], "county": (r["county"] or "").strip(),
                    "orth": r["orthography"]})
    return out


HELD = {s: parme(s) for s in ("val", "test")}
LEAK = LeakFilter(HELD["val"] + HELD["test"])


def write(name, rows, leak=True):
    keep = []
    for r in rows:
        hit = LEAK.check(r) if leak else None
        if hit:
            drops.append({"block": name, "id": r["id"], "held_out": hit[0], "reason": hit[1]})
        else:
            keep.append(r)
    DEST[name].parent.mkdir(parents=True, exist_ok=True)
    with open(DEST[name], "w", encoding="utf-8") as f:
        for r in keep:
            f.write(json.dumps({k: v for k, v in r.items() if v not in ("", None)}, ensure_ascii=False) + "\n")
    print(f"{name:10} {len(keep):6} kept {len(rows) - len(keep):5} dropped  {sum(len(r['text']) for r in keep):9} chars")
    return keep


def loc(v, c, o):
    return "/".join(x for x in (v.replace("Hawraman Takht", "Takht"), c.replace(" / ", "+"), LAB.get(o, o)) if x)


# ---------------------------------------------------------------- parallel text
def build_par():
    seen, rows = set(), []
    for r in parme("train"):
        k = (skeleton(r["en"]), skeleton(r["hac"]))
        if k in seen or not r["hac"] or not r["en"]:
            continue
        seen.add(k)
        fa = f" | FA: {r['fa']}" if r["fa"] else ""
        rows.append({**r, "id": f"PAR {len(rows) + 1}", "src": "parme-train",
                     "text": f"({loc(r['variety'], r['county'], r['orth'])}) HAC: {r['hac']} | EN: {r['en']}{fa}"})
    return rows


BOOKS = dict(zip("mat mrk luk jhn act rom 1co 2co gal eph php col 1th 2th 1ti 2ti tit phm heb jas 1pe 2pe 1jn 2jn 3jn "
                 "jud rev".split(),
                 ["Matthew", "Mark", "Luke", "John", "Acts", "Romans", "1 Corinthians", "2 Corinthians", "Galatians",
                  "Ephesians", "Philippians", "Colossians", "1 Thessalonians", "2 Thessalonians", "1 Timothy",
                  "2 Timothy", "Titus", "Philemon", "Hebrews", "James", "1 Peter", "2 Peter", "1 John", "2 John",
                  "3 John", "Jude", "Revelation"]))


def build_nt():
    """Pair whole translation chunks (2-5 verses) so an off-by-one verse number inside a chunk does no harm."""
    bsb = {}
    for line in open(OLD / "data/nt/raw/en/bsb.txt", encoding="utf-8-sig"):
        ref, _, txt = line.rstrip("\n").partition("\t")
        bsb[ref] = nfc(txt)
    rows, ratios = [], []
    for slug, name in BOOKS.items():
        base = RAW / "nt" / slug
        for ch in sorted((p for p in base.iterdir() if p.name.isdigit()), key=lambda p: int(p.name)):
            files = sorted((f for f in ch.glob("*.txt") if f.stem.isdigit()), key=lambda f: int(f.stem))
            for k, f in enumerate(files):
                raw = f.read_text(encoding="utf-8", errors="replace")
                raw = re.sub(r"\\(s\d?|ms\d?|mr|r|d|h|toc\d|mt\d?|id|rem)\b[^\\\n]*", " ", raw)
                nums = [int(x) for x in re.findall(r"\\v\s+(\d+)", raw)]
                start = int(f.stem)
                nxt = int(files[k + 1].stem) if k + 1 < len(files) else None
                hac = re.sub(r"\\v\s+\d+(?:[-–]\d+)?|\\c\s+\d+", " ", raw)
                hac = nfc(re.sub(r"\\\+?[a-z]+\d*\*?", " ", hac))
                end = nxt - 1 if nxt else max(v for v in range(start, 200) if bsb.get(f"{name} {int(ch.name)}:{v}")) \
                    if bsb.get(f"{name} {int(ch.name)}:{start}") else start
                en = " ".join(filter(None, (bsb.get(f"{name} {int(ch.name)}:{v}", "") for v in range(start, end + 1))))
                if not hac or not en:
                    continue
                expected = list(range(start, end + 1))
                flag = "" if nums == expected else "verse numbers irregular; "
                rows.append({"src": "nt", "en": en, "hac": hac, "ref": f"{name} {int(ch.name)}:{start}-{end}",
                             "_r": len(hac) / len(en), "_flag": flag})
                ratios.append(len(hac) / len(en))
    ratios.sort()
    med = ratios[len(ratios) // 2]
    out = []
    for r in rows:
        rr, fl = r.pop("_r"), r.pop("_flag")
        if not 0.55 * med <= rr <= 1.8 * med:
            drops.append({"block": "NT", "id": r["ref"], "reason": f"length ratio {rr:.2f} vs median {med:.2f}"})
            continue
        r["id"] = f"NT {len(out) + 1}"
        r["text"] = f"{r['ref']} ({fl}HAC made from Persian, EN is the BSB) HAC: {r['hac']} | EN: {r['en']}" if fl \
            else f"{r['ref']} HAC: {r['hac']} | EN: {r['en']}"
        out.append(r)
    return out


def build_nar():
    rows, seen = [], set()
    with open(RAW / "obj.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            t = nfc(unmoji(latex.inline(r["Text"])))
            e = re.sub(r"\\footnote\{.*", "", r["Translation"]) if r["Translation"].count("{") > r["Translation"].count("}") \
                else r["Translation"]
            e = nfc(unmoji(latex.inline(e)))
            if not t or not e or (t, e) in seen:
                continue
            seen.add((t, e))
            rows.append({"id": f"NAR {len(rows) + 1}", "src": "mohammadirad-narratives", "en": e, "lat": t,
                         "text": f"{nfc(r['Text ID']).replace(' ', '')} HAC-LATIN: {t} | EN: {e}"})
    return rows


def build_igt():
    rows = []
    with open(RAW / "OpenTextCollections_hawr1243a/sentences.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            w, g = r["Analyzed_Word"].split("\t"), r["Gloss"].split("\t")
            if len(w) != len(g) or not r["Translated_Text"]:
                continue
            body = " ".join(f"{a}<{b}>" for a, b in zip(w, g))
            rows.append({"id": f"IGT {len(rows) + 1}", "src": "opentext-hawr1243a", "en": nfc(r["Translated_Text"]),
                         "lat": nfc(r["Primary_Text"]), "text": f"{nfc(body)} | EN: {nfc(r['Translated_Text'])}"})
    return rows


# ---------------------------------------------------------------- lexicons
def vocab(par):
    v = {"h": collections.Counter(), "v": collections.Counter()}
    for r in par:
        v["v" if r["orth"] == "Hawrami_var_1" else "h"].update(re.findall(r"[\w\u200c]+", r["hac"]))
    for line in open(OLD / "tts/data/metadata_var1.csv", encoding="utf-8"):
        v["v"].update(re.findall(r"[\w\u200c]+", nfc(line.split("|", 1)[1])))
    for line in open(OLD / "tts/data/metadata_var2.csv", encoding="utf-8"):
        v["h"].update(re.findall(r"[\w\u200c]+", nfc(line.split("|", 1)[1]).replace("ۋ", "و").replace("ۉ", "ۆ")))
    return v


def jl(p):
    return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]


def entries(tex, name, n):
    i, out = 0, []
    while True:
        i = tex.find("\\" + name + "{", i)
        if i < 0:
            return out
        a, i = latex.args_of(tex, i + len(name) + 1, n)
        out.append(a)


def build_hlx():
    ch = RAW / "langsci_517/chapters"
    rows = []
    strip = lambda t: re.sub(r"(?<!\\)%.*", "", t)  # noqa: E731
    for a in entries(strip((ch / "AppA_Hewrami-English_Glossary.tex").read_text()), "entry", 5):
        head, ipa, en, pos, forms = [nfc(latex.inline(x)) for x in a + [""] * (5 - len(a))]
        forms = re.sub(r"\s*\([^()]{1,6}\.\d+(?:[;,] ?[^()]{1,6}\.\d+)*\)", "", forms)
        fs = list(dict.fromkeys(x.strip(" ;,:") for x in re.split(r";", forms) if x.strip(" ;,:")))[:14]
        rows.append({"id": f"HLX {len(rows) + 1}", "src": "langsci517", "en": en, "lat": head,
                     "text": f"{head} {ipa} {pos}: {en}" + (f" ;; {'; '.join(fs)}" if fs else "")})
    for a in entries(strip((ch / "AppB_English_Hewrami_glossary.tex").read_text()), "engentry", 3):
        en, hw, pos = [nfc(latex.inline(x)) for x in a + [""] * (3 - len(a))]
        rows.append({"id": f"HLX {len(rows) + 1}", "src": "langsci517", "en": en, "lat": hw, "text": f"{en} = {hw} ({pos})"})
    return rows


def build_vrb():
    t = latex.to_text((RAW / "langsci_517/chapters/AppC_VerbList.tex").read_text())
    rows = []
    for line in t.split("\n"):
        c = [x.strip() for x in line.split("|")]
        if len(c) >= 4 and c[0] and re.search(r"[‘'`]", c[1] if len(c) > 1 else ""):
            rows.append({"id": f"VRB {len(rows) + 1}", "src": "langsci517", "lat": c[0],
                         "en": c[1].strip("‘’'` "), "text": " | ".join(x for x in c if x)})
    return rows


def build_hew():
    secs, where = [], {}
    for i in range(1, 15):
        f = glob.glob(str(RAW / f"langsci_517/chapters/{i}_*.tex"))[0]
        for s in latex.sections(open(f, encoding="utf-8").read(), i):
            secs.append(s)
            for lab in s["labels"]:
                where[nfc(latex.inline(lab)).replace(" ", "")] = s["num"]
    rows = []
    for s in secs:
        t = re.sub(r"§?<([^<>\n]{1,60})>", lambda m: f"§{where[m[1].replace(' ', '')]}" if m[1].replace(" ", "") in where
                   else "", s["text"])
        own = re.escape(f"§{s['num']}")  # references to examples inside the same section carry no information
        t = re.sub(rf"\({own}\)(?:–\({own}\))?", "(below)", t)
        lines, buf = [], None
        for ln in t.split("\n"):  # one example = one line
            if ln.startswith("(ex)"):
                if buf:
                    lines.append(buf)
                buf = ln
            elif buf is not None and len(ln) < 160 and not ln.startswith(("|", "TABLE")) and buf.count(" / ") < 3 \
                    and not re.search(r"[‘'’\"]\.?( \[.*)?$", buf):
                buf += (" " if buf == "(ex)" else " / ") + ln
            else:
                if buf:
                    lines.append(buf)
                    buf = None
                lines.append(ln)
        if buf:
            lines.append(buf)
        body = "\n".join(x for x in lines if x.strip() != "(ex)")
        rows.append({"id": f"HEW §{s['num']}", "src": "langsci517", "text": nfc_lines(f"{s['title']}\n{body}")})
    return rows


MOJI = {"â€™": "’", "â€˜": "‘", "â€œ": "“", "â€\x9d": "”", "â€": "”", "â€“": "–", "â€¦": "…"}


def unmoji(t):
    for a, b in MOJI.items():
        t = t.replace(a, b)
    return t


def nfc_lines(t):
    return "\n".join(nfc(x) for x in t.split("\n") if x.strip())


# ---------------------------------------------------------------- monolingual
def build_mono():
    rows = []
    for line in open(OLD / "tts/data/metadata_var1.csv", encoding="utf-8"):
        f, t = line.rstrip("\n").split("|", 1)
        t = nfc(t)
        if t and not (rows and rows[-1]["hac"] == t):
            rows.append({"id": f"MONO {len(rows) + 1}", "src": "hawrami-tts-transcripts", "hac": t, "text": t, "clip": f})
    return rows


def build_news():
    rows = []
    for f in sorted(glob.glob(str(RAW / "zg/*.txt"))):
        for p in open(f, encoding="utf-8", errors="replace").read().split("\n"):
            p = nfc(p)
            if len(p.split()) >= 5:
                rows.append({"id": f"NEWS {len(rows) + 1}", "src": "zaza-gorani-corpus", "hac": p, "text": p})
    return rows


def main():
    write("PAR", build_par())
    write("NT", build_nt())
    write("NAR", build_nar())
    write("IGT", build_igt())
    # dictionaries and grammars hold words and constructed examples; only the 6-gram test is meaningful for them
    write("HLX", build_hlx(), leak=False)
    write("VRB", build_vrb(), leak=False)
    write("HEW", build_hew(), leak=False)
    write("MONO", build_mono())
    write("NEWS", build_news())
    (PRIV / "drops.jsonl").write_text("\n".join(json.dumps(d, ensure_ascii=False) for d in drops))
    print(collections.Counter((d["block"], d["reason"].split(" ")[0]) for d in drops))
    for s in ("val", "test"):
        with open(pack.ROOT / f"corpus/eval/parme_{s}.jsonl", "w", encoding="utf-8") as f:
            for r in HELD[s]:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
