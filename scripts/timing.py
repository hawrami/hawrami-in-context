"""Request times and cache use behind the numbers in the README. Reads the request log ($HIC_PRIVATE_DIR/usage.jsonl), writes results/timing.json.

Times are per request, without queueing for our own rate limit. A translation request holds five sentences, a question request one question."""
import json
import statistics as st
from collections import defaultdict

from hic import pack

log, by = pack.private_dir() / "usage.jsonl", defaultdict(list)
if not log.exists():
    raise SystemExit("No request log found, results/timing.json was left unchanged.")
for line in log.read_text(encoding="utf-8").splitlines():
    line = line.strip("\0 \n")  # a power cut left a run of null bytes in the log
    if not line:
        continue
    r = json.loads(line)
    split, system = (r.get("tag", "").split("/") + [""])[:2]
    if split in ("test", "listen", "sets"):
        by[f"{split}/{system}"].append(r)


def med(rows):
    return round(st.median(r["seconds"] for r in rows)) if rows else None


out = {}
for k, rows in sorted(by.items()):
    hit = [r for r in rows if r["cached_tokens"] > r["prompt_tokens"] / 2]
    s = [r["seconds"] for r in rows]
    out[k] = {"requests": len(rows), "median_seconds": med(rows), "fastest": round(min(s)), "slowest": round(max(s)),
              "cache_hits": len(hit), "median_seconds_hit": med(hit), "median_seconds_miss": med([r for r in rows if r not in hit]),
              "most_cached": max(([r["cached_tokens"], r["prompt_tokens"]] for r in rows), default=None)}
(pack.ROOT / "results/timing.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
for k, v in out.items():
    print(k, v)
