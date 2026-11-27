"""One switch for every AI step: TOONREEL_MODE=gemini (default, ~₹30/reel) or zero (₹0, everything on your machine).

  step      gemini mode                         zero mode
  story     Gemini (DADI_WRITER_MODEL)          Ollama (OLLAMA_MODEL)
  voice     Gemini TTS                          Piper or Chatterbox (ZERO_TTS)
  listen    Gemini Flash transcribes the line   faster-whisper (skipped if not installed)
  music     Lyria                               synth.py (composed in code)
  QA        Gemini vision                       Ollama vision model (skipped if the model can't see)

`python -m toonreel --zero make ...` sets the mode for one run."""
from __future__ import annotations

import base64
import logging
import os
import subprocess
import threading
import wave
from pathlib import Path

import numpy as np
import requests

from . import gemini

log = logging.getLogger("dadi")
_lock = threading.Lock()
_cache: dict = {}


def zero() -> bool:
    return os.getenv("TOONREEL_MODE", "gemini").strip().lower() == "zero"


def engine() -> str:
    """Names the voice engine, so cached voice takes from different engines never mix."""
    return f"zero-{os.getenv('ZERO_TTS', 'piper')}" if zero() else gemini.TTS_MODEL


save_usage = gemini.save_usage


# ------------------------------------------------------------------ text / JSON
def ask_json(prompt: str, model: str | None = None, temperature: float = 0.4, images: list[bytes] | None = None,
             what: str = "json", expect: str | None = None):
    if not zero():
        return gemini.ask_json(prompt, model=model, temperature=temperature, images=images, what=what, expect=expect)
    host = os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    name = os.getenv("OLLAMA_MODEL", "gemma3:12b")
    msg = {"role": "user", "content": prompt}
    if images:
        msg["images"] = [base64.b64encode(b).decode() for b in images]

    def call():
        try:
            r = requests.post(f"{host}/api/chat", timeout=1800, json={
                "model": name, "messages": [msg], "format": "json", "stream": False,
                "options": {"temperature": temperature, "num_ctx": int(os.getenv("OLLAMA_NUM_CTX", "16384"))}})
        except requests.ConnectionError:
            raise SystemExit(f"Ollama is not running at {host}. Install it from https://ollama.com, then: "
                             f"ollama pull {name}") from None
        if r.status_code == 404:
            raise SystemExit(f"Ollama has no model '{name}'. Run: ollama pull {name}")
        r.raise_for_status()
        return gemini._shape(gemini.parse_json(r.json()["message"]["content"]), expect)
    return gemini._retry(call, tries=4, what=f"ollama-{what}")


# ------------------------------------------------------------------ voice
# The free TTS engines have one voice, so characters get theirs from a pitch shift (duration unchanged).
PITCH = {"mouse": 1.22, "squirrel": 1.2, "sparrow": 1.22, "rabbit": 1.15, "parrot": 1.18, "hen": 1.15, "cat": 1.12,
         "frog": 1.1, "boy": 1.12, "girl": 1.15, "chintu": 1.12, "monkey": 1.08, "fox": 1.04, "crow": 1.06,
         "lion": 0.84, "tiger": 0.86, "elephant": 0.82, "bear": 0.84, "crocodile": 0.86, "wolf": 0.9, "king": 0.92,
         "camel": 0.9, "horse": 0.92, "bull": 0.86, "oldman": 0.94, "sage": 0.92, "soldier": 0.92, "thief": 0.95}


def pitch_filter(who: str) -> str:
    f = PITCH.get(who, 1.0) if zero() else 1.0
    return "" if f == 1.0 else f"aresample=48000,asetrate={int(48000 * f)},aresample=48000,atempo={1 / f:.4f}"


def tts(who: str, voice: str, direction: str, text: str, dest: Path) -> Path:
    """One line -> a mono WAV (any rate; voice.py converts it)."""
    if not zero():
        return gemini.tts(voice, direction, text, dest)
    eng = os.getenv("ZERO_TTS", "piper").lower()
    with _lock:                                    # one model in memory, one line at a time on the CPU
        if eng == "chatterbox":
            return _chatterbox(text, dest)
        return _piper(text, dest)


def _piper(text: str, dest: Path) -> Path:
    try:
        from piper import PiperVoice
        from piper.config import SynthesisConfig
    except ImportError:
        raise SystemExit("Zero mode needs Piper: pip install piper-tts  (see README, 'Zero-cost mode')") from None
    path = Path(os.getenv("PIPER_VOICE", "voices/hi_IN-priyamvada-medium.onnx"))
    if not path.exists():
        raise SystemExit(f"Piper voice not found: {path}. Download it (README, 'Zero-cost mode') or set PIPER_VOICE.")
    if "piper" not in _cache:
        _cache["piper"] = PiperVoice.load(str(path))
    cfg = SynthesisConfig(length_scale=float(os.getenv("PIPER_LENGTH_SCALE", "1.12")))   # a little slower: storytelling
    with wave.open(str(dest), "wb") as w:
        _cache["piper"].synthesize_wav(text, w, syn_config=cfg)
    return dest


def _chatterbox(text: str, dest: Path) -> Path:
    try:
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    except ImportError:
        raise SystemExit("ZERO_TTS=chatterbox needs: pip install chatterbox-tts  (see README)") from None
    if "cb" not in _cache:
        _cache["cb"] = ChatterboxMultilingualTTS.from_pretrained(device=os.getenv("CHATTERBOX_DEVICE", "cpu"))
    m = _cache["cb"]
    ref = os.getenv("CHATTERBOX_VOICE") or None          # a few seconds of a voice you have the right to use
    wav = m.generate(text, language_id=os.getenv("ZERO_LANG", "hi"), audio_prompt_path=ref,
                     exaggeration=0.6, cfg_weight=0.45, temperature=0.75)
    a = np.clip(wav.squeeze().detach().cpu().numpy(), -1, 1)
    with wave.open(str(dest), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(m.sr)
        w.writeframes((a * 32767).astype(np.int16).tobytes())
    return dest


# ------------------------------------------------------------------ listen-back check
def listen(wav: Path) -> str | None:
    """What the line actually says, or None when no checker is available (the take is then accepted unchecked)."""
    if not zero():
        def call():
            r = gemini.client().models.generate_content(model=gemini.LISTEN_MODEL, contents=[
                gemini.types.Part.from_bytes(data=wav.read_bytes(), mime_type="audio/wav"),
                "Transcribe this Hindi speech exactly, in Devanagari. Return only the words."],
                config=gemini.types.GenerateContentConfig(temperature=0))
            return (r.text or "").strip()
        return gemini._retry(call, what="listen")
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    with _lock:
        if "whisper" not in _cache:
            _cache["whisper"] = WhisperModel(os.getenv("WHISPER_MODEL", "small"), device="cpu", compute_type="int8")
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                             capture_output=True, check=True).stdout
        segs, _ = _cache["whisper"].transcribe(np.frombuffer(raw, np.float32), language=os.getenv("ZERO_LANG", "hi"))
        return " ".join(s.text.strip() for s in segs).strip()
