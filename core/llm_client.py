"""
Thin wrapper around Groq's free API so the rest of the app never touches
the SDK directly. Keeps prompts small and never sends the whole repo at once.
"""
import os
import json
import re
import time

_CLIENT = None
_MODEL_NAME = "llama-3.1-8b-instant"  # free on Groq, much higher daily token cap than the 70b model
_MAX_AUTO_WAIT_SECONDS = 20  # only auto-wait-and-retry for short cooldowns; fail fast otherwise


def _get_client():
    global _CLIENT
    if _CLIENT is not None:
        return _CLIENT
    from groq import Groq
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Add it to your .env file or export it "
            "before running the app. Get a free key at https://console.groq.com/keys"
        )
    _CLIENT = Groq(api_key=api_key)
    return _CLIENT


def _seconds_until_retry(error_message: str):
    """
    Groq's 429 body includes a human string like 'Please try again in
    19m40.224s' or 'Please try again in 6.5s'. Parse it so we know whether
    it's worth a short automatic retry.
    """
    match = re.search(r"try again in (?:(\d+)m)?([\d.]+)s", error_message)
    if not match:
        return None
    minutes = float(match.group(1)) if match.group(1) else 0.0
    seconds = float(match.group(2))
    return minutes * 60 + seconds


def call_llm(system_instruction: str, user_prompt: str, expect_json: bool = False, max_output_tokens: int = 2048):
    """
    Single call to the LLM. Keeps the interface narrow so it's easy to
    swap providers (OpenAI/Anthropic/Gemini) later without touching pipeline code.

    On a 429 (rate limit), this will auto-retry once if Groq says the
    cooldown is short (<= _MAX_AUTO_WAIT_SECONDS). If the cooldown is longer
    (e.g. the daily token cap was hit), it raises a clear RuntimeError
    instead of blocking the Streamlit run for minutes.
    """
    from groq import RateLimitError

    client = _get_client()

    def _make_request():
        return client.chat.completions.create(
            model=_MODEL_NAME,
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=max_output_tokens,
            temperature=0.3,
            response_format={"type": "json_object"} if expect_json else None,
        )

    try:
        response = _make_request()
    except RateLimitError as e:
        error_message = str(e)
        wait_seconds = _seconds_until_retry(error_message)

        if wait_seconds is not None and wait_seconds <= _MAX_AUTO_WAIT_SECONDS:
            time.sleep(wait_seconds + 0.5)
            response = _make_request()
        else:
            wait_display = (
                f"~{int(wait_seconds // 60)}m{int(wait_seconds % 60)}s"
                if wait_seconds is not None
                else "a while"
            )
            raise RuntimeError(
                f"Groq's daily/rate limit was hit and the cooldown ({wait_display}) is too long to "
                f"wait automatically. Try again later, or switch _MODEL_NAME in llm_client.py to a "
                f"model with more remaining quota. Original error: {error_message}"
            ) from e

    text = (response.choices[0].message.content or "").strip()

    if expect_json:
        # Strip markdown code fences if the model added them despite instructions
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("```")[1]
            if cleaned.startswith("json"):
                cleaned = cleaned[4:]
        try:
            return json.loads(cleaned.strip())
        except json.JSONDecodeError:
            return {"_raw": text, "_parse_error": True}

    return text