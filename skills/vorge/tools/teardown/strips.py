"""Crop the life of appearances found by births.py, so you can LOOK at what each one is and how it comes in.

usage: python3 -I strips.py <video.mp4> <births_dir> <out.jpg> <id> [<id> ...]
       python3 -I strips.py <video.mp4> <births_dir> <out_dir> --all [--rows 10] [--min-area 600] [--skip-band y0,y1]
                                         (every appearance at least that big, 10 to a picture: all-000.jpg ...)
                                         (--skip-band: leave out appearances whose box lies wholly between those two
                                          source-pixel rows, e.g. burned-in subtitles; their ids go to skipped-band.txt)
       python3 -I strips.py <video.mp4> <births_dir> <out.jpg> --kind wipe [--n 8]     (n of that kind, spread over the film)

One row an appearance. Tiles left to right: 2 frames before it starts, then its way in (every frame when it takes
up to 9 frames, else 9 frames spread evenly), then 0.5 s after it is all there, then the frame before it leaves and
the frame after. Cropped to its box plus a margin, from the source, each tile fitted into 200x150.
Which row is which appearance is printed, and written next to the picture as <out>.txt (this ffmpeg has no text filter).
"""
import subprocess
import sys
from pathlib import Path

v, bd, out = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
if "--all" in sys.argv:
    a = sys.argv
    per = int(a[a.index("--rows") + 1]) if "--rows" in a else 10
    mina = int(a[a.index("--min-area") + 1]) if "--min-area" in a else 600
    band = [int(x) for x in a[a.index("--skip-band") + 1].split(",")] if "--skip-band" in a else None   # y0,y1 in source px
    rows = [l.split("\t") for l in (bd / "births.tsv").read_text().splitlines()[1:]]
    rows = [r for r in rows if int(r[7]) >= mina]
    inband = lambda r: band and band[0] <= int(r[6].split(",")[1]) and int(r[6].split(",")[3]) <= band[1]
    skipped = [r[0] for r in rows if inband(r)]
    ids = [r[0] for r in rows if not inband(r)]
    if band:
        Path(out).mkdir(parents=True, exist_ok=True)
        (Path(out) / "skipped-band.txt").write_text("\n".join(skipped) + "\n")
        print(f"{len(skipped)} appearances wholly inside y {band[0]}-{band[1]} not cropped (ids in {out}/skipped-band.txt)")
    Path(out).mkdir(parents=True, exist_ok=True)
    for i in range(0, len(ids), per):
        subprocess.run([sys.executable, "-I", "-B", __file__, v, str(bd), f"{out}/all-{i // per:03d}.jpg"] + ids[i:i + per], check=True, stdout=subprocess.DEVNULL)
    print(f"{len(ids)} appearances -> {(len(ids) + per - 1) // per} pictures in {out}")
    sys.exit(0)
args = sys.argv[4:]
rows = [l.split("\t") for l in (bd / "births.tsv").read_text().splitlines()[1:]]
if args[0] == "--kind":
    kind = args[1]
    n = int(args[args.index("--n") + 1]) if "--n" in args else 8
    pick = [r for r in rows if r[3] == kind and int(r[7]) >= 1500]
    pick = pick[::max(1, len(pick) // n)][:n]
else:
    ids = set(args)
    pick = [r for r in rows if r[0] in ids]
fr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate,width,height",
                     "-of", "csv=p=0", v], capture_output=True, text=True).stdout.strip().split(",")
sw, sh = int(fr[0]), int(fr[1])
a, b = fr[2].split("/")
fps = float(a) / float(b)
tmp = Path(out).with_suffix("")
last = int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", v], capture_output=True, text=True).stdout.strip().split(",")[0]) - 2
tmp.mkdir(parents=True, exist_ok=True)
TW, TH, PAD = 200, 150, 24
rowfiles = []
for r in pick:
    t_in, span = float(r[1]), int(r[2])
    x0, y0, x1, y1 = map(int, r[6].split(","))
    x0, y0, x1, y1 = max(0, x0 - PAD), max(0, y0 - PAD), min(sw, x1 + PAD), min(sh, y1 + PAD)
    f0 = int(round(t_in * fps))
    way = list(range(f0, f0 + span + 1)) if span <= 9 else [f0 + round(i * span / 8) for i in range(9)]
    frames = [f0 - 2] + way + [f0 + span + int(fps / 2)]
    if r[8]:
        fo = int(round(float(r[8]) * fps))
        frames += [fo - 1, fo + int(r[9] or 1) + 1]
    frames = [min(f, last) for f in frames]          # near the end of the film: do not ask for a frame past the last one
    tiles = []
    for i, f in enumerate(frames):
        tf = tmp / f"{r[0]}_{i:02d}.jpg"
        label = ""
        # seek half a frame early: f/fps rounded up lands on frame f+1
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(f - 0.5, 0) / fps:.4f}", "-i", v, "-frames:v", "1", "-vf",
                        f"crop={x1 - x0}:{y1 - y0}:{x0}:{y0},scale={TW}:{TH}:force_original_aspect_ratio=decrease,pad={TW}+4:{TH}+4:(ow-iw)/2:(oh-ih)/2:0x444444", "-q:v", "3", str(tf)], check=True)
        tiles.append(str(tf))
    rf = tmp / f"row_{r[0]}.jpg"
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for t in tiles:
        cmd += ["-i", t]
    subprocess.run(cmd + ["-filter_complex", f"hstack=inputs={len(tiles)}", "-q:v", "3", str(rf)], check=True)
    rowfiles.append(str(rf))
wmax = max(int(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width", "-of", "csv=p=0", f],
                              capture_output=True, text=True).stdout.strip()) for f in rowfiles)
cmd = ["ffmpeg", "-v", "error", "-y"]
for f in rowfiles:
    cmd += ["-i", f]
pads = "".join(f"[{i}:v]pad={wmax}:ih:0:0:black[p{i}];" for i in range(len(rowfiles)))
stack = "".join(f"[p{i}]" for i in range(len(rowfiles))) + (f"vstack=inputs={len(rowfiles)}" if len(rowfiles) > 1 else "null")
subprocess.run(cmd + ["-filter_complex", pads + stack, "-q:v", "3", out], check=True)
idx = "\n".join(f"row {i + 1}: id {r[0]}  {r[3]}{r[4]}  in {r[1]}s over {r[2]} frames  out {r[8] or chr(45)}s {r[10]} {r[11]}  box {r[6]}" for i, r in enumerate(pick))
Path(out + ".txt").write_text(idx + "\n")
print(idx)
print(f"{len(rowfiles)} rows -> {out}  (tiles in {tmp})")
