"""The recap: the green circles in the bar fly into the middle and open into the list, then each item grows as it
is named, smoothly; the checks.

  $VORGE_TTS_PY -I recapcheck.py [clip]          (run from the film's folder)

From work/hf-draft (post.py build) and work/post.json. Writes work/recap/:
  frames/      the recap as lossless frames, from 0.3 s before its page comes to 0.3 s after it goes
  arrive.png   every second frame from the page coming to the list all there
  grow.png     every second frame round each item being named (0.1 s before to 0.4 s after)
  check.txt    the times; how long from the last chapter's step landing to the page; the item's letters on each frame of a
               growing (from the page's geometry: exact sizes, how much each frame adds)
With clip: also work/recap/recap-clip.mp4, 3 s either side of the recap, with its sound (as stepcheck.py).
"""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402
import post  # noqa: E402

B, WORK, OUT, FPS = cfg.FILM, cfg.WORK, cfg.OUT, 30
HYPERFRAMES = cfg.ENV["VORGE_HYPERFRAMES"]
MONO_FILE = cfg.font("mono") or "Courier"  # the labels of the sheets
G = post.STEPS
P = json.loads((WORK / "post.json").read_text())
R, CH = P["steps"]["recap"], P["steps"]["chapters"]
D = WORK / "recap"
ease = lambda u: 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2  # noqa: E731
clamp = lambda v: max(0.0, min(1.0, v))  # noqa: E731


def render(start, end, out, fmt):
    subprocess.run([HYPERFRAMES, "render", str(WORK / "hf-draft"), "--start", f"{start:.4f}", "--end", f"{end:.4f}",
                    "--format", fmt, "-o", str(out), "--quiet"], check=True)


def sheet(frames, at, name, cols, label):
    subprocess.run(["magick", "montage", "-font", MONO_FILE, "-pointsize", "15", "-fill", "#ddd",
                    *sum((["-label", label(f), str(at[f])] for f in frames), []),
                    "-tile", f"{cols}x", "-geometry", "480x270+4+4", "-background", "#333", str(D / name)], check=True)


def main():
    if D.exists():
        shutil.rmtree(D)
    (D / "frames").mkdir(parents=True)
    f0, f1 = math.floor((R["from"] - 0.3) * FPS), math.ceil((R["to"] + post.FADE + 0.3) * FPS)
    render(f0 / FPS, (f1 + 1) / FPS, D / "frames", "png-sequence")
    pngs = sorted((D / "frames").rglob("*.png"))
    at = {f0 + k: p for k, p in enumerate(pngs[: f1 - f0 + 1])}
    land = CH[-1]["back"]
    leave = [R["from"] + post.FADE + G["wait"] + (len(R["at"]) - 1 - i) * G["stagger"] for i in range(len(R["at"]))]
    rows = [f"chapter {len(CH)}'s step lands in its circle {land:.3f}; the recap page comes {R['from']:.3f} "
            f"({R['from'] - land:.3f} s later), all there {R['from'] + post.FADE:.3f}",
            f"the circles 1–{len(R['at'])} leave the bar ({len(R['at'])} first) {', '.join(f'{x:.3f}' for x in leave)} ({G['arrive']} s each); the list all there "
            f"{R['listed']:.3f}; the first named {R['at'][0]:.3f} ({R['at'][0] - R['listed']:.3f} s later)",
            f"named {', '.join(f'{x:.3f}' for x in R['at'])}; the page goes {R['to']:.3f}", ""]
    # the growing, from the page's geometry: the item's letters 36 px, 1.3 times as big when lit, eased over grow
    rows.append(f"growing (each over {G['grow']} s, eased both ways; the item's letters in px on each frame, from the page's "
                "geometry, not rounded):")
    for i, t0 in enumerate(R["at"]):
        fs = range(math.floor(t0 * FPS), math.ceil((t0 + G["grow"]) * FPS) + 1)
        sizes = [36 * (1 + 0.3 * ease(clamp((f / FPS - t0) / G["grow"]))) for f in fs]
        steps = [b - a for a, b in zip(sizes, sizes[1:])]
        rows.append(f"  {i + 1} at {t0:.3f}: {' '.join(f'{x:.1f}' for x in sizes)}  (most in one frame {max(steps):.1f} px)")
    a0 = round(R["from"] * FPS) - 2
    arrive = list(range(a0, math.ceil(R["listed"] * FPS) + 3, 2))
    sheet(arrive, at, "arrive.png", 6, lambda f: f"{f} {f / FPS:.3f} +{f / FPS - R['from']:.2f}")
    grow = []
    for t0 in R["at"]:
        grow += [f for f in range(round((t0 - 0.1) * FPS), round((t0 + 0.4) * FPS) + 1, 2) if f in at]
    sheet(grow, at, "grow.png", 8, lambda f: f"{f} {f / FPS:.3f}")
    rows += ["", f"arrive.png: frames {arrive[0]}–{arrive[-1]}, every second ({len(arrive)}); grow.png: every second frame "
             f"round each naming ({len(grow)})"]
    (D / "check.txt").write_text("\n".join(rows) + "\n")
    print("\n".join(rows))
    if sys.argv[1:2] == ["clip"]:
        clip()


def clip():
    a = math.floor((R["from"] - 3) * FPS) / FPS
    b = math.ceil((R["to"] + post.FADE + 3) * FPS) / FPS
    pic = D / "recap-picture.mp4"
    render(a, b, pic, "mp4")
    keep = (OUT / "youtube-chapters.txt").read_text()
    subprocess.run([sys.executable, "-I", str(Path(__file__).resolve().parent / "mix.py"), str(pic), str(D / "mix-scratch.mp4")], check=True,
                   capture_output=True)
    (OUT / "youtube-chapters.txt").write_text(keep)
    (D / "mix-scratch.mp4").unlink()
    snd, sr = sf.read(WORK / "mix/work/master.wav", always_2d=True)
    sf.write(D / "recap-sound.wav", snd[round(a * sr):round(b * sr)], sr)
    out = D / "recap-clip.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(pic), "-i", str(D / "recap-sound.wav"), "-map", "0:v:0",
                    "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)],
                   check=True)
    print(f"\n{out.relative_to(B)}: film {a:.3f}–{b:.3f} ({b - a:.1f} s), its sound from work/mix/work/master.wav")


if __name__ == "__main__":
    main()
