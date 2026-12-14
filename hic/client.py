"""Savant client: streaming, retries with backoff, usage and cache-hit logging.

Facts this code depends on (docs.subq.ai, checked 2026-12-11):
  * OpenAI-compatible chat completions at https://api.subq.ai/v1
  * `max_tokens` covers reasoning + answer; a capped call can return content=None
  * a stream that ends without a finish_reason has failed
  * prompt caching is automatic; hits show up in usage.prompt_tokens_details.cached_tokens, and `prompt_cache_key`
    steers requests with the same prefix to the same cache
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import random
import sys
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import closed

BASE_URL = os.environ.get("SUBQ_BASE_URL", "https://api.subq.ai/v1")
MODEL = os.environ.get("SUBQ_MODEL", "subq-savant-1.4")
_log_lock = threading.Lock()


def _gate(est_tokens: int):
    """Optional cross-process rate gate used during development. The repo works without it."""
    gate_dir = os.environ.get("HIC_GATE_DIR")
    if not gate_dir:
        return contextlib.nullcontext()
    if gate_dir not in sys.path:
        sys.path.insert(0, gate_dir)
    from savant_gate import gate  # type: ignore

    return gate(est_tokens, project="hawrami")


@dataclass
class Reply:
    text: str
    finish_reason: str | None
    prompt_tokens: int = 0
    cached_tokens: int = 0
    completion_tokens: int = 0
    reasoning_tokens: int = 0
    seconds: float = 0.0
    first_token_s: float | None = None
    attempts: int = 1
    meta: dict = field(default_factory=dict)


class SavantError(RuntimeError):
    pass


def _client(timeout: float):
    from openai import OpenAI

    key = os.environ.get("SUBQ_API_KEY", "").strip()
    if not key:
        raise SavantError("SUBQ_API_KEY is not set (see .env.example)")
    return OpenAI(base_url=BASE_URL, api_key=key, timeout=timeout, max_retries=0)


def _usage(u) -> dict:
    d = u.model_dump() if hasattr(u, "model_dump") else dict(u or {})
    return {
        "prompt_tokens": d.get("prompt_tokens") or 0,
        "cached_tokens": (d.get("prompt_tokens_details") or {}).get("cached_tokens") or 0,
        "completion_tokens": d.get("completion_tokens") or 0,
        "reasoning_tokens": (d.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0,
    }


def complete(
    messages: list[dict],
    *,
    est_tokens: int,
    effort: str = "high",
    max_tokens: int | None = None,
    response_format: dict | None = None,
    retries: int = 6,
    timeout: float = 1800,
    log_path: str | Path | None = None,
    tag: str = "",
) -> Reply:
    """One Savant chat completion. Retries 429/5xx/broken streams with jittered backoff."""
    import openai

    closed.check(messages)  # fails before anything is sent
    client = _client(timeout)
    kw: dict = {"model": MODEL, "messages": messages, "stream": True,
                "stream_options": {"include_usage": True}, "extra_body": {"reasoning_effort": effort}}
    system = messages[0]["content"] if messages[0]["role"] == "system" else ""
    if len(system) > 200_000:  # same corpus, same key: keeps requests with one prefix on the machine that has it cached
        kw["extra_body"]["prompt_cache_key"] = "hic-" + hashlib.sha256(system.encode()).hexdigest()[:24]
    if max_tokens:
        kw["max_tokens"] = max_tokens
    if response_format:
        kw["response_format"] = response_format
    last = None
    for attempt in range(1, retries + 1):
        try:
            with _gate(est_tokens):
                t0 = time.time()
                first, parts, finish, usage = None, [], None, {}
                for ev in client.chat.completions.create(**kw):
                    if getattr(ev, "usage", None):
                        usage = _usage(ev.usage)
                    for ch in ev.choices or []:
                        if ch.delta and ch.delta.content:
                            first = first or time.time() - t0
                            parts.append(ch.delta.content)
                        finish = ch.finish_reason or finish
                if finish is None:
                    raise SavantError("stream ended without finish_reason")
                r = Reply("".join(parts), finish, seconds=round(time.time() - t0, 2),
                          first_token_s=first and round(first, 2), attempts=attempt, **usage)
            if log_path:
                rec = asdict(r)
                rec.pop("text")
                rec.update(tag=tag, effort=effort, at=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
                with _log_lock, open(log_path, "a") as f:
                    f.write(json.dumps(rec) + "\n")
            return r
        except (openai.RateLimitError, openai.InternalServerError, openai.APIConnectionError,
                openai.APITimeoutError, SavantError) as e:
            last = e
            if isinstance(e, SavantError) and "SUBQ_API_KEY" in str(e):
                raise
            wait = min(120, 8 * 2 ** (attempt - 1)) * (0.7 + 0.6 * random.random())
            print(f"[savant] {tag} attempt {attempt}: {type(e).__name__}: {str(e)[:160]}; "
                  f"retry in {wait:.0f}s", file=sys.stderr, flush=True)
            time.sleep(wait)
        except openai.APIStatusError as e:  # other 4xx: do not retry
            raise SavantError(f"{e.status_code}: {str(e)[:400]}") from e
    raise SavantError(f"gave up after {retries} attempts: {last}")
