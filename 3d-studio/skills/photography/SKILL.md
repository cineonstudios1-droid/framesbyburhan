---
name: photography
description: Use when choosing or fixing light, colour, exposure, mood, reflections, backdrop or composition for a 3D render or a photo, picking a lighting setup or colour grade, or when an image looks flat, dark, burnt out, plastic, dull or unprofessional.
---

# Photography

Light decides the mood; reflections decide whether it looks real. Set them before touching the materials.

## Pick a lighting setup

Put the name in `film.json` as `"light"`. Full numbers: `data/lights.json`.

| Mood | Setups |
|---|---|
| Clean and commercial | `softbox-key`, `three-point`, `high-key`, `overcast` |
| Dark and premium | `dark-rim`, `top-light`, `strip-tunnel`, `silhouette` |
| Faces and beauty | `clamshell`, `rembrandt`, `split`, `window` |
| Places and time of day | `golden-hour`, `blue-hour`, `moonlight`, `window` |
| Music and night | `neon`, `split`, `silhouette` |

- `"light_level": 1.3` is brighter, `0.7` darker.
- `"light_spin": 40` moves the lights 40 degrees round the subject during the shot. Highlights slide across the surface; this makes still products feel alive.
- `python3 ../blender-3d/scripts/film.py looks FILM.json 3` shows shot 3 under every setup. Use it when unsure.

## Light by material

| Material | What it needs |
|---|---|
| Black, matte | Rim light from behind on both sides, or it vanishes |
| Metal, chrome | Long soft strips to reflect. It shows the room, not its own colour |
| Glass, liquid | Light from behind and the sides, dark background, bright edges |
| Coated lens, screen | A softbox where the glass can reflect it, slightly off to one side |
| Skin, food | One big soft light, warm, with gentle fill |
| Fabric, stone, leather | Light skimming from the side to show the texture |

Extra lamps for one shot go in `act()` in `scene.py`: `k.lamp(name, position, aim, width, height, level, colour)`. Small lamp, hard shadow. Big lamp, soft shadow. Level 1 is correct exposure.

## Pick a colour grade

One per film, as `"look"`: `clean`, `teal-orange`, `cool-tech`, `warm-film`, `vintage-fade`, `bleach`, `noir`, `pastel`, `neon-night`. Overall brightness is `"exposure"` (0.5 is half a stop brighter).

## Compose the frame

- One subject, one place the eye lands first: the brightest, sharpest or most colourful spot.
- Centre for products and symmetry. Off to one side, with space in the direction it faces or moves, for people and vehicles.
- Three layers give depth: something soft in front, the subject, something behind.
- Leave empty space where the title will go.
- For 9:16, keep faces and text out of the top 12% and bottom 20%; app buttons cover them.

## Fix it

| Problem | Do this |
|---|---|
| Flat, plastic | Remove front light, add rim. Roughness lower. Something to reflect |
| Subject lost in the background | Rim light, or a brighter backdrop behind the dark side |
| Burnt white patches | Lower that lamp, or make it larger and further away |
| Too dark overall | `exposure` +0.5 first, then `light_level` |
| Harsh light bars on the floor | Floor to `"matte"`, or lower the rim lamps |
| Looks like a game | Smaller stop number for softer background, `light_spin`, fewer colours |
