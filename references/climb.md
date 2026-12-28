# `climb`: 0D to 5D in one shot

Read this when he walks through the dimensions, or through any two or more of them in a row. Finished example: `templates/demo-climb/cards.json`. Where the ideas came from: Ridddle, "All 7 Dimensions Explained in Detail" (youtube -gPFxMHWV8w): the ladder, the man in every dimension, the life stretched through time, the choice tree. Redrawn in Sean's look; none of its footage is used.

`climb` sits at the top level of `cards.json`: `cues` (step: his phrase, or seconds) and `names` (the six words on the scale, from what he says). The movements around each cue are built in. Cards are `{"type": "climb", "start": ...}`, one per line he says; the shot runs straight through the cuts, so each can also be used on its own in Premiere.

| Cue | What starts on it |
|---|---|
| `point` | the man, already drawn, is squeezed into a gold point |
| `pull`, `line` | the point is pulled into a line; "1D" arrives |
| `first` | he draws himself on the line |
| `forward`, `backward` | he walks one way, then back |
| `widen`, `flat` | he un-draws and the line widens into a sheet; he is drawn flat on it, "2D" arrives |
| `tilt`, `depth` | the camera tilts the sheet; it rises into a cube and he stands up, "3D" |
| `time` | the cube narrows to one moment, "4D" |
| `past`, `present`, `future` | baby and boy slide out left, now turns gold, older and old slide out right |
| `string`, `bar` | the moments join into one life over a line; gold runs along it to now |
| `fifth` | the line becomes the ground, the trunk grows from the "present" dot, "5D" |
| `tree`, `choice` | it branches; one path turns gold |

- **Only part of it:** give the cues for that part, with none missing in between. Earlier steps count as done, later ones never happen (`depth` to `bar` = 3D to 4D).
- **Room between cues:** `pull` to `first` about 1.3 s, `forward` to `backward` 0.7 s, `backward` to `widen` 1.2 s, `widen` to `flat` 1 s, `tilt` to `depth` 1.5 s, `time` to `past` 0.8 s, `bar` to `fifth` 1.6 s, `fifth` to `tree` 1 s, `tree` to `choice` 2 s. `choice` at least 1 s before the end.
- **Drawings:** the approved man is used unless this video's `img/` has its own `man-1`, `walk-1` to `walk-8` or `ages-1` to `ages-4` (briefs: `templates/demo-climb/codex/`).
- **6D and up** are not built. Add them in `assets/climb.js` with cues in `climb_keys()` in `scripts/build.py`.
