"""Measure every frame of a video and list what happens on the screen.

usage: <python with numpy> -I frames.py <video.mp4> <out_dir>

Every frame is decoded (small, grey), compared with the one before, cell by cell on a 32x18 grid.
Writes:
  frames.tsv   one row a frame: t, share of cells that changed, mean change, bbox of the changed cells
  events.tsv   runs of frames that change, merged: start, end, kind, peak share, bbox
Kinds (measured, not judged by eye):
  cut      one frame, most of the screen
  fade     several frames, most of the screen, change small each frame
  move     several frames, most of the screen (camera push / pan / scroll)
  local    a part of the screen (something appears, is typed, a pointer moves)
What a `local` event IS (a label, a keycap, a box) cannot be measured here: look at the frames.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

W, H = 320, 180
GX, GY = 32, 18


def probe(v):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=r_frame_rate,nb_frames", "-of", "csv=p=0", v], capture_output=True, text=True).stdout.strip()
    a, b = r.split(",")[0].split("/")
    return float(a) / float(b)


def main():
    v, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    fps = probe(v)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", v, "-vf", f"scale={W}:{H}:flags=area,format=gray",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    prev = None
    rows = []
    n = 0
    ch, cw = H // GY, W // GX
    while True:
        b = p.stdout.read(W * H)
        if len(b) < W * H:
            break
        f = np.frombuffer(b, np.uint8).astype(np.int16).reshape(H, W)
        if prev is not None:
            d = np.abs(f - prev)
            cells = d.reshape(GY, ch, GX, cw).mean(axis=(1, 3))
            hot = cells > 4.0
            share = hot.mean()
            if hot.any():
                ys, xs = np.where(hot)
                bbox = (xs.min(), ys.min(), xs.max(), ys.max())
            else:
                bbox = (-1, -1, -1, -1)
            rows.append((n / fps, share, d.mean(), *bbox))
        prev = f
        n += 1
    with open(out / "frames.tsv", "w") as fh:
        fh.write("t\tshare\tmean\tx0\ty0\tx1\ty1\n")
        for r in rows:
            fh.write("%.3f\t%.3f\t%.2f\t%d\t%d\t%d\t%d\n" % r)

    # events: runs of frames with any changed cell, gaps of up to 0.2 s merged
    gap = int(round(fps * 0.2))
    ev = []
    cur = None
    quiet = 0
    for r in rows:
        t, share = r[0], r[1]
        if share > 0:
            if cur is None:
                cur = dict(s=t, e=t, peak=share, sum=share, n=1, peakmean=r[2], x0=r[3], y0=r[4], x1=r[5], y1=r[6], big=int(share > 0.5))
            else:
                cur["e"] = t; cur["peak"] = max(cur["peak"], share); cur["sum"] += share; cur["n"] += 1
                cur["peakmean"] = max(cur["peakmean"], r[2]); cur["big"] += int(share > 0.5)
                cur["x0"] = min(cur["x0"], r[3]); cur["y0"] = min(cur["y0"], r[4])
                cur["x1"] = max(cur["x1"], r[5]); cur["y1"] = max(cur["y1"], r[6])
            quiet = 0
        elif cur is not None:
            quiet += 1
            if quiet > gap:
                ev.append(cur); cur = None
    if cur is not None:
        ev.append(cur)
    with open(out / "events.tsv", "w") as fh:
        fh.write("start\tend\tdur\tkind\tpeak_share\tpeak_mean\tx0\ty0\tx1\ty1\n")
        for e in ev:
            dur = e["e"] - e["s"] + 1 / fps
            if e["peak"] > 0.5:
                if e["n"] <= 2:
                    kind = "cut"
                elif e["peakmean"] < 12 and e["big"] >= 3:
                    kind = "fade"
                else:
                    kind = "move" if e["big"] >= 3 else "cut+"
            else:
                kind = "local"
            fh.write("%.3f\t%.3f\t%.2f\t%s\t%.2f\t%.1f\t%d\t%d\t%d\t%d\n" % (
                e["s"], e["e"], dur, kind, e["peak"], e["peakmean"], e["x0"], e["y0"], e["x1"], e["y1"]))
    kinds = {}
    for e in ev:
        k = "big" if e["peak"] > 0.5 else "local"
        kinds[k] = kinds.get(k, 0) + 1
    print(f"{v}: {n} frames at {fps:.2f} fps, {len(ev)} events {kinds}")


if __name__ == "__main__":
    main()
