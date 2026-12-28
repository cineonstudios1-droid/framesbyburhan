---
name: reference-study
description: Use when the user sends or mentions a reference video, ad, reel, film clip, screenshot or link and wants something similar, asks how it was made, wants its shots, camera moves, lighting, colours or pacing broken down, or says "like this one".
---

# Reference study

Work out why the reference works, then use its method, not its content.

## 1. Get the material

- **A video file is best.** The user uploads it in the chat; find its path and use the whole file.
- **Pictures:** ask for the opening, the main moment and the ending if only one came.
- **A link:** try once to open it. Most video sites don't let this environment download the clip. Then ask for the file or three screenshots, and say why.

Never describe a video you haven't seen.

## 2. Break it into shots

```
python3 scripts/study.py VIDEO --out study
```

Look at `study/shots.jpg` (every shot: start, middle, end, colours) and the printed list. The measured movement tells you how the **picture** travels. It cannot tell a zoom from a push, or an orbit from a slide, so decide that by eye: if near things move more than far things, the camera really moved. If the subject moves, the numbers describe the subject. If cuts are missed, use `--cut 0.2`; if one shot is split, `--cut 0.4`.

## 3. Write the breakdown

For each shot: size, side and angle, likely lens, move (a name from `cinematography`), light (a name from `photography`), what happens, length. Mark guesses as guesses.

Then the part that matters, in five lines:

```
Idea:      what impossible or beautiful thing happens
Hook:      what the first second does
Rhythm:    average shot length, where it speeds up, where it holds
World:     two colours and an accent, main material, kind of light
Signature: the one trick people remember
```

## 4. Make it theirs

Keep the rhythm, light, camera language and structure. Change the subject, story, set, colours and words to the user's own. Don't copy logos, characters, music or a shot-for-shot sequence from someone else's film; if the user asks for that, say so and offer the version above.

Put the breakdown in the film's `notes.md`, then go on to `creative-direction`. Tell the user what can be matched here and what can't: crowds, realistic people, large water and cloth simulations need ready-made models or a simpler version.
