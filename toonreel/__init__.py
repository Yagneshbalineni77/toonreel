"""ToonReel: a prompt (or a bulk list) -> a finished 9:16 animated story reel, drawn on the CPU.
An LLM writes the story as data (cast from the kit, sets, timed actions), Gemini TTS voices it (every line checked
by listening back), Lyria scores it, headless Chrome draws every frame from the vector kit, ffmpeg mixes, and
instagram.py posts. The shipped preset is "Dadi ki Kahani" (Hindi bedtime tales). See README.md."""
