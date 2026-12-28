---
name: film-master
description: Use when the user gives any direction for a 3D video, Blender film, product ad, animation, title sequence, reel or 3D scene, even a few words like "make a perfume ad" or "slower, more moody", sends a reference video or picture to match, or asks to change a film already in progress. The master skill; start here for all 3D film work.
---

# Film master

One idea in, one finished film out. This skill runs the others and keeps the notes.

## Every time the user gives a direction

1. **Note it.** Add it to `notes.md` in the film's folder before doing anything else: the date, their words, and what you will change because of it. Their newest direction wins over older ones and over any default in these skills.
2. **Run it.** Do the work now. A short idea is enough; choose the rest yourself and say what you chose.
3. **Show it.** Send a picture or a video, never only a description.

Ask a question only when two readings would lead to different films (a real product you have no picture of, a brand name you are unsure of). Ask one, with your pick.

## The order of work

| Step | Skill | Leaves behind |
|---|---|---|
| 1. Understand the reference, if there is one | `reference-study` | `shots.jpg`, shot breakdown |
| 2. Decide the idea, story and pace | `creative-direction` | `notes.md`: idea in one line, mood, shot list |
| 3. Choose camera, lens and move for each shot | `cinematography` | the shots in `film.json` |
| 4. Choose light and colour | `photography` | `light` and `look` in `film.json` |
| 5. Build the 3D world | `blender-3d` | `scene.py` |
| 6. Preview, fix, render | `blender-3d` | `sheet.jpg`, draft, final MP4 |

Read each skill when you reach its step. For a change to an existing film, go straight to the step it touches: "slower" is step 2 and 3, "warmer" is step 4, "make the bottle rounder" is step 5.

## Folder for each film

```
3d-films/<short-name>/
  notes.md      every direction the user gave, and the current plan
  film.json     the shot list
  scene.py      the 3D world
  render/       previews and the finished video (made by the tools)
```

Keep films out of folders that belong to a website or another project, unless the user asks.

`notes.md` looks like this:

```
# Perfume, "Night Garden"
Idea: a bottle wakes up as flowers open around it.
Made for: Instagram reel, 9:16, about 12 seconds
Mood: slow, dark, expensive

## Directions
- 2026-12-28 "perfume ad, dark, flowers" -> dark-rim light, violet and gold, 5 shots
- 2026-12-28 "slower" -> shots 2 and 4 are now 4s, orbit softened to arc

## Always
- Likes ice blue highlights. No text on screen until the end.
```

Put lasting taste ("I hate lens flares") under **Always**, and read it before starting the next film.

## Before showing the final film

- Look at `sheet.jpg` yourself, every frame. Fix anything black, cropped, floating, cut through or unreadable.
- Watch the draft as a strip of frames for the movement and the cuts.
- Match against `notes.md`: each direction is visible in the film.
- Tell the user what you made, what you chose for them, and one thing they could change next.

## What to promise

Strong at: products, titles, logos, abstract shapes, architecture, vehicles and simple stylised figures. For realistic people, animals, clothes or a specific real product, ask for a 3D model file (.glb, .fbx, .obj, .blend) and use `k.import_model`. Say this early instead of delivering a weak version.
