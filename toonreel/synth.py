"""Zero-cost score, composed in code (no music model): a soft string pad and a plucked santoor-like lullaby in a
pentatonic scale, following the reel's own scene timings. Calm in the storyteller's courtyard, livelier in the
story scenes, slowing to a final chord. Seeded by the title, so a reel always gets the same tune."""
from __future__ import annotations

import hashlib
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000
ROOT = 146.83                                     # D3
SCALE = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21]       # major pentatonic, two octaves
CHORDS = [[0, 4, 7], [-3, 0, 4], [-7, -3, 0], [-5, -1, 2]]   # I – vi – IV – V


def _hz(semi: float) -> float:
    return ROOT * 2 ** (semi / 12)


def _pluck(f: float, dur: float) -> np.ndarray:
    t = np.arange(int(dur * SR)) / SR
    tone = sum(a * np.sin(2 * np.pi * f * k * t) for k, a in ((1, 1), (2, .45), (3, .22), (4, .1)))
    return tone * np.exp(-t * 3.2) * np.minimum(1, t * 200)


def _pad(semis: list[int], dur: float) -> np.ndarray:
    t = np.arange(int(dur * SR)) / SR
    x = sum(np.sin(2 * np.pi * _hz(s) * t * d) for s in semis for d in (1, 1.003))
    env = np.minimum(1, np.minimum(t / 1.2, (dur - t) / 1.2).clip(0))
    return x * env * (0.8 + 0.2 * np.sin(2 * np.pi * 0.2 * t))


def score(track: dict, out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    dest = out / "score_synth.wav"
    if dest.exists():
        return dest
    rng = np.random.default_rng(int(hashlib.sha1(str(track.get("title", "")).encode()).hexdigest()[:8], 16))
    dur = float(track["dur"])
    mix = np.zeros(int((dur + 3) * SR))
    bar = 60 / 72 * 4                             # 72 bpm, 4 beats a bar
    scenes = track.get("scenes") or [{"start": 0, "end": dur, "bg": "courtyard"}]

    def busy(t: float) -> float:                  # how many notes per beat at time t
        for s in scenes:
            if s["start"] <= t < s["end"]:
                return 0.35 if s.get("bg") == "courtyard" else 0.75
        return 0.35

    t, i, last = 0.0, 0, 4
    while t < dur - 2.6:
        a = int(t * SR)
        p = _pad(CHORDS[i % 4], bar + 1.2) * 0.05
        mix[a:a + len(p)] += p[: len(mix) - a]
        for beat in range(8):                     # eighth notes
            bt = t + beat * bar / 8
            if bt >= dur - 2.6 or rng.random() > busy(bt) * (1 if beat % 2 == 0 else 0.5):
                continue
            last = int(np.clip(last + rng.choice([-2, -1, -1, 0, 1, 1, 2]), 0, len(SCALE) - 1))
            n = _pluck(_hz(SCALE[last] + 12), 1.6) * 0.16
            b = int(bt * SR)
            mix[b:b + len(n)] += n[: len(mix) - b]
        t += bar
        i += 1
    a = int((dur - 2.6) * SR)                     # the final chord
    p = _pad([0, 4, 7, 12], 3.2) * 0.06
    mix[a:a + len(p)] += p[: len(mix) - a]
    mix = mix[: int(dur * SR)]
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.5
    with wave.open(str(dest), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    return dest


if __name__ == "__main__":                        # python -m toonreel.synth <track.json> <out_dir>
    import json
    import sys
    p = score(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2]))
    subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)])
