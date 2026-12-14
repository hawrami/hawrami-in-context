"""Run the demo's own pipeline on a few sentences and save the results for the page's "recorded runs" list.

  python scripts/record_demo.py full|rag [...]     appends to app/recorded.json; finished runs are not repeated
  python scripts/record_demo.py sets               adds every whole-corpus question, from the saved evaluation runs (no new calls)"""
import json, sys
from pathlib import Path

from app import server
from hic import setqa

OUT = Path(__file__).resolve().parent.parent / "app/recorded.json"
# the English ones are short everyday sentences written for the demo; the Hawrami one was written by a person (PARME validation row hac-val-00076,
# "I take a deep breath and stand up."). None of them comes from the test set.
ASKS = [("en-hac", "The old woman sold the black goat and bought bread."),
        ("en-hac", "I did not see your brother, but my sister saw him yesterday."),
        ("en-hac", "If it rains tomorrow, we will not go to the orchard."),
        ("hac-en", "هەناسیوی قوڵ ورمژوو و ورزوە.")]

TITLES = {"spell-d": "Jawaru words spelled with a different d in Lhon", "say-jawaru": "Jawaru forms of 'say'", "pronoun-lhon": "Lhon forms of 'he, she, that one'",
          "know-igt": "forms of 'know' in the glossed stories", "rare-d": "exceptions to the spelling rule in note LRN 2",
          "two-genders": "meanings with a masculine and a feminine noun", "but-takht": "Takht sentences that use one of the words for 'but'",
          "not-in-verb-list": "verbs missing from the verb list", "never-in-stories": "verbs that never occur in the stories",
          "stories-king": "stories that mention a king", "stories-money": "stories that mention money", "stories-no-god": "stories that never mention God",
          "alternation": "verb pairs in -yay and -nay"}


def sets(done):
    """All of them, so nobody picks the ones that went well."""
    qs = setqa.questions()
    for mode, cond in (("full", "FULL"), ("rag", "R128F")):
        ctx = setqa.contexts(cond, qs)
        runs = {r["id"]: r for r in map(json.loads, open(setqa.path(cond), encoding="utf-8"))}
        for q in qs:
            r = runs[q["id"]]
            ask = server.Ask(text=q["question"], direction="ask", mode=mode).model_dump()
            server.stats()
            seen = [server.entries()[server.by_id()[e["id"]]] for e in ctx[q["id"]]]  # the copies that carry positions
            done.append(server.resolve_set(r["reply"], seen) | {
                "ask": ask, "prompt_tokens": r["prompt_tokens"], "cached_tokens": r["cached_tokens"], "seconds": r["seconds"],
                "entries_seen": len(seen), "spans": [] if mode == "full" else [[e["_at"], e["_n"]] for e in seen],
                "title": "Question: " + TITLES[q["id"]], "truth": len(q["items"]), "grade": {k: round(v, 3) for k, v in setqa.grade(q, r["items"]).items()},
                "recorded_at": "2026-12-12"})


if __name__ == "__main__":
    server.PUBLIC = True  # this file is published: keep the text of entries we may not republish out of it
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else []
    have = {(r["ask"]["mode"], r["ask"]["text"]) for r in done}
    if "sets" in sys.argv:
        done = [r for r in done if r["ask"]["direction"] != "ask"]
        sets(done)
        OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for mode in [m for m in sys.argv[1:] if m != "sets"]:
        for d, text in ASKS:
            if (mode, text) in have:
                continue
            try:
                done.append(server.answer(server.Ask(text=text, direction=d, mode=mode, effort="low"), note=print))
            except Exception as e:
                print("failed:", mode, text[:40], type(e).__name__, str(e)[:120])
                continue
            OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            print(mode, text[:40], "->", done[-1]["translation"], done[-1]["prompt_tokens"], f"{done[-1]['seconds']}s")
