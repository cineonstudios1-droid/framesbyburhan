"""Cameras, lenses, framing and every camera move. Plain Python: no Blender needed.

  python3 cine.py menu [cameras|lenses|moves|sizes|WORD]   look things up
  python3 cine.py shot --camera sony-fx3 --lens sony-gm --mm 35 --size MS --height 1.75
  python3 cine.py write-menu                               rebuild MENU.md

Directions are always the camera's own: "right" is the camera's right.
"""
import argparse, difflib, json, math, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
CAMERAS = json.loads((ROOT / "data/cameras.json").read_text())["cameras"]
LENSES = json.loads((ROOT / "data/lenses.json").read_text())["lenses"]

# Shot size = how much height the frame shows, as a multiple of the subject's height.
SIZES = {
    "EWS": (6.0, "Extreme wide: the place, subject tiny"),
    "WS": (2.4, "Wide: subject in their space"),
    "FS": (1.25, "Full: head to toe, or the whole product"),
    "MWS": (0.80, "Medium wide: knees up"),
    "MS": (0.55, "Medium: waist up"),
    "MCU": (0.38, "Medium close: chest up"),
    "CU": (0.24, "Close-up: the face, or one part"),
    "ECU": (0.10, "Extreme close-up: an eye, a texture"),
}
# Camera height, in degrees above (+) or below (-) the subject.
ANGLES = {"ground": -20, "low": -10, "eye": 0, "slight-high": 12, "high": 28, "bird": 55, "top": 89.5}
# Which side of the subject we see, in degrees round from its front.
VIEWS = {"front": 0, "three-quarter-right": 35, "side-right": 90, "back-right": 145, "back": 180,
         "back-left": -145, "side-left": -90, "three-quarter-left": -35}


def _smooth(t): return t * t * t * (t * (6 * t - 15) + 10)
def _snap(t): return t**4 / (t**4 + (1 - t)**4)
def _glide(t, r=0.18):
    """Constant speed with soft ends, the way a good gimbal move feels."""
    v = 1 / (1 - r)
    if t < r: return v * t * t / (2 * r)
    if t > 1 - r: return 1 - v * (1 - t) ** 2 / (2 * r)
    return v * (t - r / 2)


EASES = {"linear": lambda t: t, "smooth": _smooth, "glide": _glide, "snap": _snap,
         "in": lambda t: t**3, "out": lambda t: 1 - (1 - t) ** 3}

MOVES = {}


def move(name, group, does, use, ease="glide", secs=3, aka="", tracks=False):
    def add(fn):
        MOVES[name] = dict(fn=fn, group=group, does=does, use=use, ease=ease, secs=secs, aka=aka, tracks=tracks)
        return fn
    return add


# A move turns progress t (0..1, already eased) and strength a (1 = normal) into changes to the framed shot:
#   az, el     orbit round the subject, degrees      d            distance multiplier
#   slide,rise move camera AND aim (frame units)     cslide,crise move camera only, still aiming at subject
#   pan, tilt, roll  turn the camera, degrees        zoom         focal length multiplier
#   view, el_abs     fixed side / height             fwd          fly straight ahead, in shot distances
TURN, DOLLY, CRANE = "Locked off and turning", "Dolly and slider", "Rise and crane"
ORBIT, GIMBAL, FOLLOW = "Orbits", "Gimbal specials and reveals", "Following a subject"
ZOOM, DRONE = "Zooms and speed", "Drone and overhead"


def L(t, a, b): return a + (b - a) * t


def table(rows):
    for name, group, does, use, fn, kw in rows:
        move(name, group, does, use, **kw)(fn)


table([
 ("static", TURN, "Camera does not move.", "Let the action or the light do the work.", lambda t, a: {}, {"ease": "linear"}),
 ("pan-left", TURN, "Turns left and lands on the subject.", "Introduce something, link two things.", lambda t, a: {"pan": L(t, -28*a, 0)}, {}),
 ("pan-right", TURN, "Turns right and lands on the subject.", "Introduce something, link two things.", lambda t, a: {"pan": L(t, 28*a, 0)}, {}),
 ("tilt-up", TURN, "Looks up and lands on the subject.", "Show height, power, a full outfit.", lambda t, a: {"tilt": L(t, -22*a, 0)}, {}),
 ("tilt-down", TURN, "Looks down and lands on the subject.", "From sky or sign to the scene.", lambda t, a: {"tilt": L(t, 22*a, 0)}, {}),
 ("roll-left", TURN, "Leans over to the left.", "Unease, or energy in music videos.", lambda t, a: {"roll": -18*a*t}, {}),
 ("roll-right", TURN, "Leans over to the right.", "Unease, or energy in music videos.", lambda t, a: {"roll": 18*a*t}, {}),
 ("dutch", TURN, "Held at a slant with a slow creep in.", "Tension, villains, chaos.", lambda t, a: {"roll": 14*a, "d": L(t, 1.08, 1)}, {"aka": "Dutch angle, canted"}),
 ("whip-pan-left", TURN, "Very fast blurred turn left onto the subject.", "Hidden cut between two shots.", lambda t, a: {"pan": L(t, -95*a, 0)}, {"ease": "out", "secs": 1}),
 ("whip-pan-right", TURN, "Very fast blurred turn right onto the subject.", "Hidden cut between two shots.", lambda t, a: {"pan": L(t, 95*a, 0)}, {"ease": "out", "secs": 1}),
 ("whip-tilt-down", TURN, "Very fast drop from the sky onto the subject.", "Hidden cut, jump to a new place.", lambda t, a: {"tilt": L(t, 80*a, 0)}, {"ease": "out", "secs": 1}),

 ("push-in", DOLLY, "Moves closer.", "Build importance or emotion. The most useful move.", lambda t, a: {"d": L(t, 1+.6*a, 1)}, {"aka": "dolly in"}),
 ("pull-out", DOLLY, "Moves away.", "Reveal the space, end a scene.", lambda t, a: {"d": L(t, 1, 1+.8*a)}, {"aka": "dolly out"}),
 ("creep-in", DOLLY, "Barely moves closer.", "Quiet tension, interviews, products.", lambda t, a: {"d": L(t, 1+.14*a, 1)}, {"ease": "linear", "secs": 4}),
 ("creep-out", DOLLY, "Barely moves away.", "Loneliness, calm endings.", lambda t, a: {"d": L(t, 1, 1+.14*a)}, {"ease": "linear", "secs": 4}),
 ("truck-left", DOLLY, "Slides left, looking straight ahead.", "Pass along a row, a wall, a product line.", lambda t, a: {"slide": L(t, .32*a, -.32*a)}, {"aka": "crab, strafe"}),
 ("truck-right", DOLLY, "Slides right, looking straight ahead.", "Pass along a row, a wall, a product line.", lambda t, a: {"slide": L(t, -.32*a, .32*a)}, {"aka": "crab, strafe"}),
 ("parallax-left", DOLLY, "Slides left but keeps looking at the subject.", "The background slides past. Instant depth.", lambda t, a: {"cslide": L(t, .5*a, -.5*a)}, {}),
 ("parallax-right", DOLLY, "Slides right but keeps looking at the subject.", "The background slides past. Instant depth.", lambda t, a: {"cslide": L(t, -.5*a, .5*a)}, {}),
 ("push-parallax", DOLLY, "Slides and moves in together, on a diagonal.", "A richer push-in for products and portraits.", lambda t, a: {"d": L(t, 1+.5*a, 1), "cslide": L(t, -.55*a, .1)}, {}),

 ("pedestal-up", CRANE, "Whole camera rises, looking straight ahead.", "Travel up a body, bottle or building.", lambda t, a: {"rise": L(t, -.35*a, .1*a)}, {"aka": "boom up"}),
 ("pedestal-down", CRANE, "Whole camera lowers, looking straight ahead.", "Settle into a scene.", lambda t, a: {"rise": L(t, .35*a, -.05*a)}, {"aka": "boom down"}),
 ("crane-up", CRANE, "Rises and backs off, looking down at the subject.", "Endings, scale, 'the bigger picture'.", lambda t, a: {"el": 38*a*t, "d": L(t, 1, 1+.7*a)}, {"secs": 4, "aka": "jib up"}),
 ("crane-down", CRANE, "Comes down from high to the subject.", "Openings. From the world to one person.", lambda t, a: {"el": L(t, 38*a, 0), "d": L(t, 1+.7*a, 1)}, {"secs": 4, "aka": "jib down"}),
 ("jib-over", CRANE, "Rises over something in front and pushes in.", "Come over a wall, table or crowd.", lambda t, a: {"el": L(t, -6*a, 20*a), "d": L(t, 1.7, 1)}, {"secs": 4}),
 ("skyfall", CRANE, "Drops fast from high above to the subject's level.", "Dramatic arrival.", lambda t, a: {"el": L(t, 72*a, 0), "d": L(t, 1+1.2*a, 1)}, {"ease": "out"}),

 ("arc-left", ORBIT, "Short curve to the left round the subject.", "Conversation, portraits, product shape.", lambda t, a: {"az": L(t, 20*a, -20*a)}, {}),
 ("arc-right", ORBIT, "Short curve to the right round the subject.", "Conversation, portraits, product shape.", lambda t, a: {"az": L(t, -20*a, 20*a)}, {}),
 ("orbit-left", ORBIT, "Quarter circle to the left.", "Hero moment, show all sides.", lambda t, a: {"az": L(t, 45*a, -45*a)}, {}),
 ("orbit-right", ORBIT, "Quarter circle to the right.", "Hero moment, show all sides.", lambda t, a: {"az": L(t, -45*a, 45*a)}, {}),
 ("half-orbit", ORBIT, "Half circle, one side to the other.", "Turning point, face-off.", lambda t, a: {"az": L(t, -90*a, 90*a)}, {"secs": 4}),
 ("full-orbit", ORBIT, "Full circle.", "Product turntable, epic hero shot, loops.", lambda t, a: {"az": 360*t}, {"ease": "linear", "secs": 6, "aka": "360"}),
 ("arc-push-in", ORBIT, "Curves round while moving closer.", "The modern product-ad move.", lambda t, a: {"az": L(t, -40*a, 0), "d": L(t, 1+.7*a, 1)}, {}),
 ("arc-pull-out", ORBIT, "Curves round while moving away.", "Detail to full product.", lambda t, a: {"az": L(t, 0, 40*a), "d": L(t, 1, 1+.9*a)}, {}),
 ("spiral-up", ORBIT, "Circles while rising.", "Towers, bottles, triumph.", lambda t, a: {"az": L(t, -90*a, 90*a), "el": L(t, -8*a, 35*a), "d": L(t, 1, 1.35)}, {"secs": 4}),
 ("spiral-down", ORBIT, "Circles while coming down.", "Land on a detail.", lambda t, a: {"az": L(t, -90*a, 60*a), "el": L(t, 45*a, 0), "d": L(t, 1.5, 1)}, {"secs": 4}),

 ("low-glide", GIMBAL, "Skims just above the ground, moving in.", "Shoes, cars, speed, power.", lambda t, a: {"el_abs": -14, "d": L(t, 1+1.1*a, 1)}, {"aka": "underslung, briefcase, mouse-eye"}),
 ("corkscrew-in", GIMBAL, "Spins a full turn while moving in.", "Dreams, drops in the music, transitions.", lambda t, a: {"roll": L(t, 360*a, 0), "d": L(t, 2, 1)}, {"aka": "barrel roll in"}),
 ("corkscrew-out", GIMBAL, "Spins a full turn while moving away.", "Leave a dream, transitions.", lambda t, a: {"roll": 360*a*t, "d": L(t, 1, 2)}, {"aka": "barrel roll out"}),
 ("inverted-roll", GIMBAL, "Starts upside down and turns upright.", "World turned over, music videos.", lambda t, a: {"roll": L(t, 180, 0), "d": L(t, 1.25, 1)}, {}),
 ("slide-reveal-left", GIMBAL, "Slides left until the subject comes into frame.", "Start behind a wall, pillar or shoulder.", lambda t, a: {"slide": L(t, .95*a, 0)}, {}),
 ("slide-reveal-right", GIMBAL, "Slides right until the subject comes into frame.", "Start behind a wall, pillar or shoulder.", lambda t, a: {"slide": L(t, -.95*a, 0)}, {}),
 ("rise-reveal", GIMBAL, "Rises from below until the subject appears.", "Over a table edge, hill or counter.", lambda t, a: {"rise": L(t, -.95*a, 0)}, {"aka": "pedestal reveal"}),
 ("tilt-reveal", GIMBAL, "Moves forward looking down, then looks up at the subject.", "Path to a building or a person.", lambda t, a: {"tilt": L(_smooth(t), -42*a, 0), "d": L(t, 1.7, 1)}, {"aka": "look-up push-in"}),
 ("fly-through", GIMBAL, "Flies straight ahead past the target point.", "Through doors, windows, rings, a lens.", lambda t, a: {"fwd": 1.7*a*t}, {}),
 ("fly-by-left", GIMBAL, "Flies forward passing the subject on its left.", "Near miss. Speed and scale.", lambda t, a: {"cslide": -.55, "d": L(t, 1.5, .55), "az": -45*a*t}, {}),
 ("fly-by-right", GIMBAL, "Flies forward passing the subject on its right.", "Near miss. Speed and scale.", lambda t, a: {"cslide": .55, "d": L(t, 1.5, .55), "az": 45*a*t}, {}),
 ("handheld", GIMBAL, "Held by a person, breathing and swaying.", "Real, urgent, documentary.", lambda t, a: {"shake": 1*a}, {"ease": "linear"}),
 ("pov-walk", GIMBAL, "Walks forward with footstep bounce.", "See through someone's eyes.", lambda t, a: {"fwd": .55*t, "bob": a, "shake": .5*a}, {"ease": "linear"}),

 ("follow", FOLLOW, "Stays behind the moving subject.", "Walk with them into the scene.", lambda t, a: {"view": 180}, {"ease": "linear", "tracks": True}),
 ("lead", FOLLOW, "Backs away in front of the moving subject.", "See the face while they walk.", lambda t, a: {"view": 0}, {"ease": "linear", "tracks": True}),
 ("side-track-left", FOLLOW, "Travels beside the subject, on its left side.", "Walking, running, cars.", lambda t, a: {"view": 90}, {"ease": "linear", "tracks": True, "aka": "parallel tracking"}),
 ("side-track-right", FOLLOW, "Travels beside the subject, on its right side.", "Walking, running, cars.", lambda t, a: {"view": -90}, {"ease": "linear", "tracks": True, "aka": "parallel tracking"}),
 ("follow-low", FOLLOW, "Follows close to the ground.", "Feet, wheels, footsteps, suspense.", lambda t, a: {"view": 180, "el_abs": -12}, {"ease": "linear", "tracks": True}),
 ("overtake", FOLLOW, "Starts behind and swings round to the front.", "From mystery to face reveal.", lambda t, a: {"view": L(t, 180, 0)}, {"tracks": True, "secs": 4}),
 ("overhead-track", FOLLOW, "Travels directly above the subject.", "Patterns, roads, crowds.", lambda t, a: {"el_abs": 89.5, "d": 1.4}, {"ease": "linear", "tracks": True}),
 ("snorricam", FOLLOW, "Camera fixed to the subject's body, facing them.", "Panic, drunk, disoriented.", lambda t, a: {"view": 0, "shake": .8*a, "roll": 6*a*math.sin(t*9)}, {"ease": "linear", "tracks": True}),

 ("zoom-in", ZOOM, "Lens zooms in, camera stays still.", "1970s feel, surveillance, slow dread.", lambda t, a: {"zoom": L(t, 1/(1+.8*a), 1)}, {}),
 ("zoom-out", ZOOM, "Lens zooms out, camera stays still.", "Reveal the surroundings, retro feel.", lambda t, a: {"zoom": L(t, 1, 1/(1+.8*a))}, {}),
 ("crash-zoom-in", ZOOM, "Very fast zoom in.", "Comedy, shock, action beats.", lambda t, a: {"zoom": L(t, 1/(1+2.2*a), 1)}, {"ease": "snap", "secs": 1.5}),
 ("crash-zoom-out", ZOOM, "Very fast zoom out.", "Shock, sudden context.", lambda t, a: {"zoom": L(t, 1, 1/(1+2.2*a))}, {"ease": "snap", "secs": 1.5}),
 ("dolly-zoom-in", ZOOM, "Moves in while zooming out. Subject stays the same size, background stretches away.", "Realisation, vertigo.", lambda t, a: {"d": L(t, 1, 1/(1+1.4*a)), "zoom": L(t, 1, 1/(1+1.4*a))}, {"aka": "Vertigo, Hitchcock, zolly"}),
 ("dolly-zoom-out", ZOOM, "Moves back while zooming in. Background closes in.", "Trapped, pressure.", lambda t, a: {"d": L(t, 1, 1+1.4*a), "zoom": L(t, 1, 1+1.4*a)}, {"aka": "Vertigo, Hitchcock, zolly"}),
 ("snap-push", ZOOM, "Hangs back, then shoots in and stops dead.", "Beat drops, robot-arm product ads.", lambda t, a: {"d": L(t, 1+1.8*a, 1)}, {"ease": "snap", "secs": 1.5, "aka": "bolt push"}),
 ("bolt-arc", ZOOM, "Fast robot-arm sweep round and in, then stops dead.", "Food, drinks, sneakers, tech ads.", lambda t, a: {"az": L(t, -95*a, 0), "el": L(t, 30*a, 0), "d": L(t, 1.7, 1)}, {"ease": "snap", "secs": 1.5, "aka": "robot arm"}),

 ("dronie", DRONE, "Backs up and away from the subject.", "Travel, endings, 'look where we are'.", lambda t, a: {"d": L(t, 1, 1+3.5*a), "el": 24*a*t}, {"secs": 4}),
 ("rocket", DRONE, "Shoots straight up, looking down.", "Scale, patterns, exits.", lambda t, a: {"el_abs": 89.5, "d": L(t, 1, 1+3.5*a)}, {"secs": 4}),
 ("helix", DRONE, "Spirals up and away from the subject.", "Landmarks, weddings, finales.", lambda t, a: {"az": 270*a*t, "el": L(t, 8, 38*a), "d": L(t, 1, 1+2*a)}, {"secs": 5}),
 ("boomerang", DRONE, "Flies an oval round the subject and comes back.", "One-take landscape shot, loops.", lambda t, a: {"az": 360*t, "el": 22*a*math.sin(math.pi*t), "d": 1+1.1*a*math.sin(math.pi*t)}, {"secs": 6, "ease": "smooth"}),
 ("fly-over", DRONE, "Flies toward the subject and over it, ending straight down.", "Cities, coastlines, venues.", lambda t, a: {"el_abs": L(t, 14, 89.5), "d": L(t, 2.4, 1.2)}, {"secs": 4}),
 ("top-down", DRONE, "Straight down, slowly drifting.", "Food, desks, crowds, graphic frames.", lambda t, a: {"el_abs": 89.5, "slide": L(t, -.08*a, .08*a)}, {"aka": "God's eye, flat lay"}),
 ("top-spin", DRONE, "Straight down while turning.", "Dance, product circles, hypnotic loops.", lambda t, a: {"el_abs": 89.5, "roll": 90*a*t}, {}),
 ("vortex", DRONE, "Spins while rising straight up.", "Exits, dizzy moments, transitions.", lambda t, a: {"el_abs": 89.5, "roll": 200*a*t, "d": L(t, 1, 1+2.5*a)}, {"secs": 4}),
 ("descend", DRONE, "Drops straight down toward the subject.", "Land on a detail from above.", lambda t, a: {"el_abs": 89.5, "d": L(t, 1+2.5*a, 1)}, {"secs": 4}),
])


# ---------------------------------------------------------------- framing maths
class ShotError(ValueError):
    pass


def pick(kind, name, options):
    if name in options:
        return options[name]
    near = difflib.get_close_matches(str(name), options, n=3, cutoff=0.4)
    raise ShotError(f"Unknown {kind} '{name}'." + (f" Did you mean: {', '.join(near)}?" if near else ""))


def resolve(shot, height, aspect=16/9):
    """Turn named choices into real numbers: where the camera stands and what is sharp."""
    cam = pick("camera", shot.get("camera", "arri-alexa-35"), CAMERAS)
    lens = pick("lens", shot.get("lens", "arri-signature"), LENSES)
    mv = pick("move", shot.get("move", "push-in"), MOVES)
    mm = float(shot.get("mm", min(lens["mm"], key=lambda f: abs(f - 40))))
    stop = float(shot.get("stop", lens["t"]))
    size = shot.get("size", "MS")
    frame_h = float(shot["frame"]) if "frame" in shot else pick("shot size", size, SIZES)[0] * height
    angle, view = shot.get("angle", "eye"), shot.get("view", "front")
    el = float(angle) if isinstance(angle, (int, float)) else pick("angle", angle, ANGLES)
    az = float(view) if isinstance(view, (int, float)) else pick("view", view, VIEWS)
    ease = shot.get("ease", mv["ease"])
    pick("ease", ease, EASES)

    sq, sw, sh = lens["squeeze"], cam["w"], cam["h"]
    if aspect < 1 and sq == 1: sw, sh = sh, sw  # vertical video: the camera is turned on its side, as on a real shoot
    wide = sw * sq
    used_w, used_h = (sh * aspect, sh) if wide / sh > aspect else (wide, wide / aspect)
    dist = frame_h * mm / used_h
    f, coc = mm / 1000, math.hypot(cam["w"], cam["h"]) / 1500 / 1000
    hyper = f * f / (stop * coc) + f
    near = dist * (hyper - f) / (hyper + dist - 2 * f)
    far = dist * (hyper - f) / (hyper - dist) if dist < hyper else math.inf
    warn = []
    if mm not in lens["mm"]:
        warn.append(f"{lens['name']} has no {mm:g}mm. It comes in {', '.join(f'{m:g}' for m in lens['mm'])}.")
    if stop < lens["t"] - 1e-6:
        warn.append(f"{lens['name']} only opens to T{lens['t']}, not T{stop:g}.")
    if dist < lens["close"]:
        warn.append(f"Camera would be {dist*100:.0f}cm away, but this lens focuses from {lens['close']*100:.0f}cm. "
                    "Use a longer lens, a wider shot size, or macro-100 / probe-24.")
    if mv["tracks"] and not shot.get("travels"):
        warn.append(f"'{shot.get('move')}' follows a moving subject. Set \"travels\": true and animate the subject.")
    return dict(cam=cam, lens=lens, move=mv, mm=mm, stop=stop, el=el, az=az, ease=ease, frame_h=frame_h,
                frame_w=frame_h * aspect, dist=dist, sensor_w=used_w, squeeze=sq, near=near, far=far,
                fov=2 * math.degrees(math.atan(used_w / 2 / mm)), ff=mm * (36 if aspect >= 1 or sq > 1 else 24) / used_w, warn=warn,
                amount=float(shot.get("amount", 1)), shake=float(shot.get("shake", 0)))


def _add(a, b, k=1): return tuple(x + k * y for x, y in zip(a, b))
def _dot(a, b): return sum(x * y for x, y in zip(a, b))
def _cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def _unit(a):
    n = math.sqrt(_dot(a, a)) or 1e-9
    return tuple(x / n for x in a)
def _turn(v, axis, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return _add(_add(tuple(x * c for x in v), _cross(axis, v), s), axis, _dot(axis, v) * (1 - c))
def _noise(s, seed):
    return sum(math.sin(s * f * 6.283 + seed * k) * w for f, w, k in ((.35, .55, 1.7), (.83, .3, 3.1), (1.9, .15, 5.3)))


def pose(r, t, target, front=0, seconds=3.0, reverse=False):
    """Camera at progress t (0..1). front = degrees the subject is turned from facing -Y.
    Returns position, the right/up/back axes, focal length, and the point it aims at."""
    e = EASES[r["ease"]](min(1, max(0, 1 - t if reverse else t)))
    s = r["move"]["fn"](e, r["amount"])
    g = s.get
    az = math.radians(front + (g("view") if "view" in s else r["az"]) + g("az", 0))
    el = math.radians(max(-89.5, min(89.5, g("el_abs", r["el"]) + g("el", 0))))
    out = (math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))
    side = (math.cos(az), math.sin(az), 0.0)
    # On a top-down shot, "up" in the frame is away from the camera's side, not the sky.
    top = abs(math.sin(el)) > .98
    lift = (-math.sin(az), math.cos(az), 0.0) if top else (0, 0, 1)
    aim = _add(_add(target, side, g("slide", 0) * r["frame_w"]), lift, g("rise", 0) * r["frame_h"])
    pos = _add(aim, out, r["dist"] * g("d", 1))
    pos = _add(_add(pos, side, g("cslide", 0) * r["frame_w"]), lift, g("crise", 0) * r["frame_h"])
    fwd = _unit(_add(aim, pos, -1))
    right = _cross(fwd, (0, 0, 1))
    right = _unit(right) if _dot(right, right) > 1e-3 else side
    pos = _add(pos, fwd, r["dist"] * g("fwd", 0))
    up = _cross(right, fwd)

    sec, k = t * seconds, r["shake"] + g("shake", 0)
    vfov = math.degrees(2 * math.atan(r["frame_h"] / 2 / r["dist"]))
    pan = g("pan", 0) + k * vfov * .035 * _noise(sec, 1)
    tilt = g("tilt", 0) + k * vfov * .035 * _noise(sec, 2)
    roll = g("roll", 0) + k * .8 * _noise(sec, 3)
    pos = _add(_add(pos, right, k * .012 * r["frame_h"] * _noise(sec, 4)), up, k * .012 * r["frame_h"] * _noise(sec, 5))
    if g("bob"):
        pos = _add(pos, (0, 0, 1), g("bob") * .02 * r["frame_h"] * abs(math.sin(sec * 5.6)))
    if pan:
        axis = up if top else (0, 0, 1)
        fwd, right, up = (_turn(v, axis, pan) for v in (fwd, right, up))
    if tilt:
        fwd, up = _turn(fwd, right, tilt), _turn(up, right, tilt)
    if roll:
        right, up = _turn(right, fwd, roll), _turn(up, fwd, roll)
    return dict(pos=pos, right=right, up=up, back=tuple(-x for x in fwd), mm=r["mm"] * g("zoom", 1), aim=aim)


# ---------------------------------------------------------------- menu
def menu_text():
    out = ["# The menu: every camera, lens and move", "",
           "Pick by the short name in `code`. Made by `scripts/cine.py write-menu`; edit the data, not this file.", ""]
    def tables(title, items, head, row):
        out.extend([f"## {title}", ""])
        for grp in dict.fromkeys(v["group"] for v in items.values()):
            out.extend([f"### {grp}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)])
            out.extend("| " + " | ".join(row(k, v)) + " |" for k, v in items.items() if v["group"] == grp)
            out.append("")
    tables(f"Camera moves ({len(MOVES)})", MOVES, ["Move", "What it does", "Good for"],
           lambda k, v: [f"`{k}`" + (f" ({v['aka']})" if v["aka"] else ""), v["does"], v["use"]])
    tables(f"Cameras ({len(CAMERAS)})", CAMERAS, ["Name", "Camera", "Sensor", "Feel"],
           lambda k, v: [f"`{k}`", v["name"], f"{v['w']:.1f} x {v['h']:.1f} mm" + ("" if v["checked"] else " *"), v["feel"]])
    out.extend(["\\* Widely quoted or nominal size, not confirmed against a spec sheet.", ""])
    tables(f"Lenses ({len(LENSES)})", LENSES, ["Name", "Lens", "Focal lengths (mm)", "Widest stop", "Feel"],
           lambda k, v: [f"`{k}`", v["name"], ", ".join(f"{m:g}" for m in v["mm"]), f"T{v['t']:g}", v["feel"]])
    out.extend(["## Shot sizes", "", "| Size | What you see |", "|---|---|"])
    out.extend(f"| `{k}` | {v[1]} |" for k, v in SIZES.items())
    out.extend(["", "## Camera height", "", ", ".join(f"`{k}`" for k in ANGLES) + ", or any number of degrees.",
                "", "## Side of the subject", "", ", ".join(f"`{k}`" for k in VIEWS) + ", or any number of degrees.",
                "", "## Speed feel", "", ", ".join(f"`{k}`" for k in EASES) + ". Each move already has a sensible one.", ""])
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    m = s.add_parser("menu"); m.add_argument("what", nargs="?", default="")
    s.add_parser("write-menu")
    q = s.add_parser("shot")
    for k in ("camera", "lens", "size", "move"): q.add_argument("--" + k)
    for k, d in (("mm", None), ("stop", None), ("height", 1.75), ("aspect", 16/9)): q.add_argument("--" + k, type=float, default=d)
    a = p.parse_args()
    if a.cmd == "write-menu":
        (ROOT / "MENU.md").write_text(menu_text()); print("Wrote", ROOT / "MENU.md")
    elif a.cmd == "menu":
        w = a.what.lower()
        for title, items in (("moves", MOVES), ("cameras", CAMERAS), ("lenses", LENSES)):
            for k, v in items.items():
                line = f"{k:22} {v.get('does') or v['name'] + '. ' + v['feel']}" + (f"  [{v['use']}]" if "use" in v else "")
                if w in ("", title) or w in (line + v.get("aka", "")).lower(): print(line)
        if w in ("", "sizes"): print("\n".join(f"{k:22} {v[1]}" for k, v in SIZES.items()))
    else:
        try:
            r = resolve({k: v for k, v in vars(a).items() if v is not None and k in ("camera", "lens", "size", "move", "mm", "stop")}, a.height, a.aspect)
        except ShotError as err:
            raise SystemExit(str(err))
        print(f"{r['cam']['name']} + {r['lens']['name']} {r['mm']:g}mm at T{r['stop']:g}")
        print(f"Stand {r['dist']:.2f}m away. View is {r['fov']:.0f} degrees wide, like {r['ff']:.0f}mm on full frame.")
        print(f"Sharp from {r['near']:.2f}m to " + ("infinity." if r["far"] == math.inf else f"{r['far']:.2f}m."))
        for w in r["warn"]: print("Note:", w)


if __name__ == "__main__":
    main()
