"""Ground truth for the whole-corpus questions (docs/set_questions.md): computed from corpus/open, with hand-reviewed borderline items.

    uv run python scripts/build_set_questions.py          # writes corpus/eval/set_questions.jsonl and prints its hash

An item is {"key", "ev"}: `ev` lists groups of entry IDs; the item is evidenced if every group has at least one entry in view.
`accept` holds borderline items that count neither for nor against an answer."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from hic.setqa import norm  # noqa: E402

B = {b: [json.loads(x) for x in open(ROOT / f"corpus/open/{b}.jsonl", encoding="utf-8")]
     for b in ("PAR", "IGT", "NAR", "VRB", "HLX")}
H = [r for r in B["PAR"] if r["orth"] == "Hawrami"]
JAW, LHO, TAK = ([r for r in H if r["variety"] == v] for v in ("Jawaru", "Lhon", "Hawraman Takht"))
V1 = [r for r in B["PAR"] if r["orth"] == "Hawrami_var_1"]


def words(s: str) -> list[str]:
    return [w for x in re.findall(r"[؀-ۿ‌]+", s) if (w := x.strip("،؟؛.ـ‌"))]


def forms(rows: list[dict], test) -> dict[str, list[str]]:
    out = defaultdict(list)
    for r in rows:
        for w in dict.fromkeys(words(r["hac"])):
            if test(w):
                out[w].append(r["id"])
    return dict(out)


def glossed(r: dict) -> list[tuple[str, str]]:
    return re.findall(r"(\S+?)<([^<>]*)>", r["text"].split(" | EN:")[0])


def igt_forms(verb: str) -> dict[str, list[str]]:
    out = defaultdict(list)
    for r in B["IGT"]:
        for f, g in glossed(r):
            if re.search(rf"(^|[-=]){verb}\.(PRS|PST|INF)", g):
                out[norm("form", f)].append(r["id"])
    return dict(out)


def verbs() -> list[tuple[str, str, str]]:
    return [(r["id"], *[x.strip() for x in r["text"].split("|")][:2]) for r in B["VRB"]]


def fold(s: str) -> str:
    return re.sub(r"[^\w]", "", norm("form", s))


def narr_tokens() -> set[str]:
    t = {fold(w) for r in B["NAR"] for w in r["lat"].split()}
    return t | {fold(f) for r in B["IGT"] for f, _ in glossed(r)}


def stories(pat: str) -> dict[str, list[str]]:
    out = defaultdict(list)
    for r in B["NAR"]:
        hit = re.search(pat, r["en"], re.I)
        out[r["text"].split(".")[0]] += [r["id"]] if hit else []
    return dict(out)


Q: list[dict] = []


def add(qid: str, typ: int, kind: str, ask: str, items: dict, accept=(), drop=()):
    """items: key -> list of entry IDs (one group) or list of groups."""
    drop, accept = {norm(kind, d) for d in drop}, {norm(kind, a) for a in accept}
    rows = [{"key": k, "ev": v if v and isinstance(v[0], list) else [v]} for k, v in items.items()
            if norm(kind, k) not in drop | accept]
    assert len({norm(kind, r["key"]) for r in rows}) == len(rows), qid
    assert 5 <= len(rows) <= 25, (qid, len(rows))
    Q.append({"id": qid, "type": typ, "kind": kind, "question": ask, "items": rows, "accept": sorted(accept)})


# 1 spelling across conventions
v1, jaw = forms(V1 + LHO, lambda w: "ڎ" in w), forms(JAW, lambda w: "ڐ" in w)
add("spell-d", 1, "ar",
    "Jawaru writers spell soft d as ڐ where Lhon writers use ڎ. List every word form that occurs with ڐ in a Jawaru PAR row and also occurs, "
    "letter for letter the same except for ڎ in place of ڐ, as a whole word in some Lhon PAR row (either spelling label). Give the Jawaru form.",
    {w: [ids, v1[w.replace("ڐ", "ڎ")]] for w, ids in jaw.items() if w.replace("ڐ", "ڎ") in v1})

# 2 attested forms
add("say-jawaru", 2, "ar",
    "List every distinct word form of the verb 'say' (stems وات, واچ, ماچ, with any prefixes, endings and clitics) that occurs in the Jawaru "
    "PAR rows. Leave out words that only look alike but mean something else.",
    forms(JAW, lambda w: re.search("وات|واچ|ماچ", w)), accept=["واتا"], drop=["ماچ"])
add("pronoun-lhon", 2, "ar",
    "In the PAR rows with variety Lhon and label H, list every distinct word form of the third-person pronoun (he, she, they, that one) that "
    "begins with ئاد or ئاڎ, including forms with clitics attached.",
    forms(LHO, lambda w: re.match("ئا[دڎ]", w)), accept=["ئاڵڎی"])
add("know-igt", 2, "form",
    "List every distinct word form in the IGT entries that is glossed as the verb 'know'. Write each form without hyphens or equals signs; forms "
    "that differ only in an accent mark count once.", igt_forms("know"))

# 3 rule against usage
add("rare-d", 3, "ar",
    "Note LRN 2 says that ڎ is rare in text with label H and is almost confined to the pronoun ئاڎ / ئاڎی / ئاڎە. List the exceptions: every "
    "distinct word form in PAR rows with label H that contains ڎ and is not a form of that pronoun.",
    forms(H, lambda w: "ڎ" in w and not w.startswith("ئاڎ")), accept=["ئاڵڎی"])
g = defaultdict(lambda: {"M": [], "F": []})
for r in B["IGT"]:
    for _, gl in glossed(r):
        if m := re.match(r"([a-z_]+)\.(M|F)(?=$|[-=.])", gl):
            g[m[1]][m[2]].append(r["id"])
add("two-genders", 3, "gloss",
    "In the IGT entries a noun's gloss shows its gender, as in day.M or night.F. Which English noun glosses are marked .M in at least one "
    "entry and .F in at least one other, because two Hawrami nouns share the meaning or because the gender varies? Give the English gloss.",
    {k: [v["M"], v["F"]] for k, v in g.items() if v["M"] and v["F"]}, accept=["one"])
add("but-takht", 3, "id",
    "Note LRN 14 says that Hawrami has two words for 'but'. Which PAR rows of the Hawraman Takht variety use بەڵام (not وەلێ)? Give the row IDs.",
    {r["id"]: [r["id"]] for r in TAK if "بەڵام" in words(r["hac"])})

# 4 missing from a list, or never used
listed = {fold(re.sub(r"=\w+|-\(re\)| wene", "", v)) for _, v, _ in verbs()}
stem_of = {}
for r in B["HLX"]:
    if m := re.match(r"([^/]*?) /.*?/ v\.(tr|intr):", r["text"]):
        stem_of[m[1]] = (r["id"], [fold(x) for x in m[1].split(", ")])
missing = {h.split(",")[0]: [i] for h, (i, st) in stem_of.items()
           if not any(s + e in listed or fold("hur") + s + e in listed for s in st for e in ("y", "ey", "tey", "yey", "ay"))}
add("not-in-verb-list", 4, "stem",
    "Which verbs in the Hewrami-English glossary (HLX entries with part of speech v.tr or v.intr) have no entry in the verb list (VRB), not "
    "even under a slightly different spelling? Give the first headword form of each glossary entry.",
    missing,
    # the same verb under another spelling or only as part of another verb
    accept=["fotya", "pêkya", "şêwya", "tekna", "ûsna", "jîwya", "niwîs(t)", "nîya", "wişkina", "zina-re", "ard", "berd"])
toks = narr_tokens()
gone = {}
for i, v, mean in verbs():
    if v.endswith("yay") and "INTR" in mean and not v.startswith("hur"):
        s = fold(v[:-3])
        if not any(re.match(rf"(m|b|bi|mi|ne|me|nim|n|neme)?{s}[iî]?y", t) for t in toks):
            gone[v] = [i]
add("never-in-stories", 4, "form",
    "The verb list (VRB) has many intransitive verbs whose infinitive ends in -yay. Consider those without a preverb and without a particle "
    "after = (so çemyay counts, hur-şêwyay and çikyay=re do not). Which of them never occur, in any form, in the narratives (NAR and IGT entries)? "
    "Give the infinitives.",
    gone, accept=["fewtyay", "dîyay", "ceřyay", "çekyay", "şinyay", "micyay", "xêzyay", "bijyay"])

# 5 which texts mention something
add("stories-king", 5, "code",
    "Every NAR entry starts with the code of its narrative, such as ZB in ZB.04. In which narratives does the English translation contain the word "
    "king, kings or Shah? Give the narrative codes.", {k: v for k, v in stories(r"\b(kings?|shahs?)\b").items() if v})
add("stories-money", 5, "code",
    "Every NAR entry starts with the code of its narrative, such as ZB in ZB.04. In which narratives does the English translation contain the word "
    "money? Give the narrative codes.", {k: v for k, v in stories(r"\bmoney\b").items() if v})
every = defaultdict(list)
for r in B["NAR"]:
    every[r["text"].split(".")[0]].append([r["id"]])
add("stories-no-god", 5, "code",
    "Every NAR entry starts with the code of its narrative, such as ZB in ZB.04. Which narratives never contain the word God anywhere in their "
    "English translation? Give the narrative codes.", {k: every[k] for k, v in stories(r"god").items() if not v})

# 6 patterns across a list
roots = defaultdict(dict)
for i, v, _ in verbs():
    if m := re.match(r"(.+?)(yay|nay)(=\w+)?$", v):
        roots[m[1]].setdefault(m[2], []).append(i)
add("alternation", 6, "form",
    "In the verb list (VRB) some roots form a pair: one infinitive in -yay and one in -nay built on exactly the same root, such as a verb meaning "
    "'X by itself' beside 'make X'. List all such pairs, ignoring any particle after =. For each pair give the infinitive in -yay.",
    {r + "yay": [x["yay"], x["nay"]] for r, x in roots.items() if len(x) == 2})

out = ROOT / "corpus/eval/set_questions.jsonl"
out.write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in Q), encoding="utf-8")
for q in Q:
    print(q["id"], len(q["items"]), [x["key"] for x in q["items"]], "either way:", q["accept"])
print(len(Q), "questions, sha256", hashlib.sha256(out.read_bytes()).hexdigest()[:12])
