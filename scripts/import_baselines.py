"""Line up the earlier fine-tuned systems' outputs with this project's test rows.

Rows are matched on the text itself (source and reference), never on position, because the two projects number the
test set differently. Writes $HIC_PRIVATE_DIR/runs/test/<name>.<dir>.jsonl in the same format as our own runs."""
import json, sys
from pathlib import Path

from hic import pack
from hic.normalize import skeleton

OLD = Path(sys.argv[1])  # folder with phase1.jsonl and v2/phase1.jsonl
rows = [json.loads(l) for l in open(pack.ROOT / "corpus/eval/parme_test.jsonl", encoding="utf-8")]
key = {}
for r in rows:
    key.setdefault((r["variety"], skeleton(r["en"]), skeleton(r["hac"])), []).append(r["id"])
amb = sum(len(v) > 1 for v in key.values())
for name, f, model in (("Glimmer-v1", "phase1.jsonl", "ft"), ("Glimmer-base", "phase1.jsonl", "base"), ("Glimmer-v2", "v2/phase1.jsonl", "ft")):
    for d in ("hac-en", "en-hac"):
        out, lost = {}, 0
        for l in open(OLD / f, encoding="utf-8"):
            o = json.loads(l)
            if o["set"] != "test" or o["model"] != model or o["meta"]["direction"] != d:
                continue
            s, t = o["meta"]["source"], o["meta"]["reference"]
            en, hac = (s, t) if d == "en-hac" else (t, s)
            ids = key.get((o["meta"]["variety"], skeleton(en), skeleton(hac)))
            if not ids:
                lost += 1
                continue
            for i in ids:
                out[i] = {"id": i, "hyp": " ".join((o["output"] or "").split()), "cites": []}
        p = pack.private_dir() / "runs/test" / f"{name}.{d}.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out.values()), encoding="utf-8")
        print(name, d, "matched", len(out), "unmatched old rows", lost, "duplicate test keys", amb)
