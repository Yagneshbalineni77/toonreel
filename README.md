# ToonReel

**Animated story reels for about a dollar each, without a GPU or a video-generation model.**

Type a story idea and get back a finished 9:16 cartoon reel with talking characters, a narrator's voice, lip-sync,
an original music score, captions, a moral card, and an Instagram caption. You can post it automatically if you like.

![Frames from reels made with ToonReel](docs/preview.jpg)

```bash
python -m toonreel make --prompt "The hare and the tortoise"
# -> output/eps/<date>_the_hare_and_the_tortoise/reel_the_hare_and_the_tortoise.mp4   (1080×1920, ~60–90 s)
```

## Why it costs almost nothing

AI video models (Veo, Sora, Kling…) charge per second of video, roughly **$0.10–0.50 per second**, and they still
get characters, hands and text wrong. A 70-second reel costs **$7–35**, plus retakes.

ToonReel doesn't generate pixels with AI. It splits the job differently:

| Job | Who does it | Cost |
|---|---|---|
| Write the story **as data**: who's on stage, what they do on each line, where the camera is | an LLM (Gemini) | ~$0.80 |
| Voice every line, then listen back and re-record mistakes | Gemini TTS + a transcription check | ~$0.10 |
| Original background score timed to the scenes | Lyria (music model) | ~$0.10 |
| **Draw every frame**: characters, sets, animation, camera, captions | **code** (SVG in headless Chrome on your CPU) | **$0** |
| Mix, loudness, encode | ffmpeg | $0 |
| QA: one frame per line, checked by a vision model | Gemini | ~$0.02 |

**≈ $1 per reel (about ₹80), mostly the story writer's reasoning.** Set a Flash model as the writer and it drops
a lot further. Each episode's `usage.json` shows the tokens actually used.

The AI only decides **what happens** (a JSON script). A hand-built vector animation kit decides **how it looks**,
so characters stay on-model, nothing melts, text is always crisp, and any frame can be re-drawn exactly.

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

A reel takes about **10 minutes** on a normal laptop: story ~2 min, voice ~1, music ~1, drawing frames ~3–5
(4 parallel workers), QA ~1.

## Commands

```bash
python -m toonreel make --prompt "..."               # one reel from an idea (any language for the prompt)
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
prompt ─► story.json ─► voice/*.wav ─► track.json ─► music/score.mp3 ─► picture.mp4 ─► final .mp4 ─► Instagram
           (LLM)        (TTS + check)   (timeline)     (Lyria)          (Chrome, CPU)   (mix + QA)
```

| Step | File | What happens |
|---|---|---|
| Story | `toonreel/story.py` | The LLM writes scenes, lines, cast, timed actions per line and camera framing, **only from what the kit can draw**. A validator checks every field. Mistakes go back for up to 3 repair rounds, then anything still invalid is dropped. |
| Voice | `toonreel/voice.py` | Gemini TTS with a directed delivery. Each line is listened to, compared with the script, and re-voiced if needed. A mouth curve is computed per frame. |
| Timeline | `toonreel/timeline.py` | Line lengths become absolute times for every action, camera move and scene change. |
| Music | `toonreel/music.py` | One instrumental cue, briefed with the exact scene timings. |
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
| Voice and its direction | `VOICE`, `BASE` in `toonreel/voice.py` (any Gemini TTS voice) |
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
