# UNINVENTED

Short vertical films about products that don't exist, made for €0.
They look like product commercials: ray-traced glass, brushed metal, simulated water, and real recordings of thunder, rain and breaking glass.
Blender renders them, FFmpeg finishes them, and a local dashboard tracks what to post.
It is separate from the ZIBO.World site in this repository and shares nothing with it.

## Set up

Needs Python 3.13, FFmpeg and gcc (for the water in UNDO). No accounts, keys or GPU. Run everything from the repository root:

```
python3.13 -m venv .venv && . .venv/bin/activate
pip install -r uninvented/requirements.txt
python -m uninvented audit        # what this computer can do
python -m uninvented dashboard    # http://127.0.0.1:8420
```

## Make a film

```
python -m uninvented make undo    # render, edit, check. Stop any time; run it again to continue
python -m uninvented package undo # only redo type, sound and export (about a minute)
```

Expect about 3 to 6 hours per film on 4 processor cores.
`uninvented/out/<slug>/` then holds the video (1080x1920), cover, subtitles, and a caption for each platform.

Frames are rendered at full size. For a quick draft, render to another folder at `--scale 40`. Delete `uninvented/data/frames/undo` first when you change the scene.

## Post

Uploading is manual, because that is the dependable free route: open the dashboard, download the video, copy the caption, open the upload page, then save the link and later the views.
"Calendar reminders" gives you an `.ics` file that reminds you at each planned time.

The films show fictional products and look real. "Fictional concept. Not a real product." stays on screen throughout and the captions repeat it; keep both, and switch on the platform's label for AI or altered content if its rules ask for it.

## Brand standard

[BRAND.md](BRAND.md) is the permanent standard. `python -m uninvented brand` shows where each film stands. New films cannot be rendered until their plan meets it.
UNDO and Rain Jar were made before it. They are marked `predates_standard`, so they stay usable, but their gaps are still listed.

## Add a product

1. Copy a file in `concepts/` and change the text, timing, shots, sounds and captions. Remove `predates_standard`.
2. Add `scenes/<slug>.py` with `SECONDS`, `build()` and `frame(t)`. `scenes/film.py` has the photographic studio: lighting, lenses, glass, metal, stone, particles and the gloved hand. `scenes/liquid.py` simulates water.
   In the concept, `"look": "film"` gives the lens bloom, grain and quiet type, and needs a `"disclosure"` line.
3. Try single frames: `python uninvented/scenes/<slug>.py /tmp/test --only 0,60,200`
4. `python -m uninvented make <slug>`

## Limits

Without a graphics card, full-size rendering is slow. The hand wears a glove because the free model has no fingernails or skin detail. Everything is CGI; there is no filmed footage in it.
Third-party assets are all CC0 and listed in `assets/CREDITS.md`.

## Voice

The finished films use a natural voice (Kokoro, Apache-2.0) that runs on your computer. To re-edit them with it:

1. `pip install kokoro-onnx==0.7.0`
2. Download `kokoro-v1.0.onnx` and `voices-v1.0.bin` (free, about 350 MB together) from the
   [Hugging Face](https://huggingface.co/fastrtc/kokoro-onnx/tree/main) into `uninvented/data/models/`
3. `python -m uninvented package undo`

Without the model, films run on captions and sound; `--voice none` does that on purpose. `--voice flite` works without a download but sounds robotic.

## Budget guard

`budget.py` lists the free tools. Each step has to name one before it runs, anything else is refused, and the database rejects any cost above €0.
It governs this code only. It cannot stop a purchase you make on another website.

## Backup

`python -m uninvented backup` saves the database, concepts and finished films. `restore <file>` brings the database back and keeps the current one beside it. `export` writes the schedule as CSV and calendar files.

## Tests

`python -m unittest uninvented.test_uninvented`
