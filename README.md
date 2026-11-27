# दादी की कहानी · Dadi ki Kahani

**Type a story idea. Get a finished, animated Hindi kids' story reel, ready for Instagram. No GPU needed.**

Dadi (grandma) tells her grandson Chintu a bedtime story. The story plays out as a 2D cartoon with talking
animals, voices, music, Hindi captions and a moral at the end. Every frame is drawn as vector art in a headless
browser on your own CPU, so there is no video-generation model and no GPU bill.

![Frames from three reels made with this repo](docs/preview.jpg)

```bash
python -m dadi_kahani make --prompt "खरगोश और कछुए की दौड़"
# -> output/eps/<date>_the_hare_and_the_tortoise/Dadi_ki_Kahani_the_hare_and_the_tortoise.mp4  (1080×1920, ~60–90 s)
```

See reels made with it on Instagram: [@dadi.ki.kahani.official](https://www.instagram.com/dadi.ki.kahani.official/)

---

## What you get per reel

- A **9:16 MP4** (1080×1920, 30 fps, −14 LUFS loudness) with a title card, captions, the moral (सीख) and an end card.
- **Dadi's voice for every line.** She does all the character voices, the way a real dadi does. Every line is
  transcribed back and re-recorded if a word came out wrong.
- **Lip-sync from the actual audio.** The mouths move with the voice's loudness frame by frame.
- **An original background score** written to the scene timings: a lullaby in the courtyard, the story's moods,
  then the lullaby again.
- **An Instagram caption** with a Hinglish hook, the moral, a call to action and hashtags.
- **A QA sheet** with one frame per line, checked by a vision model. Problems are listed in `report.json`.
- Optional **auto-posting to Instagram** through the official Graph API, either now or in daily time slots.

## Quick start (about 10 minutes)

**You need:** Python 3.10+, [ffmpeg](https://ffmpeg.org/download.html) on your PATH, and a
[Gemini API key](https://aistudio.google.com/apikey). Google Chrome is used if installed; otherwise run the
`playwright install chromium` line below.

```bash
git clone https://github.com/Yagneshbalineni77/dadi-ki-kahani.git
cd dadi-ki-kahani
python -m venv venv
venv\Scripts\activate            # Windows   (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
playwright install chromium      # only if Google Chrome is not installed

cp .env.example .env             # then put your GEMINI_API_KEY in .env
python -m dadi_kahani make --prompt "चालाक लोमड़ी और कौआ"
```

The first reel takes about **10 minutes** on a normal laptop: story ~2 min, voice ~1 min, music ~1 min,
drawing the frames ~3–5 min, QA ~1 min.

## Commands

```bash
python -m dadi_kahani make --prompt "बंदर और मगरमच्छ"        # one reel from an idea (Hindi or English prompt)
python -m dadi_kahani make --prompt "..." --secs 75           # aim for a longer/shorter reel (default 65 s)
python -m dadi_kahani make --ep output/eps/<folder>           # re-make after hand-editing story.json
python -m dadi_kahani bulk --n 5                              # 5 new classic tales you have not made yet
python -m dadi_kahani bulk --n 5 --queue                      # ...and queue each one for the next Instagram slot
python -m dadi_kahani post output/eps/<folder>                # Instagram dry run (checks the file + caption)
python -m dadi_kahani post output/eps/<folder> --live         # post it now
python -m dadi_kahani.instagram queue run --live              # keep running; posts whatever is due
```

Every stage is cached in the episode folder. If something fails, run the same command again and it resumes.
`output/registry.json` remembers every tale you made, so `bulk` never repeats one.

## How it works

```
prompt ─► story.json ─► voice/*.wav ─► track.json ─► music/score.mp3 ─► picture.mp4 ─► final .mp4 ─► Instagram
           (Gemini)     (Gemini TTS)    (timeline)     (Lyria)          (Chrome, CPU)   (mix + QA)
```

| Step | File | What happens |
|---|---|---|
| Story | `dadi_kahani/story.py` | Gemini writes the story **as data**: 3–5 scenes (courtyard → story sets → courtyard), 11–15 Devanagari lines, who is on stage, timed actions per line (walk, jump, dive, laugh…), and camera framing. A validator checks every field against the kit. Mistakes go back to the writer for up to 3 rounds; anything still invalid is dropped. |
| Voice | `dadi_kahani/voice.py` | Gemini TTS voice **Gacrux**, directed as a warm grandmother. Each line is transcribed back and re-voiced if it doesn't match the script. A mouth-openness curve per frame comes from the audio. |
| Timeline | `dadi_kahani/timeline.py` | Turns line lengths into absolute times for lines, actions, cameras and scene changes. |
| Music | `dadi_kahani/music.py` | One Lyria cue written to the exact scene timings. Instrumental only. |
| Frames | `dadi_kahani/render.py` + `kit/` | `kit/kahani.html` is opened in headless Chrome with the timeline injected. `frame(t)` draws any moment, so 4 workers each draw a quarter of the frames in parallel and ffmpeg joins the pieces. |
| Mix | `dadi_kahani/mix.py` | Voice plus music ducked under the voice, normalised to −14 LUFS with a peak limiter. |
| QA + caption | `dadi_kahani/__main__.py` | A contact sheet of one frame per line goes to a vision review, then `caption.txt` and `report.json` are written. |
| Post | `dadi_kahani/instagram.py` | Official Instagram Graph API with resumable upload, so no public video hosting is needed. Includes a queue with time slots and retries. |

## The animation kit (`dadi_kahani/kit/`)

Everything on screen is SVG drawn by code, so you can add to it.

- **44 characters:** monkey, lion, tiger, rabbit, fox, jackal, wolf, dog, cat, mouse, elephant, deer, cow, goat,
  bear, donkey, squirrel, pig, horse, camel, crow, sparrow, parrot, peacock, owl, eagle, hen, swan, crocodile,
  tortoise, frog, boy, girl, king, queen, farmer, farmer_wife, merchant, sage, oldman, soldier, thief, woman, man.
  Each one blinks, looks around, talks, walks, and has moods.
- **7 sets:** river, forest, village, field, pond and palace, each in day, evening or night, plus Dadi's courtyard
  that opens and closes every story.
- **37 actions:** enter, exit, walk, run, swim, fly, leap, jump, hop, dive (with a splash), peek, laugh, cry, sleep,
  wake, fall, hide, appear, grow, shrink, dance, think, hold, drop, ride and more.
- **12 props** (mango, roti, crown, coins, stone…) and **6 emotes** (heart, idea, question, angry, sparkle, music).
- **Camera:** wide, mid and close. It never cuts a character in half: someone is either fully in frame or fully out.

| File | Contents |
|---|---|
| `core.js` | SVG helpers and the character rig (blink, look, mouth, walk cycle, ears, wings, tail) |
| `chars.js` | The cast |
| `bgs.js` | The sets |
| `runtime.js` | The player: turns timed actions into each character's pose, plus camera, captions, title, moral and end card |

**Add a character or a set in the JS and the story writer can use it immediately:** `catalog.py` reads the cast
and sets straight from the JS files.

## Make it yours

- **Brand / channel name:** the title badge and end card are in `kit/kahani.html` (`#brand`, `#endcard`); the
  caption template and hashtags are in `caption()` and `TAGS` in `dadi_kahani/__main__.py`.
- **Voice:** change `VOICE` and the direction text `BASE` in `dadi_kahani/voice.py`. Any Gemini TTS voice works.
- **Story rules** (length, tone, language, moral): the `BRIEF` prompt in `dadi_kahani/story.py`.
- **Models:** set them in `.env` (see `.env.example`).
- **Fix a reel by hand:** edit `output/eps/<folder>/story.json` (a line, an action, a camera), then run
  `make --ep <folder>`. Lines whose text didn't change keep their cached voice.

## What it costs

There is no GPU and no paid video model; the frames are drawn on your own CPU. The only spend is Gemini API calls,
roughly **US$1 (about ₹80) per reel** at today's prices. Most of that is the story writer "thinking" on
Gemini 3.1 Pro. To cut it, set `DADI_WRITER_MODEL` to a Flash model; stories may need more repair rounds.
Each episode's `usage.json` shows the tokens used.

## Instagram auto-posting

One-time setup, about 30–45 minutes, no App Review needed:
**[docs/INSTAGRAM_SETUP.md](docs/INSTAGRAM_SETUP.md)**. After that, put `IG_ACCESS_TOKEN` and `IG_USER_ID` in
`.env` and use `post` or `bulk --queue`.

Lessons from real use:

- If Meta answers *"API access blocked"*, open the Instagram app once, clear any security checkpoint, and confirm
  the app under Settings → Apps and websites. Then try again.
- Big files (over ~45 MB) sometimes fail on slow connections with `ProcessingFailedError`. The uploader
  re-encodes anything above 4 Mbps to a lighter file first, and the queue retries a failed post 3 times,
  15 minutes apart.
- The token lasts 60 days. Run `python -m dadi_kahani.instagram refresh` once a month.

## Folder layout

```
dadi_kahani/          the package (story, voice, timeline, music, render, mix, instagram, gemini)
dadi_kahani/kit/      the animation kit (HTML + JS + Baloo 2 font)
docs/                 Instagram setup guide, preview image
output/eps/<folder>/  one folder per reel: story.json, voice/, music/, track.json, the MP4, caption.txt, report.json
```

## Limits

- The kit draws what it has. A story that needs something it can't draw (a net, rain, a fire) is told without
  it, and QA flags the gap in `report.json`. Add the prop or effect to the kit and re-make.
- Hindi (Devanagari) only for now. The writer, voice and captions could be pointed at another language.
- QA is advisory. Watch a reel before you post it.

## License

Code: MIT (see `LICENSE`). Font: Baloo 2 by Ek Type, SIL Open Font License 1.1 (`dadi_kahani/kit/fonts/OFL.txt`).
The stories are retellings of public-domain folk tales (Panchatantra, Jataka, Aesop and others).
