---
name: cinematography
description: Use when choosing a camera, lens, focal length, depth of field, shot size, angle or camera movement for a 3D film or a real shoot, including gimbal, drone, dolly, crane, orbit, dolly zoom, whip pan, reveal, handheld or tracking moves, or when a shot feels static, distorted, shaky or unmotivated.
---

# Cinematography

Every camera, lens and move has a short name. **The full list is [MENU.md](MENU.md).** Search it with `python3 scripts/cine.py menu WORD` (for example `menu orbit`, `menu product`, `menu anamorphic`).

The names are real: sensor size, focal length and stop work out where the camera stands, how the background stretches and how much is sharp.

## Choose in this order

1. **Move, from the feeling**

| The viewer should feel | Moves |
|---|---|
| Interest, importance | `push-in`, `creep-in`, `push-parallax` |
| "Look at this product" | `arc-push-in`, `orbit-right`, `bolt-arc`, `snap-push` |
| Power, speed | `low-glide`, `side-track-left`, `fly-by-right` |
| Surprise | `slide-reveal-left`, `rise-reveal`, `tilt-reveal`, `overtake` |
| Wonder, scale | `crane-up`, `helix`, `dronie`, `fly-over` |
| Fear, realisation | `dolly-zoom-in`, `dutch`, `snorricam` |
| Truth, urgency | `handheld`, `follow`, `pov-walk` |
| Calm, ending | `pull-out`, `creep-out`, `crane-up`, `static` |
| A hidden cut | `whip-pan-left` into `whip-pan-left`, `corkscrew-in` |

2. **Shot size:** EWS, WS, FS, MWS, MS, MCU, CU, ECU. For a product, set `"frame"` instead: the height the picture shows, in metres.
3. **Lens, from the space**

| Focal length on full frame | Effect |
|---|---|
| 14 to 24mm | Camera is very close. Big, bold, stretched. Rooms, speed, power |
| 28 to 40mm | Natural, you are there |
| 50 to 65mm | Honest shape. Products, portraits |
| 85 to 135mm | Flattering, soft background, calm |
| 150mm and up | Flat, stacked, watched from far away |

   Smaller sensors make the same lens tighter. `python3 scripts/cine.py shot --camera sony-fx3 --lens sony-gm --mm 85 --size CU` gives distance, view and what is sharp.

4. **Camera, from the character.** Same camera for the whole film, unless a shot is meant to feel different (phone, Super 8, drone).
5. **Stop, from the depth.** T1.4 to T2.8 isolates. T5.6 to T11 for products and macro, where even a deep stop is only millimetres sharp.
6. **Angle and side:** `ground low eye slight-high high bird top`, and `front three-quarter-left side-right back` and so on, or any number of degrees.

## Rules that keep it professional

- **One move per shot.** Two at most, and only as a named pair (`arc-push-in`, `spiral-up`).
- **Move for a reason:** to reveal, follow, or raise the feeling. Otherwise `static` or `creep-in`.
- **Neighbouring shots differ** in size, or in side by 30 degrees or more.
- **Keep direction:** something travelling right keeps travelling right in the next shot.
- **Big moves suit short time.** Slow, small moves look expensive. Set `"amount": 0.5` before slowing a move down.
- **Focus on purpose.** `"focus"` is what is sharp; add `"focus_to"` to pull focus during the shot.

## Shot, written down

```json
{"name": "low-hero", "seconds": 2.4, "camera": "red-v-raptor-8k-vv", "lens": "sigma-cine", "mm": 28, "stop": 4,
 "frame": 0.33, "view": -30, "angle": -4, "move": "arc-push-in", "look_at": "center", "focus": "glass"}
```

Also allowed: `amount` (strength, 1 is normal), `ease` (`linear smooth glide snap in out`), `reverse`, `shake` (0 to 1 adds hands to any move), `speed` (0.5 is slow motion), `join` (`dissolve fade-black fade-white whip-left zoom wipe` into this shot), `travels` (the subject moves and the camera goes along).

## Fix it

| Problem | Do this |
|---|---|
| "Camera would be 8cm away" | Longer lens, larger `frame`, or `macro-100` / `probe-24` |
| "Camera goes under the floor" | Raise `angle`, or a longer lens |
| Product looks bent | 50mm or longer |
| Move feels weak | A wider lens and something in the foreground; not more speed |
| Follow moves do nothing | The subject must move, and the shot needs `"travels": true` |

New move: add one line to the table in `scripts/cine.py`, then run `python3 scripts/cine.py write-menu` and `python3 scripts/test_cine.py`.
