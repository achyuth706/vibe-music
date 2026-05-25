"""
Thin wrapper around the Cerebras SDK.
All nodes import `chat()` from here — keeps the SDK plumbing in one place.
"""

import os
import re
import time
import random
from dotenv import load_dotenv
from cerebras.cloud.sdk import Cerebras

load_dotenv()

MODEL = "qwen-3-235b-a22b-instruct-2507"

MAX_ATTEMPTS   = 4
# Backoff base delays in seconds for attempts 1, 2, 3 (attempt 0 gets no delay)
_BACKOFF_BASE  = [2.0, 4.0, 8.0]
# Minimum gap between consecutive Cerebras calls to reduce 429s in the first place
_MIN_CALL_GAP  = 1.0

_client: Cerebras | None = None
_last_call_time: float   = 0.0   # module-level timestamp of the last completed call


def _get_client() -> Cerebras:
    global _client
    if _client is None:
        api_key = os.getenv("CEREBRAS_API_KEY", "")
        if not api_key:
            raise ValueError("CEREBRAS_API_KEY is not set in environment")
        _client = Cerebras(api_key=api_key)
    return _client


def _is_retryable(exc: Exception) -> bool:
    """Return True if the error is a transient one worth retrying."""
    msg = str(exc).lower()
    # 429 rate-limit, high-traffic messages, or generic connection failures
    return any(
        token in msg
        for token in ("429", "too_many", "too many", "rate limit", "high traffic",
                      "connection", "timeout", "temporarily")
    )


def _is_fatal(exc: Exception) -> bool:
    """Return True for auth / permission errors that retrying won't fix."""
    msg = str(exc).lower()
    return any(token in msg for token in ("401", "403", "unauthorized", "forbidden", "invalid api key"))


def chat(
    system_prompt: str,
    user_prompt: str,
    json_mode: bool = False,
) -> str:
    """
    Send a two-message conversation to Cerebras and return the text reply.

    Retries up to MAX_ATTEMPTS times on rate-limit / transient errors with
    exponential backoff + jitter.  Fatal auth errors bail out immediately.

    json_mode=True: appends a JSON-only instruction to the system prompt and
    strips any stray markdown fences from the response before returning.

    Always returns a plain string; never raises.
    """
    global _last_call_time

    # Courtesy gap: if the last call finished very recently, wait a moment
    # before firing another one so we don't stack requests at full speed.
    gap = time.time() - _last_call_time
    if gap < _MIN_CALL_GAP:
        time.sleep(_MIN_CALL_GAP - gap)

    sys_prompt = system_prompt
    if json_mode:
        sys_prompt += (
            "\n\nIMPORTANT: Respond with ONLY valid JSON. "
            "No markdown code fences, no backticks, no commentary before or after. "
            "Start your response with { and end it with }."
        )

    messages = [
        {"role": "system", "content": sys_prompt},
        {"role": "user",   "content": user_prompt},
    ]

    last_exc: Exception | None = None

    for attempt in range(MAX_ATTEMPTS):
        try:
            _last_call_time = time.time()
            response = _get_client().chat.completions.create(
                model=MODEL,
                temperature=0.7,
                messages=messages,
            )
            text = response.choices[0].message.content or ""

            if json_mode:
                text = re.sub(r"^```(?:json)?\s*", "", text.strip())
                text = re.sub(r"\s*```$",           "", text.strip())
                text = text.strip()

            return text

        except Exception as exc:
            last_exc = exc

            if _is_fatal(exc):
                # Auth / permission error — retrying won't help
                return f"ERROR: {exc}"

            if attempt < MAX_ATTEMPTS - 1 and _is_retryable(exc):
                delay = _BACKOFF_BASE[attempt] + random.uniform(0, 1)
                print(f"[llm] rate-limited or transient error, retry {attempt + 2}/{MAX_ATTEMPTS} after {delay:.1f}s... ({exc})")
                time.sleep(delay)
            # Non-retryable but also not fatal (unexpected SDK error): fall through
            # to the next attempt anyway, but without sleeping on the last one.

    return f"ERROR: {last_exc}"
