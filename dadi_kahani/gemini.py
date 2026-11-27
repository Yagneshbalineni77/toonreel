"""Everything that talks to Gemini: the client, retries, JSON answers, TTS and a token-usage log.
Models are set in .env (see .env.example); the key is GEMINI_API_KEY (or the first of GEMINI_API_KEYS)."""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
import wave
from pathlib import Path

from google import genai
from google.genai import types  # noqa: F401  (re-exported for the other modules)

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    load_dotenv()
except ImportError:
    pass

log = logging.getLogger("dadi")

WRITER_MODEL = os.getenv("DADI_WRITER_MODEL", "gemini-3.1-pro-preview")   # story, ideas, QA
LISTEN_MODEL = os.getenv("DADI_LISTEN_MODEL", "gemini-3.5-flash")         # transcribes every voiced line back
TTS_MODEL = os.getenv("DADI_TTS_MODEL", "gemini-2.5-pro-preview-tts")
TTS_FALLBACK_MODEL = os.getenv("DADI_TTS_FALLBACK_MODEL", "gemini-2.5-flash-preview-tts")
MUSIC_MODEL = os.getenv("DADI_MUSIC_MODEL", "lyria-3-pro-preview")
TTS_RATE = 24000

_client = None
_lock = threading.Lock()
USAGE: dict[str, dict[str, int]] = {}


def _key() -> str:
    k = os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("GEMINI_API_KEYS", "").split(",")[0].strip()
    if not k:
        raise SystemExit("Set GEMINI_API_KEY in .env (free key: https://aistudio.google.com/apikey)")
    return k


def client() -> genai.Client:
    global _client
    with _lock:
        if _client is None:
            _client = genai.Client(api_key=_key())
        return _client


def _record(model: str, resp) -> None:
    u = getattr(resp, "usage_metadata", None)
    if not u:
        return
    with _lock:
        d = USAGE.setdefault(model, {"calls": 0, "in": 0, "out": 0})
        d["calls"] += 1
        d["in"] += u.prompt_token_count or 0
        d["out"] += (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)


def save_usage(dest: Path) -> None:
    old = json.loads(dest.read_text(encoding="utf-8")) if dest.exists() else {}
    for m, d in USAGE.items():
        o = old.setdefault(m, {"calls": 0, "in": 0, "out": 0})
        for k in d:
            o[k] += d[k]
    dest.write_text(json.dumps(old, indent=1), encoding="utf-8")
    USAGE.clear()


NETWORK = ("getaddrinfo", "connection", "timed out", "timeout", "remote end closed", "temporarily unavailable",
           "name resolution", "unreachable", "reset by peer")


def _retry(fn, tries: int = 5, what: str = "gemini"):
    """Quota, 5xx and bad JSON get `tries` attempts; a network outage is waited out for up to ~10 minutes."""
    last, i, net = None, 0, 0
    while True:
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last = exc
            if any(k in str(exc).lower() for k in NETWORK) and net < 12:
                net += 1
                wait = min(60, 5 * 2 ** min(net, 4))
                log.warning("  [%s] network down (%s) — waiting %ds", what, str(exc)[:80], wait)
            else:
                i += 1
                if i >= tries:
                    break
                wait = min(60, 4 * 2 ** (i - 1))
                log.warning("  [%s] attempt %d failed: %s — retry in %ds", what, i, str(exc)[:160], wait)
            time.sleep(wait)
    raise RuntimeError(f"{what} failed after {tries} tries: {last}")


def parse_json(text: str):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", (text or "").strip())
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"[\[{].*[\]}]", t, re.S)
        if not m:
            raise
        return json.loads(m.group(0))


def _shape(out, expect: str | None = None):
    """[{...}] -> {...}; a bare list where {expect: [...]} was asked -> wrapped."""
    if expect:
        if isinstance(out, list):
            out = out[0] if len(out) == 1 and isinstance(out[0], dict) and expect in out[0] else {expect: out}
        if not isinstance(out, dict) or expect not in out:
            raise ValueError(f"answer has no '{expect}'")
        return out
    if isinstance(out, list) and len(out) == 1 and isinstance(out[0], dict):
        out = out[0]
    if not isinstance(out, dict):
        raise ValueError(f"expected a JSON object, got {type(out).__name__}")
    return out


def ask_json(prompt, model: str | None = None, temperature: float = 0.4, images: list[bytes] | None = None,
             max_tokens: int = 60000, what: str = "json", expect: str | None = None):
    """Prompt (+ optional JPEG/PNG images) -> a JSON object."""
    model = model or WRITER_MODEL
    parts = [types.Part(text=prompt)] if isinstance(prompt, str) else list(prompt)
    for img in images or []:
        parts.append(types.Part.from_bytes(data=img, mime_type="image/png" if img[:4] == b"\x89PNG" else "image/jpeg"))

    def call():
        r = client().models.generate_content(
            model=model, contents=types.Content(role="user", parts=parts),
            config=types.GenerateContentConfig(temperature=temperature, max_output_tokens=max_tokens,
                                               response_mime_type="application/json"))
        _record(model, r)
        return _shape(parse_json(r.text or ""), expect)
    return _retry(call, what=what)


def tts(voice: str, delivery: str, text: str, dest: Path) -> Path:
    """One line of speech -> a 24 kHz mono WAV. Primary TTS model, then the fallback."""
    last = None
    for model in dict.fromkeys((TTS_MODEL, TTS_FALLBACK_MODEL)):
        contents = f"Say this {delivery}:\n\n{text}" if "2.5" in model else f"[{delivery}] {text}"
        for _ in range(3):
            try:
                resp = client().models.generate_content(
                    model=model, contents=contents,
                    config=types.GenerateContentConfig(response_modalities=["AUDIO"], speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name=voice)))))
                pcm = next((pt.inline_data.data for c in resp.candidates or [] for pt in (c.content.parts or [])
                            if pt.inline_data and pt.inline_data.data), b"")
                secs = len(pcm) / 2 / TTS_RATE
                if not pcm or secs > 2.0 + len(text.split()) / 1.1:       # empty, or the direction was spoken
                    raise RuntimeError(f"bad TTS ({secs:.1f}s)")
                pcm = pcm + b"\x00\x00" * int(0.18 * TTS_RATE)
                with wave.open(str(dest), "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(TTS_RATE); w.writeframes(pcm)
                return dest
            except Exception as exc:  # noqa: BLE001
                last = exc
    raise RuntimeError(f"TTS failed for {text[:40]!r}: {last}")
