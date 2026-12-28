---
name: blender-3d
description: Use when building, animating, lighting or rendering anything in Blender or with bpy, making 3D models, products, logos or titles in code, importing .glb .fbx .obj .stl .blend files, or when a render is slow, black, noisy, cropped or missing parts. Runs in the cloud with no Blender install or graphics card.
---

# Blender 3D

`scripts/film.py` turns a shot list and a scene file into a video. It installs Blender itself the first time (about 1 GB). It uses the processor only, so no graphics card or screen is needed.

```
python3 scripts/film.py check  film.json     reads the shots back, warns about impossible ones
python3 scripts/film.py sheet  film.json     start, middle, end of each shot on one picture
python3 scripts/film.py draft  film.json     small rough video, for timing
python3 scripts/film.py render film.json     the finished MP4
python3 scripts/film.py looks  film.json 3   shot 3 under every lighting setup
python3 scripts/film.py reel   orbit         sample clips of camera moves
```

Always go check, sheet, draft, render. **Open the sheet and look at every frame before the draft.** Add `--shots 2,4` to redo only those. Run `render` in the background: allow 5 to 20 seconds a frame at 720p. It restarts where it stopped, and only shots that changed are rendered again.

A complete working film is in `examples/camera-film/`. Copy its shape.

## film.json

```json
{"title": "My film", "scene": "scene.py", "aspect": "9:16", "res": 720, "fps": 24, "look": "cool-tech",
 "exposure": 0.3, "fade_in": 0.4, "fade_out": 0.6, "music": "song.mp3",
 "titles": [{"text": "OUT NOW", "start": 9, "end": 12, "y": 0.8, "size": 0.06}],
 "defaults": {"camera": "arri-alexa-35", "lens": "zeiss-supreme", "light": "dark-rim"},
 "shots": [{"name": "hook", "seconds": 1.5, "mm": 85, "size": "CU", "move": "snap-push"}]}
```

Aspects: `16:9 9:16 1:1 4:5 2.39:1`. `res` is the short side: 720 to finish, 1080 takes about twice as long. Shot settings: `cinematography`. Lights and looks: `photography`.

## scene.py

```python
def build(k):                                   # runs once per shot, on an empty world
    k.studio("#101820", floor="gloss", size=.3) # size = how tall the subject is
    k.lathe("bottle", [(0,0),(.04,0),(.042,.01),(.042,.16),(.015,.19),(.015,.22),(0,.22)], k.mat("glass", "#d8f0ff"), axis="z")
    return {"height": .22, "points": {"center": (0,0,.11), "cap": (0,0,.21)}}   # names that shots can look at

def act(k, shot):                               # movement, chosen by the shot's "action"
    import bpy
    if shot.get("action") == "turn":
        k.spin(bpy.data.objects["bottle"], turns=.25)
```

Real sizes in metres, Z up, the front faces -Y. `height` drives shot sizes and lights, so it must match the subject.

| To make | Use |
|---|---|
| Bottles, cups, lenses, wheels, vases | `k.lathe(name, [(radius, along), ...], mat, axis="z")` |
| Boxes, phones, furniture | `k.box(name, (x,y,z), mat, bevel=.1)` |
| Pipes, rings, gears | `k.tube(...)`, `teeth=(count, depth)` |
| Round things | `k.cylinder`, `k.sphere`, `k.capsule`, `k.glass_lens` |
| Cables, ribbons | `k.path_tube(name, points, radius, mat)` |
| 3D words, words round a barrel | `k.text`, `k.text_round` |
| Simple person, walking | `k.person(1.75)`, `k.walk(person)` with `"travels": true`, and return `"mover": person` |
| Someone else's model | `k.import_model("shoe.glb", height=.12)` |
| Anything else | `import bpy` and use Blender directly |

Finishes for `k.mat(finish, "#colour", rough=.3)`: matte plastic gloss rubber metal brushed chrome gold ceramic carpaint glass frosted coated-glass water skin wax fabric leather concrete wood glow.

Animate with `k.animate(object, "location", [(0, start), (1.2, end)], "out")`. Times are seconds from the start of the shot. Feel: `linear smooth in out snap back`. A function of seconds also works. Group parts with `k.group` and move the group.

## What makes it look real

- **No sharp edges.** Every box needs a bevel; real edges catch light.
- **Small true details:** screws, seams, printed numbers, slots. Ten small parts beat one perfect shape.
- **Darker than you think.** Black plastic is `#14171c`, not `#000000`. White paint is `#e8e8e8`.
- **Different roughness** on neighbouring parts.
- **Overlapping timing:** start parts 0.03 to 0.1s apart, not together.

## Fix it

| Problem | Cause |
|---|---|
| Subject missing or tiny | `height` or `points` don't match the model |
| Inside of glass is black | Nothing in there to see: add a lamp in `act()`, and use non-metal parts |
| Lamp seems to do nothing on metal | Its `visible_glossy` is off. Metal only shows reflections |
| Object doesn't move | It is parented; animate the group, or check `action` is spelled the same in the shot |
| Frames very slow | Many layers of glass fill the picture. Lower `samples` to 16, or show less glass |
| Speckles | Raise `samples` to 48 for that film |
| Old frames keep showing | Changes to a model file or picture aren't noticed: add `--fresh` |
