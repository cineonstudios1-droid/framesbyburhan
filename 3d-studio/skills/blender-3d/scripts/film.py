"""Shot list in, video out.

  python3 film.py check  FILM.json              read the shot list back, with warnings. Instant.
  python3 film.py sheet  FILM.json              start, middle and end of every shot on one picture. Fast.
  python3 film.py draft  FILM.json              small rough video, to judge timing and movement.
  python3 film.py render FILM.json              the finished video. Stops and restarts where it left off.
  python3 film.py reel   [WORD ...]             short sample of every camera move (or the ones that match)
  python3 film.py looks  FILM.json [SHOT]       one shot under every lighting setup

  Options: --shots 1,3   only those shots      --fresh   ignore frames already rendered
The first run installs Blender by itself (about 1 GB, one or two minutes).
"""
import hashlib, json, math, os, pathlib, shutil, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
VENV = pathlib.Path(os.environ.get("STUDIO_HOME", pathlib.Path.home() / ".cache/3d-studio")) / "blender"
BPY = "bpy==5.3.1"  # needs Python 3.13

if __name__ == "__main__" and pathlib.Path(sys.prefix).resolve() != VENV.resolve():
    py = VENV / "bin/python"
    if not (VENV / "ready").exists():
        print("Installing Blender (first run only)...", flush=True)
        VENV.parent.mkdir(parents=True, exist_ok=True)
        uv = shutil.which("uv")
        steps = ([[uv, "venv", "-q", "--clear", "--python", "3.13", str(VENV)], [uv, "pip", "install", "-q", "--python", str(py), BPY, "pillow"]] if uv else
                 [["python3.13", "-m", "venv", "--clear", str(VENV)], [str(py), "-m", "pip", "install", "-q", BPY, "pillow"]])
        for s in steps: subprocess.run(s, check=True)
        (VENV / "ready").touch()
    os.execv(py, [str(py), str(pathlib.Path(__file__).resolve()), *sys.argv[1:]])

sys.path[:0] = [str(HERE), str(SKILLS / "cinematography/scripts")]
import cine                                     # noqa: E402

LOOKS = json.loads((SKILLS / "photography/data/looks.json").read_text())["looks"]
FONT = HERE.parent / "fonts/Archivo-Medium.ttf"
MODES = {"sheet": dict(res=360, samples=16, step=0, blur=False), "draft": dict(res=270, samples=6, step=2, blur=False), "render": dict(blur=True, step=1)}
SHOT_KEYS = {"name", "seconds", "camera", "lens", "mm", "stop", "size", "frame", "angle", "view", "move", "amount", "ease", "reverse",
             "shake", "look_at", "focus", "focus_to", "light", "light_level", "light_spin", "travels", "join", "speed", "note", "action"}


# ---------------------------------------------------------------- the film file
def above_floor(q, target, z):
    """Lift a camera that dipped under the floor to height z and tilt it so it still points where it did."""
    from mathutils import Matrix, Vector
    old, new, aim = Vector(q["pos"]), Vector((q["pos"][0], q["pos"][1], z)), Vector(target)
    tilt = lambda p: math.atan2(aim.z - p.z, max(1e-6, math.hypot(aim.x - p.x, aim.y - p.y)))
    turn = Matrix.Rotation(tilt(new) - tilt(old), 3, Vector(q["right"]))
    return {**q, "pos": tuple(new), "up": tuple(turn @ Vector(q["up"])), "back": tuple(turn @ Vector(q["back"]))}


def load(path):
    path = pathlib.Path(path).resolve()
    film = json.loads(path.read_text())
    film["_dir"], film["_scene"] = path.parent, path.parent / film.get("scene", "scene.py")
    for i, s in enumerate(film["shots"]):
        film["shots"][i] = s = {**film.get("defaults", {}), **s}
        s.setdefault("name", f"shot{i+1}"); s.setdefault("seconds", cine.pick("move", s.get("move", "push-in"), cine.MOVES)["secs"])
        extra = set(s) - SHOT_KEYS
        if extra: raise SystemExit(f"Shot {i+1}: don't know {', '.join(sorted(extra))}. Allowed: {', '.join(sorted(SHOT_KEYS))}")
    cine.pick("look", film.get("look", "clean"), LOOKS)
    return film


def aspect(film):
    a, b = (float(x) for x in str(film.get("aspect", "16:9")).split(":"))
    return a / b


def pixels(film, res):
    a = aspect(film)
    w, h = (res*16/9, res*16/9/a) if a > 16/9 else (res*a, res) if a >= 1 else (res, res/a)
    return tuple(2 * round(x / 2) for x in (w, h))


# ---------------------------------------------------------------- Blender
def build(film, shot):
    """Fresh Blender scene for one shot. Returns the resolved shot, the kit and the scene's facts."""
    import importlib.util, bpy
    from kit import Kit
    bpy.ops.wm.read_factory_settings(use_empty=True)
    k = Kit(film.get("fps", 24), shot["seconds"], film["_dir"])
    spec = importlib.util.spec_from_file_location("scene_file", film["_scene"])
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    info = {"height": 1.0, "front": 0, "points": {}, **(mod.build(k) or {})}
    info["points"].setdefault("center", (0, 0, info["height"] / 2))
    if hasattr(mod, "act"): mod.act(k, shot)
    r = cine.resolve(shot, info["height"], aspect(film))

    def point(name):
        """A named point, an [x,y,z], or the name of any object (which may move)."""
        if not isinstance(name, str): return lambda: tuple(name)
        if name in info["points"]:
            p = info["points"][name]
            if shot.get("travels") and info.get("mover"):
                m = info["mover"]; home = tuple(info.get("mover_home", (0, 0, 0)))
                return lambda: tuple(a + b - c for a, b, c in zip(p, m.matrix_world.translation, home))
            return lambda: tuple(p)
        if name in bpy.data.objects: return lambda: tuple(bpy.data.objects[name].matrix_world.translation)
        raise cine.ShotError(f"No point or object called '{name}'. Points: {', '.join(info['points'])}")

    aim = point(shot.get("look_at", "center"))
    f0 = point(shot["focus"]) if "focus" in shot else None
    f1 = point(shot["focus_to"]) if "focus_to" in shot else None
    scene = bpy.context.scene
    cd = bpy.data.cameras.new("camera"); cam = bpy.data.objects.new("camera", cd); scene.collection.objects.link(cam); scene.camera = cam
    cd.sensor_fit, cd.sensor_width = "HORIZONTAL", r["sensor_w"]
    cd.clip_start, cd.clip_end = info["height"] * .002, info["height"] * 500
    cd.dof.use_dof, cd.dof.aperture_fstop = True, r["stop"]
    cd.dof.aperture_blades, cd.dof.aperture_ratio = 9 if r["squeeze"] == 1 else 0, r["squeeze"]
    cam.rotation_mode = "QUATERNION"
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    from mathutils import Matrix
    n, last, low = k.frames, None, math.inf
    ground = info.get("floor", 0)
    for f in range(0, n + 2):
        scene.frame_set(f)
        t = max(0, min(1, (f - 1) / max(1, n - 1)))
        q = cine.pose(r, t, aim(), info["front"], shot["seconds"], shot.get("reverse", False))
        low = min(low, q["pos"][2])
        if ground is not None and q["pos"][2] < ground + info["height"] * .04: q = above_floor(q, aim(), ground + info["height"] * .04)
        cam.location = q["pos"]
        rot = Matrix((q["right"], q["up"], q["back"])).transposed().to_quaternion()
        if last and last.dot(rot) < 0: rot.negate()
        cam.rotation_quaternion = last = rot
        cd.lens = q["mm"]
        def depth(p): return max(1e-4, -sum((a - b) * c for a, b, c in zip(p, q["pos"], q["back"])))
        d = depth(f0() if f0 else aim())
        if f1:
            u = max(0, min(1, (t - .3) / .4)); d += (depth(f1()) - d) * u * u * (3 - 2 * u)
        cd.dof.focus_distance = d
        for o, p in ((cam, "location"), (cam, "rotation_quaternion"), (cd, "lens"), (cd.dof, "focus_distance")): o.keyframe_insert(p, frame=f)
    if ground is not None and low < ground + 1e-3:
        r["warn"].append(f"Camera would go {(ground-low)*100:.0f}cm under the floor, so it skims just above it. Raise \"angle\" to change that.")
    if shot.get("light"):
        look = point("center")()
        k.light(shot["light"], look, info["height"], info["front"], shot.get("light_level", 1), shot.get("light_spin", 0))
    return r, k, info


def settings(film, mode):
    import bpy
    s, c = bpy.context.scene, bpy.context.scene.cycles
    s.render.engine = "CYCLES"
    c.samples = mode.get("samples") or film.get("samples", 16)
    c.use_adaptive_sampling, c.adaptive_threshold, c.adaptive_min_samples = True, .04, 8
    c.use_light_tree = False  # these sets have few lamps; the tree only slows them down
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 8, 1, 3, 8
    c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 4, False, False
    s.render.resolution_x, s.render.resolution_y = pixels(film, mode.get("res") or film.get("res", 720))
    s.render.resolution_percentage, s.render.use_persistent_data = 100, True
    s.render.use_motion_blur, s.render.motion_blur_shutter = mode["blur"], film.get("shutter", 180) / 360
    s.view_settings.view_transform = "AgX"
    for name in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try: s.view_settings.look = name; break
        except TypeError: pass
    s.view_settings.exposure = film.get("exposure", 0)
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGB"
    s.render.image_settings.compression = 30


def stamp(film, shot, mode):
    """Frames are reused only while the shot, the scene file and the quality stay the same."""
    keep = {k: film.get(k) for k in ("aspect", "fps", "res", "samples", "exposure", "shutter")}
    raw = json.dumps([shot, keep, mode], sort_keys=True, default=str) + film["_scene"].read_text()
    return hashlib.sha1(raw.encode()).hexdigest()[:8]


def quiet_render(path):
    """Blender talks a lot; keep only our own progress lines."""
    import bpy
    bpy.context.scene.render.filepath = str(path)
    sys.stdout.flush(); old, null = os.dup(1), os.open(os.devnull, os.O_WRONLY); os.dup2(null, 1)
    try: bpy.ops.render.render(write_still=True)
    finally: os.dup2(old, 1); os.close(old); os.close(null)


def frames(film, i, kind, fresh=False):
    import bpy
    shot, mode = film["shots"][i], MODES[kind]
    out = film["_dir"] / "render" / kind / f"{i+1:02d}-{shot['name']}-{stamp(film, shot, mode)}"
    n = max(1, round(film.get("fps", 24) * shot["seconds"]))
    want = [1, (n + 1) // 2, n] if kind == "sheet" else list(range(1, n + 1, mode["step"]))
    if fresh and out.exists(): shutil.rmtree(out)
    todo = [f for f in want if not (out / f"{f:04d}.png").exists()]
    if todo:
        out.mkdir(parents=True, exist_ok=True)
        r, _, _ = build(film, shot); settings(film, mode)
        for w in r["warn"]: print(f"  Note, shot {i+1}: {w}")
        t0 = time.time()
        for j, f in enumerate(todo):
            bpy.context.scene.frame_set(f)
            tmp = out / f"part-{f:04d}.png"; quiet_render(tmp); tmp.rename(out / f"{f:04d}.png")
            if j in (0, len(todo) - 1) or j % 12 == 0:
                each = (time.time() - t0) / (j + 1)
                print(f"  shot {i+1} '{shot['name']}': {j+1}/{len(todo)} frames, {each:.1f}s each, {each*(len(todo)-j-1)/60:.1f} min left", flush=True)
    return out, [out / f"{f:04d}.png" for f in want]


# ---------------------------------------------------------------- finishing
def finish_filter(film, shot, w, h):
    """The lens character and colour grade, as an ffmpeg filter chain from [0:v] to [v]."""
    lens, cam = cine.LENSES[shot.get("lens", "arri-signature")]["look"], cine.CAMERAS[shot.get("camera", "arri-alexa-35")]
    g, parts, now = lens.get, [], "[0:v]"
    parts.append(f"{now}format=gbrp[a]"); now = "[a]"
    def step(expr, tag):
        nonlocal now
        parts.append(expr.format(i=now, o=f"[{tag}]")); now = f"[{tag}]"
    if g("distort"):
        k1 = g("distort") * .8; c = 1.0
        for _ in range(40): c = 1 / (1 + k1 * c * c)
        step(f"{{i}}lenscorrection=k1={k1:.4f}:k2=0:i=bilinear,crop=2*floor(iw*{c:.4f}/2):2*floor(ih*{c:.4f}/2),scale={w}:{h}:flags=lanczos{{o}}", "d")
    if g("soft"): step(f"{{i}}split[s1][s2];[s2]gblur=sigma={h*.004:.2f}[s3];[s1][s3]blend=all_mode=normal:all_opacity={1-g('soft'):.2f}{{o}}", "s")
    if g("bloom"): step(f"{{i}}split[b1][b2];[b2]lutrgb=r='clip((val-170)*3,0,255)':g='clip((val-170)*3,0,255)':b='clip((val-170)*3,0,255)',gblur=sigma={h*.022:.1f}[b3];[b1][b3]blend=all_mode=screen:all_opacity={g('bloom'):.2f}{{o}}", "b")
    if g("streak"): step(f"{{i}}split[k1][k2];[k2]lutrgb=r='clip((val-215)*6,0,255)':g='clip((val-215)*6,0,255)':b='clip((val-215)*6,0,255)',gblur=sigma={w*.09:.1f}:sigmaV=0.8,lutrgb=r=val*.7:g=val*1.6:b=val*3[k3];[k1][k3]blend=all_mode=screen:all_opacity={g('streak'):.2f}{{o}}", "k")
    step("{i}" + LOOKS[film.get("look", "clean")]["vf"] + "{o}", "c")
    if g("vignette"): step(f"{{i}}vignette=angle={g('vignette')*1.3:.3f}{{o}}", "g")
    grain = film.get("grain", min(14, 60 / cam["w"]) if cam["group"] == "Film" else 1.5)
    if grain: step(f"{{i}}noise=alls={grain:.1f}:allf=t{{o}}", "n")
    parts.append(f"{now}format=yuv420p[v]")
    return ";".join(parts)


def ff(*args):
    p = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *map(str, args)], capture_output=True, text=True)
    if p.returncode: raise SystemExit("ffmpeg stopped:\n" + p.stderr[-1500:])


JOINS = {"dissolve": "fade", "fade-black": "fadeblack", "fade-white": "fadewhite", "whip-left": "hblur", "zoom": "zoomin", "wipe": "smoothleft"}


def movie(film, picks, kind, fresh):
    fps, step = film.get("fps", 24), MODES[kind]["step"]
    w, h = pixels(film, MODES[kind].get("res") or film.get("res", 720))
    out = film["_dir"] / "render" / kind; clips = []
    for i in picks:
        shot = film["shots"][i]; folder, files = frames(film, i, kind, fresh)
        clip = out / f"{folder.name}.mp4"; listing = folder / "list.txt"
        listing.write_text("".join(f"file '{f}'\nduration {step/fps:.6f}\n" for f in files))
        speed = shot.get("speed", 1)
        ff("-r", fps/step*speed, "-f", "concat", "-safe", 0, "-i", listing, "-filter_complex", finish_filter(film, shot, w, h), "-map", "[v]",
           "-r", fps, "-c:v", "libx264", "-crf", 10, "-preset", "fast", clip)
        clips.append((clip, len(files) * step / fps / speed, shot.get("join")))
    # Join the clips: straight cuts, or a named transition into a shot.
    args, chain, now, total = [], [], "[0:v]", clips[0][1]
    for c, _, _ in clips: args += ["-i", c]
    for j in range(len(clips)): chain.append(f"[{j}:v]settb=AVTB,fps={fps},format=yuv420p[c{j}]")
    now = "[c0]"
    for j, (_, d, join) in enumerate(clips[1:], 1):
        if join and join != "cut":
            x = min(.5, d / 2)
            chain.append(f"{now}[c{j}]xfade=transition={cine.pick('join', join, JOINS) if join not in JOINS else JOINS[join]}:duration={x}:offset={total-x:.4f}[j{j}]"); total += d - x
        else:
            chain.append(f"{now}[c{j}]concat=n=2:v=1,settb=AVTB,fps={fps}[j{j}]"); total += d
        now = f"[j{j}]"
    tail = []
    for n, t in enumerate(film.get("titles", [])):
        from PIL import ImageFont
        a, b = t.get("start", 0), min(t.get("end", total), total); size = h * t.get("size", .07)
        font = HERE.parent / "fonts" / t.get("font", "Archivo-Wide.ttf")
        size *= min(1, .88 * w / ImageFont.truetype(str(font), 100).getlength(t["text"]) * 100 / size)  # long titles shrink to fit
        words = out / f"title-{n}.txt"; words.write_text(t["text"])  # from a file, so any character is safe
        tail.append(f"drawtext=fontfile='{font}':textfile='{words}':expansion=none:fontsize={size:.0f}:fontcolor={t.get('color', 'white')}:x=(w-tw)/2:y=h*{t.get('y', .8)}-th/2"
                    f":alpha='clip(min((t-{a})/.4,({b}-t)/.4),0,1)':enable='between(t,{a},{b})'")
    if film.get("fade_in", 0): tail.append(f"fade=in:st=0:d={film['fade_in']}")
    if film.get("fade_out", 0): tail.append(f"fade=out:st={total-film['fade_out']:.3f}:d={film['fade_out']}")
    chain.append(f"{now}{','.join(tail) or 'null'}[v]")
    name = "".join(c if c.isalnum() else "-" for c in film.get("title", "film").lower()).strip("-")
    final = out / f"{name}{'-draft' if kind == 'draft' else ''}.mp4"
    music = film.get("music")
    if music: args += ["-i", film["_dir"] / music]
    ff(*args, "-filter_complex", ";".join(chain), "-map", "[v]", *(["-map", f"{len(clips)}:a", "-af", f"afade=out:st={max(0,total-1.5):.2f}:d=1.5", "-c:a", "aac", "-b:a", "192k"] if music else []),
       "-t", f"{total:.3f}", "-c:v", "libx264", "-crf", 17, "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", final)
    print(f"Done: {final} ({total:.1f}s, {w}x{h}, {final.stat().st_size/1e6:.1f} MB)")
    return final


def grid(rows, path, cell_w):
    """rows = [(label, [pictures])] -> one picture. label is one line for the row, or a list with one name per picture."""
    from PIL import Image, ImageDraw, ImageFont
    first = Image.open(rows[0][1][0]); ch = round(cell_w * first.height / first.width); n = max(len(r[1]) for r in rows)
    pad, cap = 10, 30; font = ImageFont.truetype(str(FONT), 17)
    im = Image.new("RGB", (pad + n*(cell_w+pad), pad + len(rows)*(ch+cap+pad)), "#0b0e13"); d = ImageDraw.Draw(im)
    for y, (label, pics) in enumerate(rows):
        top = pad + y*(ch+cap+pad)
        for x, words in enumerate([label] if isinstance(label, str) else label): d.text((pad + x*(cell_w+pad), top+3), words, font=font, fill="#dfe7ef")
        for x, p in enumerate(pics): im.paste(Image.open(p).convert("RGB").resize((cell_w, ch), Image.LANCZOS), (pad + x*(cell_w+pad), top+cap))
    im.save(path, quality=90); print("Picture:", path)
    return path


# ---------------------------------------------------------------- commands
def check(film, picks):
    total = 0
    for i in picks:
        s = film["shots"][i]; r, k, info = build(film, s); total += s["seconds"]
        far = "infinity" if r["far"] == math.inf else f"{r['far']:.2f}m"
        print(f"{i+1}. {s['name']}  {s['seconds']}s  {s.get('move', 'push-in')}\n   {r['cam']['name']} + {r['lens']['name']} {r['mm']:g}mm T{r['stop']:g}, "
              f"{r['dist']:.2f}m away, like {r['ff']:.0f}mm full frame, sharp {r['near']:.2f}m to {far}")
        for w in r["warn"]: print("   Note:", w)
    w, h = pixels(film, film.get("res", 720))
    print(f"{len(picks)} shots, {total:.1f}s, {w}x{h}, {round(total*film.get('fps', 24))} frames")


def sheet(film, picks, fresh):
    rows = []
    for i in picks:
        s = film["shots"][i]; folder, files = frames(film, i, "sheet", fresh); done = []
        w, h = pixels(film, MODES["sheet"]["res"])
        for f in files:
            g = folder / f"look-{f.name}"; ff("-i", f, "-filter_complex", finish_filter(film, s, w, h).replace("format=yuv420p[v]", "format=rgb24[v]"), "-map", "[v]", "-frames:v", 1, g); done.append(g)
        rows.append((f"{i+1}. {s['name']}   {s.get('move', 'push-in')}   {s.get('lens', 'arri-signature')} {s.get('mm', '')}mm   {s['seconds']}s", done))
    return grid(rows, film["_dir"] / "render" / "sheet.jpg", 440)


def looks(film, i):
    import bpy
    from kit import LIGHTS
    rows, line, folder = [], [], film["_dir"] / "render" / "looks"; folder.mkdir(parents=True, exist_ok=True)
    pics = []
    for name in LIGHTS:
        build(film, {**film["shots"][i], "light": name}); settings(film, MODES["sheet"]); n = round(film.get("fps", 24)*film["shots"][i]["seconds"])
        bpy.context.scene.frame_set((n+1)//2); quiet_render(folder / f"{name}.png"); pics.append((name, folder / f"{name}.png")); print(" ", name, flush=True)
    for j in range(0, len(pics), 4): rows.append(([p[0] for p in pics[j:j+4]], [p[1] for p in pics[j:j+4]]))
    return grid(rows, film["_dir"] / "render" / "looks.jpg", 400)


def reel(words):
    """Every camera move on the same little scene, nine to a page, with its name."""
    names = [m for m in cine.MOVES if not words or any(w in m for w in words)]
    out = pathlib.Path.cwd() / "move-reel"; (out / "clips").mkdir(parents=True, exist_ok=True)
    film = {"_dir": out, "_scene": HERE / "reel_scene.py", "aspect": "16:9", "fps": 12, "look": "clean"}
    MODES["reel"] = dict(res=180, samples=6, step=1, blur=False); clips, t0 = [], time.time()
    for j, m in enumerate(names):
        mv = cine.MOVES[m]; above = "el_abs" in mv["fn"](.9, 1) and mv["fn"](.9, 1)["el_abs"] > 60; low = m in ("low-glide", "follow-low")
        film["shots"] = [{"name": m, "seconds": 2.5, "camera": "sony-fx3", "lens": "sony-gm", "mm": 35, "stop": 2.8, "size": "MWS" if above else "FS", "angle": 6 if mv["group"] == cine.DRONE else "eye",
                          "view": "front" if mv["tracks"] else "three-quarter-right", "move": m, "travels": mv["tracks"], "light": "overcast", "look_at": "knees" if low else "chest"}]
        folder, _ = frames(film, 0, "reel"); clip = out / "clips" / f"{m}.mp4"; clips.append(clip)
        ff("-framerate", 12, "-i", folder / "%04d.png", "-vf", f"scale=426:240,drawbox=y=ih-32:h=32:color=black@.55:t=fill,drawtext=fontfile='{FONT}':text='{m}':fontsize=18:fontcolor=white:x=12:y=h-25", "-c:v", "libx264", "-crf", 14, "-r", 24, clip)
        print(f"{j+1}/{len(names)} {m}  ({(time.time()-t0)/(j+1)*(len(names)-j-1)/60:.1f} min left)", flush=True)
    pages = []
    for j in range(0, len(clips), 9):
        part = clips[j:j+9]; n = len(part); blank = 9 - n
        src = [x for c in part for x in ("-i", c)] + ["-f", "lavfi", "-t", "2.5", "-i", "color=0x0b0e13:s=426x240:r=24"] * blank
        ff(*src, "-filter_complex", "".join(f"[{q}:v]" for q in range(9)) + "xstack=inputs=9:layout=" + "|".join(f"{426*(q%3)}_{240*(q//3)}" for q in range(9)) + ",tpad=stop_mode=clone:stop_duration=0.6[v]", "-map", "[v]", "-t", 3.1, "-c:v", "libx264", "-crf", 16, out / f"page{j//9}.mp4"); pages.append(out / f"page{j//9}.mp4")
    lst = out / "pages.txt"; lst.write_text("".join(f"file '{p}'\n" for p in pages))
    ff("-f", "concat", "-safe", 0, "-i", lst, "-c:v", "libx264", "-crf", 19, "-pix_fmt", "yuv420p", "-movflags", "+faststart", out / "move-reel.mp4"); print("Done:", out / "move-reel.mp4")


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("check", "sheet", "draft", "render", "reel", "looks"): raise SystemExit(__doc__)
    fresh = "--fresh" in a; only = None
    if "--shots" in a: j = a.index("--shots"); only = [int(x) - 1 for x in a[j+1].split(",")]; del a[j:j+2]
    a = [x for x in a if x != "--fresh"]
    if a[0] == "reel": return reel(a[1:])
    if len(a) < 2: raise SystemExit(__doc__)
    film = load(a[1]); picks = only if only is not None else list(range(len(film["shots"])))
    if any(p < 0 or p >= len(film["shots"]) for p in picks): raise SystemExit(f"This film has {len(film['shots'])} shots.")
    if a[0] == "check": check(film, picks)
    elif a[0] == "sheet": sheet(film, picks, fresh)
    elif a[0] == "looks": looks(film, int(a[2]) - 1 if len(a) > 2 else 0)
    else: movie(film, picks, a[0], fresh)


if __name__ == "__main__":
    try: main()
    except (cine.ShotError, ValueError) as e: raise SystemExit(f"Shot list problem: {e}")
