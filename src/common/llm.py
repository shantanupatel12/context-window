"""Model client. Real mode: any OpenAI-compatible API. Offline mode: a rule-based stand-in."""
import os, re, time
from typing import Callable
import httpx
from .config import MAX_CONTEXT, MAX_RETRIES, RESERVE, SUMMARY_CAP, TIMEOUT_S
from .tokens import budget, clip
from .trace import Trace

class BudgetError(Exception): pass
class ContextLengthError(Exception): pass
class TransientError(Exception): pass
class InvalidOutput(Exception): pass

SUMMARY_PROMPT = ("Update the memo using the new conversation lines. Keep every name, number, "
                  "date, preference and decision. Reply with the memo only, under 80 words.")
FACT = re.compile(r"\bmy [\w ]+? is [^.\n]+", re.I)

def is_real() -> bool:
    return bool(os.getenv("LLM_API_KEY"))

def offline(messages: list[dict]) -> str:
    """NOT a language model: it copies 'my X is Y' facts so runs are repeatable."""
    if messages[0]["content"] == SUMMARY_PROMPT:
        facts = FACT.findall(messages[-1]["content"])
        return ". ".join(dict.fromkeys(facts)) or "No key facts yet."
    topic = re.match(r"What is my (.+)\?", messages[-1]["content"])
    if not topic:
        return "Noted."
    for m in messages[:-1]:
        found = re.search(rf"\bmy {re.escape(topic[1])} is ([^.\n]+)", m["content"], re.I)
        if found:
            return found[1]
    return "I don't know."

def http_call(messages: list[dict], max_tokens: int, timeout: float = TIMEOUT_S,
              url: str | None = None) -> str:
    url = url or os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions"
    try:
        r = httpx.post(url, timeout=timeout,
                       headers={"Authorization": f"Bearer {key}"} if (key := os.getenv("LLM_API_KEY")) else {},
                       json={"model": os.getenv("LLM_MODEL"), "messages": messages,
                             "max_tokens": max_tokens})
    except httpx.TimeoutException as e:
        raise TransientError(f"timeout after {timeout}s") from e
    except httpx.TransportError as e:
        raise TransientError(type(e).__name__) from e
    if r.status_code == 429 or r.status_code >= 500:
        raise TransientError(f"HTTP {r.status_code}")
    if r.status_code >= 400:
        raise SystemExit(f"Provider rejected the request (HTTP {r.status_code}). "
                         "Check LLM_API_KEY, LLM_BASE_URL and LLM_MODEL.")
    try:
        return r.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as e:
        raise InvalidOutput("malformed response") from e

def call(messages: list[dict], trace: Trace, kind: str = "chat",
         transport: Callable | None = None, backoff: float = 1.0) -> str:
    max_tokens = SUMMARY_CAP if kind == "summary" else RESERVE
    used = budget(messages)
    if used + max_tokens > MAX_CONTEXT:
        trace.log("budget_rejected", used=used, reserve=max_tokens, limit=MAX_CONTEXT)
        raise ContextLengthError(f"{used}+{max_tokens} > {MAX_CONTEXT}")
    send = transport or (http_call if is_real() else lambda m, _: offline(m))
    for attempt in range(1, MAX_RETRIES + 1):
        start = time.perf_counter()
        try:
            out = send(messages, max_tokens)
        except TransientError as e:
            trace.log("retry", kind=kind, attempt=attempt, error=str(e))
            if attempt == MAX_RETRIES:
                trace.log("retries_exhausted", kind=kind)
                raise
            time.sleep(backoff * 2 ** (attempt - 1))
            continue
        if not isinstance(out, str) or not out.strip():
            trace.log("quarantined", kind=kind, output=repr(out)[:100])
            raise InvalidOutput("empty or non-text model output")
        trace.log("model_call", kind=kind, used=used, free=MAX_CONTEXT - used - max_tokens,
                  latency_ms=round((time.perf_counter() - start) * 1000, 2),
                  mode="real" if is_real() else "offline")
        return clip(out.strip(), max_tokens)
    raise TransientError("unreachable")
