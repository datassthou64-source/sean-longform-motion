# Templates from the approved videos

Three finished demos set the standard. Open the sheet before planning cards, and play the video when timing matters. They are silent on purpose (the original voice is not in this repo), and `words.json` carries the cue words so everything still builds.

| Sheet | Video | Project | Use it for |
|---|---|---|---|
| `approved/moves.jpg` (rows: walk-in scene, object and name, character and name, map, things that grow) | `approved/demo.mp4` | `demo/` | places, books, history |
| `approved/moves-geometry.jpg` | `approved/demo-geometry.mp4` | `demo-geometry/` | ideas, physics, dimensions |
| `approved/moves-climb.jpg` | `approved/demo-climb.mp4` | `demo-climb/` | walking up the dimensions |

| He is... | Copy | See it at |
|---|---|---|
| describing a place and someone acting in it | `recipes/scene-walk-in.json` | 0:00 to 0:08 |
| introducing a book or object | `recipes/object-name.json` | 0:08 to 0:11 |
| introducing a person | `recipes/person-name.json` | 0:11 to 0:17 |
| saying how something grew | `recipes/real-things-grow.json` | 0:17 to 0:25 |
| naming a character or idea | `recipes/scene-figure-title.json` | 0:25 to 0:31 |
| naming a place, then what is there | `recipes/map-to-visual.json` | 0:42 to 0:50 |

From the geometry video:

| He is... | Copy | See it at |
|---|---|---|
| describing a flat world, something passing through it, then rising above it | `recipes/geometry-pass-and-lift.json` | 0:05 to 0:25 |
| saying a higher level makes the lower ones | `recipes/geometry-project-down.json` | 0:25 to 0:35 |
| putting a person above the things in life, and something coming down through them | `recipes/stand-above.json` | 0:35 to 0:52 |
| giving a number and its parts | `recipes/count-parts.json` | 0:52 to 0:58 |
| adding numbers up | `recipes/count-sum.json` | 1:02 to 1:07 |

The whole project is `demo-geometry/` (its drawing briefs are in `demo-geometry/codex/`).

From the climb video (project: `demo-climb/`; cues and part-climbs: `../references/climb.md`):

| He is... | Copy | See it at |
|---|---|---|
| walking up the dimensions | `recipes/dimension-climb.json` | all of it |
| only point, line and flat surface | same, cues `point` to `flat` | 0:00 to 0:13 |
| only depth and time | same, cues `depth` to `bar` | 0:14 to 0:24 |
| only time as past, present and future | same, cues `time` to `bar` | 0:18 to 0:24 |
| only choices as a tree | same, cues `fifth` to `choice` | 0:25 to 0:30 |

`list`, `quote` and `compare` cards: copy from `demo/cards.json`. `term` and `callouts`: `demo/cards-term-callouts.json` (these two are not in the demo video).

## How to use one
1. Paste the recipe into `cards` in your `cards.json`.
2. Change what `_change` lists and keep what `_keep` lists. The build ignores these notes.
3. Times written `"+1.2"` count from the start of the card, so the timing travels with it. Swap them for his spoken phrase wherever a word should trigger the move.
4. New drawings: fill in the [SLOTS] in `briefs/`. The finished king, grove and relief briefs are in `demo/codex/`.

## What went wrong on the way, and the fix
| Mistake | Fix |
|---|---|
| Flat drawings that only swapped ("can you animate it?") | separate pieces, moved by code |
| Edges faded to hide a cropped drawing ("why weird fade opacity?") | draw everything whole; `ink.py` stops on a cropped one |
| The name appeared while the picture was still sliding over it | the picture leaves 0.48 s before the name (built in) |
| Feet slid on the spot | one pose per half stride, steady speed |
| Snapped from walking to facing us | two in-between poses, head kept on the same spot |
| The person got lost in busy scenery | scenery dims to 0.35 to 0.5 as they enter |
| A blank square sat there for 4 s | hatch it, and start the tilt on his first words |
| The payoff cut away in under a second | finish the last move about 1 s before the cut |
| A ghosted, 30% drawing looked washed out | draw it at full strength, then turn it gold |
| Light ran over his face and between his legs | in at the shoulders, out under the feet |
| Sheet edges flew in as loose lines | draw the sheet when the camera has nearly stopped |
| One drawing's lines were thinner than the rest | `ink.py --bold` |
| Legs popped between two poses, then slid frozen | 8 poses, chosen by distance walked |
| He was squashed into the line and looked crushed | the drawing un-draws |
| He floated while a loose line swung round | keep something under his feet: the old line becomes the ground |
| Tree branches crossed and tangled | five levels, and a shape checked for no crossings |
| Two ages looked like the same man | change beard, hair and clothes, not only wrinkles |
| Crude old engraving ("are you sure this is the right visual?") | check it is the right scene, then redraw it cleanly and say it is a redraw |
