"""Break a reference video into shots you can see and measure.

  python3 study.py VIDEO [--out DIR] [--cut 0.30]

Writes shots.jpg (start, middle, end of each shot), and shots.json with, for every shot: length, how the
frame moves (left/right, up/down, closer/away, roll), brightness, contrast and main colours.
Needs ffmpeg, numpy and pillow. Runs itself inside the 3d-studio Blender install when those are missing.
Lower --cut if cuts are missed; raise it if one shot is split in two.
"""
import argparse, json, math, os, pathlib, subprocess, sys

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    py = pathlib.Path(os.environ.get("STUDIO_HOME", pathlib.Path.home() / ".cache/3d-studio")) / "blender/bin/python"
    if not py.exists() or pathlib.Path(sys.executable) == py: raise SystemExit("Install numpy and pillow, or run film.py once first.")
    os.execv(py, [str(py), *sys.argv])

W, FPS = 192, 12
FONT = pathlib.Path(__file__).resolve().parents[2] / "blender-3d/fonts/Archivo-Medium.ttf"


def read(path):
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,duration:format=duration:stream_side_data=rotation", "-of", "json", str(path)],
                                     capture_output=True, text=True, check=True).stdout)
    s = info["streams"][0]; w, h = s["width"], s["height"]
    if any(abs(d.get("rotation", 0)) == 90 for d in s.get("side_data_list", [])): w, h = h, w
    H = 2 * round(W * h / w / 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3), w, h, float(info["format"]["duration"]), s["r_frame_rate"]


def cuts(v, limit):
    """A cut = colours change suddenly, much more than in the frames around it."""
    hist = np.stack([np.concatenate([np.histogram(f[..., c], 24, (0, 255))[0] for c in range(3)]) for f in v]).astype(float)
    hist /= hist.sum(1, keepdims=True) / 3
    d = np.abs(np.diff(hist, axis=0)).sum(1) / 6
    pix = np.abs(np.diff(v.astype(np.int16), axis=0)).mean((1, 2, 3)) / 255
    out = [0]
    for i in range(len(d)):
        near = np.r_[pix[max(0, i-4):i], pix[i+1:i+5]]
        usual = np.median(near) + .004  # in a fade every frame changes; at a cut only one does
        if ((d[i] > limit and pix[i] > 1.5 * usual) or (pix[i] > .10 and pix[i] > 3.0 * usual)) and i + 1 - out[-1] >= 3: out.append(i + 1)
    return out + [len(v)]


def shift(a, b):
    """How far block b moved from block a, by phase correlation. Returns (dx, dy, confidence)."""
    w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    A, B = np.fft.rfft2((a - a.mean()) * w), np.fft.rfft2((b - b.mean()) * w)
    r = B * np.conj(A); r /= np.abs(r) + 1e-6 * np.abs(r).max() + 1e-9
    c = np.fft.irfft2(r, a.shape); y, x = np.unravel_index(c.argmax(), c.shape); peak = c[y, x]
    def sub(m, p, q): return 0 if m <= 0 or 2*m == p+q else .5 * (q - p) / (2*m - p - q)
    H, Wd = a.shape
    fy, fx = y + sub(peak, c[(y-1) % H, x], c[(y+1) % H, x]), x + sub(peak, c[y, (x-1) % Wd], c[y, (x+1) % Wd])
    return (fx - Wd if fx > Wd/2 else fx), (fy - H if fy > H/2 else fy), peak * a.std()


def motion(seg):
    """Fit slide + zoom + roll to how blocks of the picture travel. Totals over the whole shot."""
    g = seg.astype(float).mean(3); H, Wd = g.shape[1:]; n = 5; bh, bw = H // 3, Wd // 4
    ys, xs = np.linspace(0, H - bh, n).astype(int), np.linspace(0, Wd - bw, n).astype(int)
    tot, used = np.zeros(4), 0
    for a, b in zip(g, g[1:]):
        rows, vals, wt = [], [], []
        for y in ys:
            for x in xs:
                p = a[y:y+bh, x:x+bw]
                if p.std() < 4: continue
                dx, dy, c = shift(p, b[y:y+bh, x:x+bw])
                if abs(dx) > bw*.4 or abs(dy) > bh*.4: continue
                cx, cy = x + bw/2 - Wd/2, y + bh/2 - H/2
                rows += [[1, 0, cx, -cy], [0, 1, cy, cx]]; vals += [dx, dy]; wt += [c, c]
        if len(rows) < 8: continue
        R, V, w = np.array(rows, float), np.array(vals), np.sqrt(np.array(wt))
        for _ in range(3):
            s, *_ = np.linalg.lstsq(R * w[:, None], V * w, rcond=None); e = np.abs(R @ s - V); w = w / (1 + (e / (np.median(e) + .15)) ** 2)
        tot += s; used += 1
    if not used: return dict(slide=0.0, rise=0.0, zoom=1.0, roll=0.0)
    return dict(slide=round(-tot[0]/Wd, 2), rise=round(tot[1]/H, 2), zoom=round(math.exp(tot[2]), 2), roll=round(-math.degrees(tot[3]), 1))


def words(m, secs):
    out = []
    if abs(m["slide"]) > .06: out.append("frame travels " + ("right" if m["slide"] > 0 else "left"))
    if abs(m["rise"]) > .06: out.append("frame travels " + ("up" if m["rise"] > 0 else "down"))
    if m["zoom"] > 1.06: out.append("gets closer")
    if m["zoom"] < .94: out.append("gets further away")
    if abs(m["roll"]) > 4: out.append("rolls " + ("right" if m["roll"] > 0 else "left"))
    fast = max(abs(m["slide"]), abs(m["rise"]), abs(math.log(m["zoom"]))) / max(secs, .1)
    return (", ".join(out) or "locked or very slow") + (" (fast)" if fast > .5 else "")


def palette(img, n=5):
    q = Image.fromarray(img).quantize(n, method=Image.Quantize.MEDIANCUT); p = q.getpalette(); c = sorted(q.getcolors(), reverse=True)
    return ["#%02x%02x%02x" % tuple(p[3*i:3*i+3]) for _, i in c]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("video"); a.add_argument("--out"); a.add_argument("--cut", type=float, default=.30); a = a.parse_args()
    src = pathlib.Path(a.video); out = pathlib.Path(a.out or src.with_suffix("").name + "-study"); out.mkdir(parents=True, exist_ok=True)
    v, w, h, dur, rate = read(src); at = cuts(v, a.cut); shots = []
    for i, (s, e) in enumerate(zip(at, at[1:])):
        seg = v[s:e]; m = motion(seg); secs = (e - s) / FPS; mid = seg[len(seg)//2]; lum = seg.mean(3) / 255
        shots.append(dict(shot=i+1, start=round(s/FPS, 2), seconds=round(secs, 2), movement=words(m, secs), measured=m,
                          brightness=round(float(lum.mean()), 2), contrast=round(float(np.percentile(lum, 95) - np.percentile(lum, 5)), 2), colours=palette(mid)))
    lens = [s["seconds"] for s in shots]
    data = dict(video=src.name, size=f"{w}x{h}", fps=rate, seconds=round(dur, 2), shots=len(shots), average_shot=round(sum(lens)/len(lens), 2), shortest=min(lens), longest=max(lens), shot_list=shots)
    (out / "shots.json").write_text(json.dumps(data, indent=1))
    tw = 300 if w >= h else 170; th = round(tw * h / w); cap, pad, per = 46, 10, 1 if w >= h else 2
    font = ImageFont.truetype(str(FONT), 15) if FONT.exists() else ImageFont.load_default()
    pages = [shots[i:i+12*per] for i in range(0, len(shots), 12*per)]
    for pn, page in enumerate(pages):
        rows = math.ceil(len(page)/per); bw = 3*(tw+pad) + pad
        im = Image.new("RGB", (bw*per, rows*(th+cap+pad)+pad), "#0b0e13"); d = ImageDraw.Draw(im)
        for j, s in enumerate(page):
            x0, y0 = (j % per)*bw + pad, (j//per)*(th+cap+pad) + pad
            d.text((x0, y0), f"{s['shot']}.  {s['start']}s, {s['seconds']}s long", font=font, fill="#eef3f8"); d.text((x0, y0+20), s["movement"], font=font, fill="#9fd3ff")
            for q, col in enumerate(s["colours"]): d.rectangle((x0+3*(tw+pad)-pad-22*(5-q), y0+4, x0+3*(tw+pad)-pad-22*(4-q)-3, y0+22), fill=col)
            edge = min(.15, s["seconds"] * .2)  # stay clear of the cuts
            for q, t in enumerate((s["start"] + edge, s["start"] + s["seconds"]/2, s["start"] + s["seconds"] - edge)):
                p = out / "tmp.png"
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(src), "-frames:v", "1", "-vf", f"scale={tw}:{th}", str(p)], check=True)
                if p.exists(): im.paste(Image.open(p), (x0+q*(tw+pad), y0+cap)); p.unlink()
        im.save(out / ("shots.jpg" if pn == 0 else f"shots-{pn+1}.jpg"), quality=88)
    print(f"{w}x{h}, {data['seconds']}s, {len(shots)} shots, average {data['average_shot']}s (from {data['shortest']}s to {data['longest']}s)")
    for s in shots: print(f"{s['shot']:3}. {s['start']:6.2f}s  {s['seconds']:5.2f}s  {s['movement']}")
    print("Pictures:", ", ".join(str(p) for p in sorted(out.glob("shots*.jpg"))))


if __name__ == "__main__":
    main()
