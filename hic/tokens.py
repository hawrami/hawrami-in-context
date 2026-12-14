"""Token estimates. Savant's tokenizer is not published, so o200k_base counts are scaled by a factor measured
against usage.prompt_tokens (see results/calibration.json)."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

CAL = Path(__file__).resolve().parent.parent / "results/calibration.json"


@lru_cache
def _enc():
    import tiktoken

    return tiktoken.get_encoding("o200k_base")


def raw(s: str) -> int:
    return len(_enc().encode(s, disallowed_special=()))


@lru_cache
def factor() -> float:
    return json.loads(CAL.read_text())["factor"] if CAL.exists() else 1.1


def estimate(s: str) -> int:
    return int(raw(s) * factor())
