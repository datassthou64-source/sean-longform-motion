---
name: sean-longform-motion
description: Build motion graphics for Sean's long-form YouTube videos (HyperFrames, 1920x1080) in his own look - his dark soil ground, the real object or a pen drawing of what he is saying, things draw themselves, walk in or ease aside once on the word Sean says and then hold still. Twelve graphic types modelled on the Larsen Bible-history video (scene, place, term, list, facts, callouts, compare, quote, growth, plus geo for real 3D geometry, climb for the walk from 0D to 5D, and marks for counting) without its flickering paper. Use whenever the user asks for motion graphics, MGs, explainer cards, callouts, a labelled painting or artifact, a map, a side-by-side, a quote card, a timeline, a count or a dimensions/geometry explainer for a narrated long-form video, or for "the Sean style" or "the Larsen style".
---

# Sean long-form motion graphics

**Good result:** the viewer sees the exact thing Sean is naming, on his normal background, and nothing on screen moves unless he has just said something new.

**The standard:** the three finished demos. Read `templates/README.md` and look at `templates/approved/moves.jpg`, `moves-geometry.jpg` and `moves-climb.jpg` before planning cards; start each card from its recipe there. "He" and "Sean" below mean whoever narrates the video.

**First use on a computer:** run `bash scripts/setup.sh` from this folder (it says what is missing), then `.venv/bin/python scripts/selftest.py`. Do this yourself, without asking, if `.venv` does not exist.

## Rules
1. **Move for a reason, then hold.** Lively is wanted; endless motion is not. So: things draw themselves, walk in, zoom to a place or make room on his words, once, easing in and out, and then stay still. No flickering paper, drift, floating, breathing or looping. One exception: waves and vibrations keep travelling to the last frame, driven by the timeline; `still_check.py` then names those cards. The background is a still image.
2. **Everything sits on his background.** Dark soil on every card, seen around every picture. No full-screen paintings or photos: the build refuses them. `"ground": "bone"` (light) only for a video without captions, when the user asks.
3. **Show it, two ways.**
   - **A real thing** (book, person, artifact, place): the actual one, fetched online. The real book cover, not its title alone; the real volumes, not drawn bars; a map when he names a place.
   - **A scene, an action or an idea:** a pen drawing of exactly what he is saying (`scene`), light lines on soil, never faded at the edges: every tree and figure is drawn whole. This is the look of the Larsen reference and the default when a card would otherwise be words only. A drawing never stands in for a real object, and never claims to be one.
   - **One viewpoint per scene, feet on the floor, true sizes:** in a flat side-view room, people and furniture are drawn exactly from the side, both soles and all chair legs on the floor line, props at their real size next to the person. `ink.py --cols` can rub out soles on a sheet without a floor line: check the feet.
4. **How things move.** An object lands in the centre, then eases left as its name appears (book, portrait, drawing). Text and pointers arrive in 0.25 to 0.6 s; a move takes 0.65 to 0.8 s; a drawing drawing itself 1 to 1.6 s; a map zoom about 2.2 s. No bounce. A flat drawing that only swaps is not enough.
5. **His words.** On-screen text comes from what he says. In a sentence or list, the plain text font for the sentence and the bold headline font only for the important words. Fix spelling of names, never the claim. A name, date or label he doesn't say needs a source and a mention to the user.
6. **Named = shown, and never long without a picture.** Every place, people, group, object, symbol or number relation the speaker names gets its picture on that word. Read every stretch of 35 s or more with only the speaker on screen word by word before export; leave it bare only if nothing in it can be shown. Each picture sits on the words that name it, never on a neighbouring claim about a group of people.
7. Everything stays above y = 870, because his captions sit below it.
8. **No source line on screen.** Keep `credit` in cards.json: it goes to `CREDITS.txt` for the YouTube description.

## Pick the type
| He is... | Type | What happens |
|---|---|---|
| describing a scene, a person doing something, an idea | `scene` | a pen drawing in pieces: scenery draws itself, people walk in and change pose, scenery dims behind them. With a title it starts in the centre and eases left |
| naming a place and what is there | `place` | wide map zooms slowly into the country, the spot is marked, the map eases left and a drawing of what is there appears on the right with pointers; parts of it can grow |
| using a strange word or name | `term` | word, gold rule, meaning under it |
| counting points or asking questions | `list` | title, then up to 5 numbered points |
| introducing a person, book or object | `facts` (`look`: photo, book, cutout) | the picture lands in the centre and eases left as the name and facts arrive; if the picture comes second, the text makes room once |
| pointing out parts of a picture | `callouts` | gold dot and line to the exact spot on a contained picture, then the label |
| naming 2 to 5 things that belong together | `compare` | pictures side by side, each on its name |
| quoting a text | `quote` | the quote phrase by phrase, source under it |
| explaining dimensions, space, or one level above another | `geo` | a pen drawing with real 3D geometry in one unbroken shot: the camera tilts and pulls back, shapes pass through, lift off or project down, and gold marks the point. Settings: `references/geometry.md` |
| walking through the dimensions, 0D to 5D or part of it | `climb` | one man in one unbroken shot: point, line, sheet, cube, a life strung through time, a tree of choices, with a scale on the left that fills as he climbs. You give the words, the timing is built in: `references/climb.md` |
| giving a number, its parts or a sum | `marks` | big numerals on his words, one drawn mark per counted thing under them, the added part in gold |
| showing how much something grew | `growth` | the real covers (`imgs`, one per item) or dots counted out along a line |

One idea per card. Most cards need a picture or drawing; words alone are for a term, a quote or a short list. If a passage fits none of these, leave Sean on camera. What each type came from, with times: `references/reference-breakdown.md` (read when choosing a layout or adding a type).

## Build
Work in `<video folder>/motion/`: `cards.json`, `img/`, narration and words. Paste cards from `templates/recipes/`; whole working projects are `templates/demo/`, `templates/demo-geometry/` and `templates/demo-climb/`.

```bash
K="<the folder this SKILL.md is in>"; PY="$K/.venv/bin/python"
# 1. word timings of the final cut's audio
ffmpeg -i cut.mp4 -vn -c:a aac -b:a 192k narration.m4a
"$PY" "$K/scripts/transcribe.py" narration.m4a words.json
# 2. write cards.json, then build
"$PY" "$K/scripts/build.py" cards.json hf
# 3. check, look, render
cd hf && npm run check
npx --yes hyperframes@0.10.80 snapshot --at <last second of each card> --no-end -o ../snaps
npx --yes hyperframes@0.10.80 render -q delivery --fps 24000/1001 -o renders/<name>-V1.mp4
# 4. nothing moves when it shouldn't
"$PY" "$K/scripts/still_check.py" . renders/<name>-V1.mp4
# 5. only if the user edits in Premiere, always after the render: premiere-cuts.xml, one clip per card at its timecode
node "$K/scripts/markers-csv-to-fcpxml.mjs" . && node "$K/scripts/verify-cuts.mjs" .
```

**cards.json.** Top level: `duration`, `audio` (leave out for a silent video), `words`, `cards`. Start a card on its first shown words, so it never opens on empty ground. Any time (`start`, `at`, `image_at`, `source_at`, `sub_at`) is seconds, `"+1.2"` (seconds after the card starts; not for `start`) or a phrase he says, spelled the way whisper wrote it ("addis" for Attis); `text` holds the correct spelling. A phrase he doesn't say stops the build. For a line he repeats, use seconds.
- `end`: leave out to hold until the next card. A phrase holds 2 s past it, and then the frame is black until the next card, so an editor can cut away there.
- `ground`: leave out for soil. `credit`: every sourced picture needs one, for `CREDITS.txt`.
- `callouts`: `point` is a fraction of the picture (0 to 1). `label_y` is a fraction of the frame height. Open the picture and read the spot off it, then check it in the snapshot.
- `ink: true`: a transparent PNG line drawing, recoloured to suit the ground.

**Drawings.** Reuse the ones in `templates/demo*/img/` when they fit. New ones animate because they are made in separate pieces, so ask for pieces, not a finished scene. Fill in the briefs in `templates/briefs/` (scenery, person, clean redraw; technique references: `references/drawing-style-*.png`). Any image generator that follows a reference image works: black lines on pure white, PNG. This is the Codex CLI version (needs the user's own Codex login). With no image generator, ask the user for one, or use the bundled drawings and the types that need none (`term`, `list`, `quote`, `geo`, `marks`, `climb`, `growth`):
```bash
codex exec --skip-git-repo-check -s workspace-write --add-dir ~/.codex/generated_images "Follow the instructions in CODEX-person.md exactly." -i <1-2 reference drawings> < /dev/null
I="$K/scripts/ink.py"
"$PY" "$I" sketches/tree.png img/tree.png --from 0.5,0.95    # draws itself from the roots; --no-matte for the farthest scenery
"$PY" "$I" sketches/king-walk.png img/walk.png --cols 4      # a sheet of 4 poses -> walk-1.png ... walk-4.png; add --from so a pose can draw itself
"$PY" "$I" sketches/house.png img/house-gold.png --gold --from 0.5,0.02      # the same drawing in gold, to light it up; --bold thickens thin lines
```
Run the briefs side by side, about 4 minutes. One character = pose sheets of four, always from the same reference drawing. Look at every pose on the soil ground: hands, faces, same person. In `scene`, `layers` go back to front, `box` is [centre x, bottom y, height]; match head sizes between the walking and the standing sheet, and tie steps to distance: one pose per half stride (about 0.3 s and 100 px for a 520 px walker), `ease: "none"`, and give him in-between poses when he stops or turns. A walk seen closely needs 8 poses (four plus their in-betweens), picked by distance, so walking back plays them in reverse.

**Maps.** `"$PY" "$K/scripts/make_map.py" mapdata Italy img/italy.json Tiber Po` makes the outline file for any country (rivers optional); it downloads the Natural Earth data the first time.

**Pictures.** Old books: Internet Archive scans (`https://archive.org/download/<id>/page/cover_w900.jpg`, or `title`). Wikimedia Commons (one batched request, pause between downloads, or it blocks you) and the Cleveland Museum open-access API. Record artist and licence. At least 1200 px on the long side; a small scan of line art can be enlarged and traced to a mask as in the demo's `philae-relief.png`.

## Gates
| Gate | Pass |
|---|---|
| `build.py` | finishes with no STOPPED and no WARNING |
| `npm run check` | 0 errors. `dead_stretch` warnings (and `film_silent` on a silent video) are the stillness we want: ignore them, never add motion to clear them |
| `still_check.py` | PASS |
| Snapshots | each pointer touches the thing it names; no text over a face; the same person in every pose |
| `verify-cuts.mjs` (Premiere only) | exit 0 |

Then one look by a fresh reviewer who did not make it, one fix pass, and hand over the MP4 with `CREDITS.txt`.

## Fonts
Headlines use Outfit, text uses DM Sans (both free, included). Sean's own videos use PP Nikkei Line Ultrabold, a paid font that is not included. With a licence, or to use any other headline font, save it as `assets/fonts/Headline.otf` (or `.ttf`, `.woff2`): the build picks it up. Then check the snapshots, because widths change.

## Adding a type
Add a `c_<name>` function in `scripts/build.py` that uses `anim()` for every movement, so `still_check.py` knows about it. No loops. Then add a card to the demo. When the user approves a new move, add its recipe and a row in `templates/README.md`.
