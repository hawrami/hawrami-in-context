"""Secondary test set: everyday sentences whose Hawrami a fluent speaker approved by ear (October 2026 listening round).

Cutoff, fixed before any scoring: meaning 4 of 4, naturalness 3 or 4, no flag, no correction note, and not one of the seven
clips whose rating is disputed. Dropped as well: rows that overlap the corpus, rows with a word from the listener's word list
(corpus/learnings.md, note 15), and one row with a personal name. The Hawrami sides are outputs of an earlier fine-tuned
model, so scores on them favour that model's wording. They compare context conditions with each other, nothing else.

  python scripts/build_listening.py SCORES.csv      writes $HIC_PRIVATE_DIR/listening.jsonl"""
import csv, json, re, sys

from hic import pack
from hic.leak import LeakFilter
from hic.normalize import nfc

DISPUTED = {"051", "058", "064", "074", "077", "081", "094"}
WORD_LIST = re.compile(r"\b(apples?|chickens?|hens?|buy|bought|beautiful|old|must|should|bark\w*|said|says?)\b", re.I)
NAMES = {"004"}

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")))
good = [r for r in rows if r["meaning"] == "4" and r["sounds_natural"] in ("3", "4") and r["flag"] in ("", "0")
        and not r["notes"].strip() and r["id"].split("-")[1] not in DISPUTED]
out = [{"id": r["id"], "en": nfc(r["english_in"]), "hac": nfc(r["hawrami_out"]), "fa": "", "variety": "Lhon", "county": "Biyare",
        "orth": "Hawrami"} for r in good if r["id"].split("-")[1] not in NAMES and not WORD_LIST.search(r["english_in"])]
leak = LeakFilter(out)
hit = {leak.check(e)[0] for e in pack.load() if leak.check(e)}
keep = [r for r in out if r["id"] not in hit]
(pack.private_dir() / "listening.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in keep), encoding="utf-8")
print(f"{len(rows)} rated, {len(good)} clearly good, {len(out)} after the word list and names, {len(keep)} after the overlap check")
