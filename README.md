# sean-longform-motion

An agent skill (Claude Code, Codex and others) that makes motion graphics for narrated long-form YouTube videos. Give it a cut or a voice track; it finds the words, picks a graphic for each idea, and renders a 1920x1080 video. Pen drawings draw themselves, objects land and ease aside, maps zoom, 3D geometry turns, and every move happens once, on the spoken word, and then holds still.

![Moves from the first demo](templates/approved/moves.jpg)
![Geometry demo](templates/approved/moves-geometry.jpg)
![0D to 5D climb](templates/approved/moves-climb.jpg)

Full videos: [demo](templates/approved/demo.mp4), [geometry](templates/approved/demo-geometry.mp4), [climb](templates/approved/demo-climb.mp4) (silent on purpose).

## Install

You need [Node](https://nodejs.org) 22.19+, Python 3.10+, ffmpeg and [whisper.cpp](https://github.com/ggml-org/whisper.cpp). On a Mac: `brew install node python ffmpeg whisper-cpp`. On Linux or Windows (WSL), build whisper.cpp from its page and put `whisper-cli` on your PATH. Tested on a Mac only so far.

```bash
# Claude Code
git clone https://github.com/datassthou64-source/sean-longform-motion ~/.claude/skills/sean-longform-motion
cd ~/.claude/skills/sean-longform-motion
bash scripts/setup.sh                      # Python packages, speech model (490 MB), render browser
.venv/bin/python scripts/selftest.py       # builds and checks every demo and recipe
```
For Codex, clone into `~/.agents/skills/` instead. For any other agent, clone anywhere and tell it to read `SKILL.md`.

## Use

Start a new session in your video's folder and ask:

> Use sean-longform-motion to make motion graphics for cut.mp4

By hand:
```bash
.venv/bin/python scripts/build.py templates/demo/cards.json /tmp/my-demo
cd /tmp/my-demo && npx --yes hyperframes@0.10.80 render -q delivery --fps 24000/1001 -o renders/demo.mp4
```

## What's inside

| Path | What |
|---|---|
| `SKILL.md` | the rules, the 12 graphic types, the commands and the gates |
| `templates/recipes/` | 12 ready-to-paste cards |
| `templates/demo*/` | three complete projects: cards, word timings, every drawing, the prompts that made them |
| `templates/approved/` | the finished demos and frame sheets |
| `templates/briefs/` | fill-in prompts for new drawings |
| `references/` | settings for geometry and the climb, drawing style references, where the style comes from |
| `scripts/` | setup, transcribe, build, ink (drawing to animated line art), maps, stillness check, Premiere XML, self-test |

## Good to know

- New drawings need an image generator; the skill's example uses the Codex CLI with your own login. Everything already drawn is included and works without one.
- Transcription runs on your computer with whisper.cpp; nothing is uploaded.
- Headlines use the free font Outfit. To use your own, save it as `assets/fonts/Headline.otf`.

## Licence

MIT for the code, documents and drawings. Fonts, GSAP and sourced pictures keep their own: [ATTRIBUTION.md](ATTRIBUTION.md).
