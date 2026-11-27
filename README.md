# ToonReel

**Animated story reels without a GPU or a video-generation model: ₹0 fully local, or about ₹30 a reel with Gemini.**

Type a story idea and get back a finished 9:16 cartoon reel with talking characters, a narrator's voice, lip-sync,
an original music score, captions, a moral card, and an Instagram caption. You can post it automatically if you like.

![Frames from reels made with ToonReel](docs/preview.jpg)

```bash
python -m toonreel make --prompt "The hare and the tortoise"
# -> output/eps/<date>_the_hare_and_the_tortoise/reel_the_hare_and_the_tortoise.mp4   (1080×1920, ~60–90 s)
```

## Two modes: ₹0 or ~₹30 a reel

AI video models (Veo, Sora, Kling…) charge per second of video, roughly **$0.10–0.50 per second**, and they still get
characters, hands and text wrong. A 70-second reel costs **₹600–3,000**, plus retakes.

ToonReel doesn't generate pixels with AI. The AI only decides **what happens** (a JSON script); a hand-built vector
animation kit decides **how it looks**, and every frame is drawn on your own CPU for ₹0. Characters stay on-model,
nothing melts, and text is always crisp.

| Step | **Zero-cost mode** (`--zero`) | **Gemini mode** (default) |
|---|---|---|
| Write the story as data | Ollama, a local LLM (e.g. `gemma3:12b`) | Gemini 3.1 Pro, ~₹13–20 |
| Voice every line | Piper or Chatterbox, open-source TTS running locally | Gemini TTS, ~₹4 |
| Listen back and re-record mistakes | faster-whisper, local | Gemini Flash, ~₹0.3 |
| Background music | composed in code (`synth.py`) | Lyria, ~₹7 |
| QA (one frame per line) | Ollama vision model | Gemini, ~₹3 |
| **Draw every frame, mix, encode** | **your CPU, ₹0** | **your CPU, ₹0** |
| **Total per reel** | **₹0** | **≈ ₹27–35** |

Gemini mode gives the more natural voice (a directed grandmother who acts every character) and an orchestral
score. Zero mode runs offline, has no bills, and has no limits. Gemini-mode prices are from Google's
[pricing page](https://aistudio.google.com/docs/pricing) (Nov 2026); each episode's `usage.json` shows the tokens a
reel really used.

## What's in a reel

- **Narration** in one storyteller voice that also does the character voices. Every line is transcribed back and
  re-voiced if a word was dropped or invented.
- **Lip-sync from the audio itself**: mouth openness per frame comes from the voice's loudness.
- **Camera direction**: wide, mid and close shots. A character is never cut in half; they're either fully in
  frame or fully out.
- **Title card, captions, moral card and end card**, loudness-normalised to −14 LUFS for Reels.
- **Instagram caption** with a hook, the moral, a call to action and hashtags.
- A **QA sheet** and `report.json` listing anything a vision model flagged.

## Quick start (about 10 minutes)

**You need:** Python 3.10+, [ffmpeg](https://ffmpeg.org/download.html) on your PATH, and a
[Gemini API key](https://aistudio.google.com/apikey). Google Chrome is used if installed; otherwise run the
`playwright install chromium` line below.

```bash
git clone https://github.com/Yagneshbalineni77/toonreel.git
cd toonreel
python -m venv venv
venv\Scripts\activate            # Windows   (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
playwright install chromium      # only if Google Chrome is not installed

cp .env.example .env             # then put your GEMINI_API_KEY in .env
python -m toonreel make --prompt "The clever crow and the pot of water"
```

No API key, or want ₹0? Use **zero-cost mode** below.

A reel takes about **10 minutes** on a normal laptop: story ~2 min, voice ~1, music ~1, drawing frames ~3–5
(4 parallel workers), QA ~1.

## Zero-cost mode: everything on your own machine (₹0)

Install the free, open-source pieces once:

1. **Ollama** (the local LLM that writes the story): download it from **https://ollama.com**, then pull a model:
   ```bash
   ollama pull gemma3:12b        # good Hindi; needs ~10 GB RAM
   ollama pull gemma3:4b         # lighter (8 GB RAM laptops); set OLLAMA_MODEL=gemma3:4b in .env
   ```
   Other models that write good Hindi also work (Qwen, Llama…); set `OLLAMA_MODEL`. Gemma 3 can also see images, so it
   does the QA check too.
2. **The local voice and listen-back check:**
   ```bash
   pip install -r requirements-zero.txt          # piper-tts + faster-whisper
   ```
3. **A Hindi Piper voice** (2 files, ~60 MB) from [rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices/tree/main/hi/hi_IN)
   into a `voices/` folder:
   ```bash
   mkdir voices
   curl -L -o voices/hi_IN-priyamvada-medium.onnx      https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/priyamvada/medium/hi_IN-priyamvada-medium.onnx
   curl -L -o voices/hi_IN-priyamvada-medium.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/priyamvada/medium/hi_IN-priyamvada-medium.onnx.json
   ```
   Also available: `pratham` and `rohan` (male voices). Point `PIPER_VOICE` at the one you want.

Then make reels exactly as before, adding `--zero`:

```bash
python -m toonreel --zero make --prompt "चालाक लोमड़ी और कौआ"
python -m toonreel --zero bulk --n 5
```

**A more natural voice (optional):** [Chatterbox](https://github.com/resemble-ai/chatterbox), an open-source model
that speaks Hindi among 23 languages. Run `pip install chatterbox-tts` and set `ZERO_TTS=chatterbox`. It downloads
its weights (~3 GB) on first use and is slower on a CPU than Piper. `CHATTERBOX_VOICE=my_voice.wav` makes it speak
like a reference clip; use only a voice you have the right to use.

How zero mode differs from Gemini mode:
- **Voice:** one voice reads every line, and characters get their own voice from a pitch shift (the mouse higher,
  the lion lower). Gemini mode acts each character with direction instead.
- **Music:** a gentle pentatonic lullaby composed in code from the scene timings, instead of Lyria's full score.
- **Story quality:** depends on the model. A small local model needs more repair rounds; the validator still
  guarantees that only what the kit can draw reaches the screen.
- **Speed:** a 12B model on a CPU takes a few minutes per story draft. A GPU makes Ollama much faster but isn't required.

## Commands

```bash
python -m toonreel make --prompt "..."               # one reel from an idea (any language for the prompt)
python -m toonreel --zero make --prompt "..."        # the same, ₹0, fully local
python -m toonreel make --prompt "..." --secs 75     # aim longer or shorter (default 65 s)
python -m toonreel make --ep output/eps/<folder>     # re-make after hand-editing story.json
python -m toonreel bulk --n 5                        # 5 new tales you haven't made yet
python -m toonreel bulk --n 5 --queue                # ...each queued for the next Instagram slot
python -m toonreel post output/eps/<folder>          # Instagram dry run (checks file + caption)
python -m toonreel post output/eps/<folder> --live   # post now
python -m toonreel.instagram queue run --live        # keep running; posts whatever is due
```

Every stage is cached in the episode folder. If something fails, run the same command again and it resumes.
`output/registry.json` remembers what you've made, so `bulk` never repeats a story.

## How it works

```
prompt ─► story.json ─► voice/*.wav ─► track.json ─► music ─► picture.mp4 ─► final .mp4 ─► Instagram
           (LLM)        (TTS + check)   (timeline)   (Lyria /   (Chrome, CPU)   (mix + QA)
                                                      synth)
```

`toonreel/ai.py` is the one switch: each AI step goes to Gemini or to the local tool.

| Step | File | What happens |
|---|---|---|
| Story | `toonreel/story.py` | The LLM writes scenes, lines, cast, timed actions per line and camera framing, **only from what the kit can draw**. A validator checks every field. Mistakes go back for up to 3 repair rounds, then anything still invalid is dropped. |
| Voice | `toonreel/voice.py` | Gemini TTS with a directed delivery. Each line is listened to, compared with the script, and re-voiced if needed. A mouth curve is computed per frame. |
| Timeline | `toonreel/timeline.py` | Line lengths become absolute times for every action, camera move and scene change. |
| Music | `toonreel/music.py`, `synth.py` | One instrumental cue (Lyria) briefed with the exact scene timings, or in zero mode a lullaby composed in code from those timings. |
| Frames | `toonreel/render.py` + `kit/` | `kit/kahani.html` loads in headless Chrome with the timeline injected. `frame(t)` is deterministic, so N workers each draw a slice and ffmpeg joins them losslessly. |
| Mix | `toonreel/mix.py` | Voice plus music ducked under the voice, normalised to −14 LUFS with a peak limiter. |
| QA + caption | `toonreel/__main__.py` | A contact sheet of one frame per line goes to a vision review; then `caption.txt` and `report.json` are written. |
| Post | `toonreel/instagram.py` | Official Instagram Graph API with resumable upload (no public hosting needed), time-slot queue, automatic retries. |

## The animation kit (`toonreel/kit/`)

All art is SVG drawn by code. Add to it and the story writer can use the new pieces immediately, because
`catalog.py` reads the cast and sets straight from the JS.

- **44 characters:** monkey, lion, tiger, rabbit, fox, jackal, wolf, dog, cat, mouse, elephant, deer, cow, goat,
  bear, donkey, squirrel, pig, horse, camel, crow, sparrow, parrot, peacock, owl, eagle, hen, swan, crocodile,
  tortoise, frog, boy, girl, king, queen, farmer, farmer_wife, merchant, sage, oldman, soldier, thief, woman, man.
  Each one blinks, looks, talks, walks and has moods.
- **7 sets:** river, forest, village, field, pond and palace, each in day, evening or night, plus a courtyard for
  the storyteller's framing scenes.
- **37 actions:** enter, exit, walk, run, swim, fly, leap, jump, hop, dive (with a splash), peek, laugh, cry, sleep,
  wake, fall, hide, appear, grow, shrink, dance, think, hold, drop, ride and more.
- **12 props** and **6 emotes**.

| File | Contents |
|---|---|
| `core.js` | SVG helpers and the character rig (blink, look, mouth, walk cycle, ears, wings, tail) |
| `chars.js` | The cast |
| `bgs.js` | The sets |
| `runtime.js` | The player: timed actions → poses, camera, captions, title, moral and end card |

## Example channel: Dadi ki Kahani

The default preset is the one we run on Instagram, [@dadi.ki.kahani.official](https://www.instagram.com/dadi.ki.kahani.official/):
a grandmother (Dadi) tells her grandson a classic Indian folk tale at bedtime, in Hindi. The reel opens and
closes in her courtyard, and she does every character's voice.

Everything that makes it *Dadi ki Kahani* sits in a few places, so you can make your own channel:

| Change | Where |
|---|---|
| Storyteller, language, tone, length, story rules | `BRIEF` in `toonreel/story.py` |
| Voice and its direction | `VOICE`, `BASE` in `toonreel/voice.py` (any Gemini TTS voice); zero mode: `PIPER_VOICE`, and character pitches in `PITCH` in `toonreel/ai.py` |
| Music style | `brief()` in `toonreel/music.py` |
| Title badge, end card, colours, font | `toonreel/kit/kahani.html` |
| Instagram caption template and hashtags | `caption()`, `TAGS` in `toonreel/__main__.py` |
| Characters, sets, actions | `toonreel/kit/*.js` |

## Instagram auto-posting

One-time setup, about 30–45 minutes, no App Review needed:
**[docs/INSTAGRAM_SETUP.md](docs/INSTAGRAM_SETUP.md)**. After that, put `IG_ACCESS_TOKEN` and `IG_USER_ID` in
`.env` and use `post` or `bulk --queue`.

Lessons from real use:

- *"API access blocked"*: open the Instagram app once, clear any security checkpoint, confirm the app under
  Settings → Apps and websites, then try again.
- Big files fail on slow connections with `ProcessingFailedError`, so the uploader re-encodes anything above
  4 Mbps first. Flat cartoon art loses nothing visible. A failed queued post is retried 3 times, 15 minutes apart.
- The token lasts 60 days. Run `python -m toonreel.instagram refresh` once a month.

## Limits

- It draws only what the kit has. A story that needs a net, rain or fire is told without it, and QA flags the
  gap. Add the prop or effect to the kit and re-make.
- The shipped preset is Hindi. Other languages need a font that covers the script and a changed `BRIEF`.
- QA is advisory. Watch a reel before posting it.

## License

Code: MIT (see `LICENSE`). Font: Baloo 2 by Ek Type, SIL Open Font License 1.1 (`toonreel/kit/fonts/OFL.txt`).
The example stories are retellings of public-domain folk tales (Panchatantra, Jataka, Aesop).
