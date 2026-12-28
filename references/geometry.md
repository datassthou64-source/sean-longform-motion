# `geo` and `marks`: every setting

Read this when you change a geometry recipe or build a new shot. Finished example: `templates/demo-geometry/cards.json`.

A `geo` card has `set` (values the shot starts with), `moves` (`[value, to, when, seconds, ease]`, each value moving from where it last stood), `texts` and optional `layers` (drawings, same fields as in `scene`). `when` takes seconds, `"+1.2"` or his phrase. Ease: leave out for `power2.inOut`; `sine.inOut` for camera and drawing; `none` for steady.

| Values | What they do |
|---|---|
| `el`, `az` | camera height in degrees (89.9 = straight down, 27 = the approved view, 11 = nearly flat levels) and turn (-25) |
| `k`, `cx`, `cy` | size (pixels per unit) and where the scene sits on screen. Approved: 142 centred, 113 at cx 655 beside a panel or text |
| `tx`, `ty`, `tz` | the point the camera looks at |
| `sheet`, `grid`, `hx`, `hy` | the flat sheet draws itself (0 to 1), grid on or off, half its width and depth |
| `sheet2`, `h2` | a second level and its height |
| `sq`, `eye`, `qx`, `qy`, `qz`, `qs` | the square, his eye, his place, height off the page and size |
| `sph`, `sphO`, `sx`, `sy`, `sz`, `sr` | the sphere draws itself, its opacity, place, height and radius. The gold cut through the sheet is calculated |
| `sight`, `look` | dotted line from the square to the sphere; dotted line up that ends in a cross |
| `panel`, `line`, `px`, `py` | the "What the square sees" box, its line (length calculated) and its corner |
| `world`, `lift`, `cone`, `lit` | the other shapes on the sheet, dotted lines under the lifted square, his view, everything turning gold |
| `cube`, `cs`, `cz` | the cube, its size and its height above the sheet |
| `rays`, `psq`, `pray`, `pline`, `pray2`, `ppt` | cube to square to line to point, in that order |
| `beam`, `bx`, `b0`, `bh`, `bf`, `b1` | light coming down at x `bx`: starts at `b0`, enters the head at `bh`, leaves the floor at `bf`, stops at `b1` |

`texts`: `text`, `at`, `box` [x, y, width], `size`; `cls: "fact"` for the smaller line, `out` to remove it, `align`, `style`.

A `marks` card has `texts`, `layers` and `marks`: `at`, `dur`, `stagger`, `w` (line width), `gold`, and one entry per counted thing in `arrows` [x, y, dx, dy], `coils` [x, y, radius] or `paths` (SVG).

Another shape: add it to `assets/geo.js` with its own 0 to 1 value and a starting value in `GEO0` in `scripts/build.py`.
