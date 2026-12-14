"""Prompt assembly and output parsing shared by the evaluation and the demo."""
from __future__ import annotations

import json
import re
from pathlib import Path

P = Path(__file__).resolve().parent / "prompts"
NAMES = {"en": "English", "hac": "Hawrami"}


def system(context: str | None) -> str:
    s = (P / "system.txt").read_text(encoding="utf-8").strip()
    if context is None:  # zero-shot: same instructions, minus the claim that material follows
        s = s.replace(" You know it only from the reference material below. Work from that material, not from your "
                      "knowledge of Sorani, Kurmanji or Persian: those", " Those").split("\n\nHow to work")[0]
        s = s.replace("Those languages share", "Sorani, Kurmanji and Persian share")
        return s + " Translate what the sentence says, completely and compactly. Do not add explanations."
    return f"{s}\n\n<corpus>\n{context}\n</corpus>"


def label(r: dict) -> str:
    v = (r.get("variety") or "").replace("Hawraman Takht", "Takht")
    o = {"Hawrami": "H", "Hawrami_var_1": "V1"}.get(r.get("orth") or "", r.get("orth") or "")
    return "/".join(x for x in (v, (r.get("county") or "").replace(" / ", "+"), o) if x)


# Without a corpus the prompt must not point at one: told to use PAR rows it cannot see, the model refuses to answer.
NO_CORPUS = [
    (', "cites": ["<entry id>", ...]', ""), ("Give 1 to 5 cites per sentence. ", ""), (", as in the PAR entries", ""),
    (" Follow the spelling habits of the PAR rows with the same variety and label.", ""),
    ("Build each sentence from wording in the PAR rows that say something similar, and use the glossaries only for what "
     "those rows lack. Then check", "Check"),
    ("For each sentence, first recall PAR rows that contain its words, in any spelling, and how translators rendered them; "
     "they show meanings in use that the glossaries miss. Settle", "For each sentence, settle"),
]


def user(rows: list[dict], direction: str, with_context: bool = True) -> str:
    src, tgt = direction.split("-")
    items = "\n".join(json.dumps({"id": f"s{i + 1}", "label": label(r), "text": r[src]}, ensure_ascii=False)
                      for i, r in enumerate(rows))
    t = (P / "translate.txt").read_text(encoding="utf-8")
    t = t.format(n=len(rows), src=NAMES[src], tgt=NAMES[tgt], items=items,
                 extra=(P / f"extra_{direction}.txt").read_text(encoding="utf-8").strip())
    if not with_context:
        for old, new in NO_CORPUS:
            t = t.replace(old, new)
    return t.strip()


def parse(text: str, n: int) -> dict[int, dict]:
    """JSON lines -> {0-based index: {translation, cites}}. Tolerates fences and a wrapping array."""
    out: dict[int, dict] = {}
    dec = json.JSONDecoder()
    i = 0
    while True:
        i = text.find("{", i)
        if i < 0:
            return out
        try:
            o, i = dec.raw_decode(text, i)
        except json.JSONDecodeError:
            i += 1
            continue
        m = re.fullmatch(r"s?(\d+)", str(o.get("id", ""))) if isinstance(o, dict) else None
        if m and 1 <= int(m[1]) <= n and isinstance(o.get("translation"), str) and o["translation"].strip():
            cites = [str(c).strip("[] ") for c in o.get("cites") or [] if c]
            out[int(m[1]) - 1] = {"translation": " ".join(o["translation"].split()), "cites": cites}
