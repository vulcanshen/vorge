"""A chapter's end: its step flies to the middle, is ticked and flies home into its circle; the checks, run for every
version.

  $VORGE_TTS_PY -I stepcheck.py <chapter n, from 1> [clip]          (run from the film's folder)

From work/hf-draft (post.py build) and work/post.json. Writes work/fly/ch<N>/:
  frames/      the flight as lossless frames, from 0.2 s before it leaves to 0.2 s after it lands
  sheet.png    every third of them, each with its frame and film time
  landing.png  the step's circle in the bar, 6 times as big: before its chapter (frame before it drops out), the last
               frame it moves, the frame it lands
  check.txt    1. it lands on its circle: the circle's middle and width on the frame it lands and on the frame before its
                  chapter, under 1 px apart (each edge where its line is half there, against the frame with its place
                  empty, to a tenth of a pixel)
               2. in the middle, the room round it the same left and right, top and bottom (its outline found)
               3. what it passes over, from the page's own geometry, every frame: the map in the corner, the other
                  circles in the bar
               4. the take holds still under it: no key, no camera move, no mark coming or going, and the take's own
                  frames the same from the frame it leaves to the frame it lands
With clip: also work/fly/ch<N>-clip.mp4, 5 s either side of the flight, with its sound (mix.py run for the whole
film, out/youtube-chapters.txt kept as it was; the sound cut out of work/mix/work/master.wav).
"""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402
import post  # noqa: E402

B, WORK, OUT = cfg.FILM, cfg.WORK, cfg.OUT
G, TOP, FPS = post.STEPS, post.TOP, 30
HYPERFRAMES = cfg.ENV["VORGE_HYPERFRAMES"]
MONO_FILE = cfg.font("mono") or "Courier"  # the labels of the sheets
n = int(sys.argv[1])
P = json.loads((WORK / "post.json").read_text())
TL = json.loads((WORK / "timeline.json").read_text())
c = P["steps"]["chapters"][n - 1]
item = P["steps"]["items"][n - 1]
NST = len(P["steps"]["items"])
D = WORK / "fly" / f"ch{n}"
ease = lambda u: 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2  # noqa: E731
clamp = lambda v: max(0.0, min(1.0, v))  # noqa: E731
GREEN_LINE, FG = tuple(cfg.LOOK["page"]["step_colors"]["green"]), tuple(cfg.LOOK["page"]["step_colors"]["fg"])  # the page's


def slot_x(i):
    return G["right"] - G["d"] / 2 - (NST - 1 - i) * G["pitch"]


def render(start, end, out, fmt):
    subprocess.run([HYPERFRAMES, "render", str(WORK / "hf-draft"), "--start", f"{start:.4f}", "--end", f"{end:.4f}",
                    "--format", fmt, "-o", str(out), "--quiet"], check=True)


# the step as the page draws it (post.py: capAt, midAt, homeAt, between): x, y, w, h of its pill; cx, cy, d of its circle
def cap():
    w = G["pad"] + G["cd"] + 10 + len(item) * G["font"] * 0.6 + 16
    x = G["right"] - w
    return {"x": x, "y": G["cap_top"], "w": w, "h": G["cap_h"], "cx": x + G["pad"] + G["cd"] / 2,
            "cy": G["cap_top"] + G["cap_h"] / 2, "d": G["cd"]}


def scaled(a, k, ax, ay, to_x, to_y):
    return {"x": to_x + (a["x"] - ax) * k, "y": to_y + (a["y"] - ay) * k, "w": a["w"] * k, "h": a["h"] * k,
            "cx": to_x + (a["cx"] - ax) * k, "cy": to_y + (a["cy"] - ay) * k, "d": a["d"] * k}


def mid():
    a = cap()
    return scaled(a, G["k"], a["x"] + a["w"] / 2, a["y"] + a["h"] / 2, 960, 540)


def home():
    a = cap()
    return scaled(a, G["d"] / G["cd"], a["cx"], a["cy"], slot_x(n - 1), TOP / 2)


def lerp(a, b, u):
    return {k: a[k] + (b[k] - a[k]) * u for k in a}


def at(t):
    """What of the step is on the frame at t during its flight: its box (x0, y0, x1, y1), the pill while it is there."""
    o, h = c["fly"] + G["out"], c["fly"] + G["out"] + G["tick"] + G["hold"]
    if t < h:
        s, pa = lerp(cap(), mid(), ease(clamp((t - c["fly"]) / G["out"])) if t < o else 1), 1
    else:  # across by under of the time, the rest straight up
        v, vx = ease(clamp((t - h) / G["back"])), ease(clamp((t - h) / (G["back"] * G["under"])))
        s, pa = lerp(mid(), home(), v), 1 - clamp((v - 0.35) / 0.3)
        sh = mid()["cx"] + (home()["cx"] - mid()["cx"]) * vx - s["cx"]
        s["x"] += sh
        s["cx"] += sh
    if pa > 0:
        return s["x"], s["y"], s["x"] + s["w"], s["y"] + s["h"]
    return s["cx"] - s["d"] / 2, s["cy"] - s["d"] / 2, s["cx"] + s["d"] / 2, s["cy"] + s["d"] / 2


def rgb(png):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(png), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3).astype(float)


def edges(png, clean, colour, near):
    """The outer edges of what is drawn in colour near a box, (left, top, right, bottom) to a tenth of a pixel: how much
    of the colour each pixel has over the same place on a frame without it (clean), along the middle row and column,
    and where it reaches half of the most it has at that edge (the first three pixels in from outside: a faint ring and
    a filled circle with a white tick in it are measured alike)."""
    a, b = rgb(png), rgb(clean)
    v = np.array(colour, float) - b
    cov = ((a - b) * v).sum(axis=2) / np.maximum((v * v).sum(axis=2), 1)
    x0, y0, x1, y1 = (int(round(q)) for q in near)
    ys, xs = np.nonzero(cov[y0:y1, x0:x1] > 0.3)
    if not len(xs):
        return None
    cy, cx = y0 + int(round((ys.min() + ys.max()) / 2)), x0 + int(round((xs.min() + xs.max()) / 2))

    def side(p):  # where p first reaches half of its edge's most, from p[0] in
        i = int(np.nonzero(p > 0.2)[0][0])
        half = 0.5 * p[i:i + 3].max()
        j = int(np.nonzero(p > half)[0][0])
        return j - 1 + (half - p[j - 1]) / (p[j] - p[j - 1]) if j > 0 else float(j)

    def cross(p, off):
        return off + side(p), off + len(p) - 1 - side(p[::-1])
    left, right = cross(cov[cy, x0:x1], x0)
    top, bottom = cross(cov[y0:y1, cx], y0)
    return tuple(round(float(q), 1) for q in (left, top, right, bottom))


def outline(png, colour, near, tol=50):
    """The bounding box (x0, y0, x1, y1, inclusive) of the pixels within tol of colour inside near (the circles
    already green in the bar are the same colour)."""
    x0, y0, x1, y1 = (int(round(q)) for q in near)
    m = np.abs(rgb(png)[y0:y1, x0:x1] - np.array(colour)).max(axis=2) <= tol
    ys, xs = np.nonzero(m)
    return (x0 + int(xs.min()), y0 + int(ys.min()), x0 + int(xs.max()), y0 + int(ys.max())) if len(xs) else None


def take_still(t0, t1):
    """The largest change between two frames of the take itself over film t0..t1 (0-255, on a small grey copy)."""
    seg = next(s for s in TL["segments"] if s["kind"] == "take" and s["film"] <= t0 and t1 <= s["film"] + s["to"] - s["from"])
    a = seg["from"] + t0 - seg["film"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{t1 - t0:.3f}", "-i", str(WORK / "take/take.mp4"),
                          "-vf", "scale=480:250,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, 250, 480).astype(int)
    d = np.abs(np.diff(f, axis=0))
    return int(d.max()) if len(d) else 0, int((d > 24).sum(axis=(1, 2)).max()) if len(d) else 0, len(f)


def main():
    if D.exists():
        shutil.rmtree(D)
    (D / "frames").mkdir(parents=True)
    f_fly, f_back, f_go = round(c["fly"] * FPS), round(c["back"] * FPS), round(c["go"] * FPS)
    f0, f1 = f_fly - 6, f_back + 6
    render(f0 / FPS, (f1 + 1) / FPS, D / "frames", "png-sequence")
    render((f_go - 3) / FPS, (f_go - 2) / FPS, D / "before", "png-sequence")
    pngs = sorted((D / "frames").rglob("*.png"))
    if len(pngs) < f1 - f0 + 1:
        sys.exit(f"{len(pngs)} frames rendered for {f1 - f0 + 1}")
    at_f = {f0 + k: p for k, p in enumerate(pngs[: f1 - f0 + 1])}
    before = sorted((D / "before").rglob("*.png"))[0]
    rows = [f"chapter {n} ({item}): leaves {c['fly']:.3f} (frame {f_fly}), ticked from {c['done']:.3f}, lands in its circle "
            f"{c['back']:.3f} (frame {f_back})", ""]

    # 1. it lands on its circle
    sx, sy = slot_x(n - 1), TOP / 2
    near = (sx - 19, 1, sx + 19, TOP - 2)
    clean = at_f[f_fly - 3]  # its place in the bar is empty while its chapter is on
    e0, e1, em = edges(before, clean, FG, near), edges(at_f[f_back], clean, GREEN_LINE, near), \
        edges(at_f[f_back - 1], clean, GREEN_LINE, near)

    def circle(e):
        return ((e[0] + e[2]) / 2, (e[1] + e[3]) / 2, (e[2] - e[0] + e[3] - e[1]) / 2) if e else None
    c0, c1, cm = circle(e0), circle(e1), circle(em)
    drift = max(abs(p - q) for p, q in zip(c0, c1)) if c0 and c1 else None
    rows += ["1. where it lands: the circle's middle (x, y) and its width, outer edge to outer edge",
             f"   before its chapter (frame {f_go - 3}, white ring):  middle ({c0[0]:.1f}, {c0[1]:.1f}), width {c0[2]:.1f}",
             f"   the frame it lands  (frame {f_back}, green):       middle ({c1[0]:.1f}, {c1[1]:.1f}), width {c1[2]:.1f}",
             f"   {drift:.1f} px apart at most{'' if drift < 1 else '  NOT THE SAME'}",
             f"   (the last frame it moves, {f_back - 1}: middle ({cm[0]:.1f}, {cm[1]:.1f}), width {cm[2]:.1f}; the page's "
             f"geometry: middle ({sx:.1f}, {sy:.1f}), the circle {G['d']} wide and its line 1.5 px on it)", ""]

    # 2. the room round it in the middle
    mid_f = round((c["done"] + G["tick"] + G["hold"] / 2) * FPS)
    b = mid()
    m = outline(at_f[mid_f], GREEN_LINE, (b["x"] - 40, b["y"] - 40, b["x"] + b["w"] + 40, b["y"] + b["h"] + 40))
    if m:
        left, right, top, bottom = m[0], 1919 - m[2], m[1], 1079 - m[3]
        rows += [f"2. in the middle (frame {mid_f}, {mid_f / FPS:.3f}): outline {m}, {m[2] - m[0] + 1}×{m[3] - m[1] + 1}",
                 f"   room left {left}, right {right} ({left - right:+d}); top {top}, bottom {bottom} ({top - bottom:+d})"
                 f"{'' if abs(left - right) <= 1 and abs(top - bottom) <= 1 else '  NOT EVEN'}", ""]
    else:
        rows += [f"2. in the middle (frame {mid_f}): NO GREEN OUTLINE FOUND", ""]

    # 3. what it passes over
    over = []
    for f in range(f_fly, f_back):
        t = f / FPS
        box = at(t)
        cam = post.camera_at(P["camera"], t)
        for mm in P["minis"]:
            if mm["from"] <= t < mm["to"] and cam["s"] > 1.08:
                mx, my = mm["xy"]
                if post.overlaps(box, (mx - 6, my - 6, mx + post.MINI_W + 6, my + post.MINI_H + 6)):
                    over.append((f, f"the map ({mm['corner']})"))
        for i in range(NST):
            if i != n - 1:
                ox = slot_x(i)
                if post.overlaps(box, (ox - G["d"] / 2, TOP / 2 - G["d"] / 2, ox + G["d"] / 2, TOP / 2 + G["d"] / 2)):
                    over.append((f, f"circle {i + 1} in the bar"))
    rows.append("3. what it passes over (the page's geometry, each frame of the flight; the take under it is dimmed):")
    if over:
        for what in dict.fromkeys(w for _, w in over):
            fs = [f for f, w2 in over if w2 == what]
            rows.append(f"   {what}: frames {fs[0]}–{fs[-1]} ({fs[0] / FPS:.2f}–{fs[-1] / FPS:.2f}), {len(fs)} frames")
    else:
        rows.append("   nothing: not the map, not another circle in the bar")
    rows.append("")

    # 4. the take holds still
    t0, t1 = c["fly"], c["back"]
    keys = [k for k in P["caps"] if t0 - 0.05 <= k["t"] <= t1]
    moves = [mv for mv in P["camera"] if mv["dur"] and mv["t"] < t1 and mv["t"] + mv["dur"] > t0]
    marks = [s for s in P["spots"] if t0 < s["from"] < t1 or t0 < s["to"] < t1]
    big, px, nf = take_still(t0, t1)
    rows += ["4. the take under it, from the frame it leaves to the frame it lands:",
             f"   keys {len(keys)}, camera moves {len(moves)}, marks coming or going {len(marks)}",
             f"   the take's own frames ({nf}): the largest change between two {big} of 255, {px} pixels over 24"
             f"{'' if not (keys or moves or marks) and px == 0 else '  SOMETHING CHANGES'}"]
    for s in marks:
        rows.append(f"   mark {s['spec']} {s['from']:.2f}–{s['to']:.2f}")

    # the sheet: every third frame of the flight; the landing, close up
    sel = list(range(f_fly, f_back + 4, 3))
    subprocess.run(["magick", "montage", "-font", MONO_FILE, "-pointsize", "15", "-fill", "#ddd",
                    *sum((["-label", f"{f} {f / FPS:.3f} +{(f - f_fly) / FPS:.2f}", str(at_f[f])] for f in sel), []),
                    "-tile", "6x", "-geometry", "480x270+4+4", "-background", "#333", str(D / "sheet.png")], check=True)
    crop = f"{4 * G['pitch'] + 40}x{TOP + 16}+{int(slot_x(0) - G['d'] / 2 - 20)}+0"
    shots = [(before, f"before its chapter ({f_go - 3})"), (at_f[f_back - 1], f"the last frame it moves ({f_back - 1})"),
             (at_f[f_back], f"the frame it lands ({f_back})")]
    subprocess.run(["magick", "montage", "-font", MONO_FILE, "-pointsize", "18", "-fill", "#ddd",
                    *sum((["-label", lab, f"{p}[{crop}]"] for p, lab in shots), []), "-filter", "point", "-resize", "600%",
                    "-tile", "1x", "-geometry", "+8+8", "-background", "#333", str(D / "landing.png")], check=True)
    rows += ["", f"sheet.png: frames {sel[0]}–{sel[-1]}, every third ({len(sel)}); landing.png: the bar's circles, 6 times as big"]
    (D / "check.txt").write_text("\n".join(rows) + "\n")
    print("\n".join(rows))
    if sys.argv[2:3] == ["clip"]:
        clip()


def clip():
    a = math.floor((c["fly"] - 5) * FPS) / FPS
    b = math.ceil((c["back"] + 5) * FPS) / FPS
    pic = WORK / "fly" / f"ch{n}-picture.mp4"
    render(a, b, pic, "mp4")
    keep = (OUT / "youtube-chapters.txt").read_text()
    subprocess.run([sys.executable, "-I", str(Path(__file__).resolve().parent / "mix.py"), str(pic), str(WORK / "fly/mix-scratch.mp4")], check=True,
                   capture_output=True)
    (OUT / "youtube-chapters.txt").write_text(keep)
    (WORK / "fly/mix-scratch.mp4").unlink()
    snd, sr = sf.read(WORK / "mix/work/master.wav", always_2d=True)
    sf.write(WORK / "fly" / f"ch{n}-sound.wav", snd[round(a * sr):round(b * sr)], sr)
    out = WORK / "fly" / f"ch{n}-clip.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(pic), "-i", str(WORK / "fly" / f"ch{n}-sound.wav"), "-map", "0:v:0",
                    "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)],
                   check=True)
    print(f"\n{out.relative_to(B)}: film {a:.3f}–{b:.3f} ({b - a:.1f} s), its sound from work/mix/work/master.wav")


if __name__ == "__main__":
    main()
