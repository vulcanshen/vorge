"""One frame just after every big event (cut, fade, move), on sheets of 6x5; index.txt says which tile is which.
usage: python3 -I bigsheet.py <video> <an_dir> [after_seconds]"""
import subprocess, sys
from pathlib import Path

v, an = sys.argv[1], Path(sys.argv[2])
after = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
minshare = float(sys.argv[4]) if len(sys.argv) > 4 else None  # also take small-area events at least this big
ev = []
for l in open(an / "events.tsv").read().splitlines()[1:]:
    s, e, dur, kind, share, *_ = l.split("\t")
    if kind != "local" or (minshare is not None and float(share) >= minshare):
        ev.append((float(s), float(e), kind))
dur = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",v],capture_output=True,text=True).stdout)
tmp = an / "big"; tmp.mkdir(exist_ok=True)
(an / "sheets").mkdir(exist_ok=True)
COLS, ROWS = 6, 5
idx = []
for i, (s, e, kind) in enumerate(ev):
    f = tmp / f"{i:03d}.jpg"
    if not f.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{min(e + after, dur - 0.3):.3f}", "-i", v, "-frames:v", "1",
                        "-vf", "scale=426:240", "-q:v", "4", str(f)], check=True)
    k = i % (COLS * ROWS)
    idx.append(f"sheet {i // (COLS * ROWS)} row {k // COLS + 1} col {k % COLS + 1}: #{i} {s:.2f}-{e:.2f} {kind}")
n = len(ev)
for p in range((n + COLS * ROWS - 1) // (COLS * ROWS)):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-start_number", str(p * COLS * ROWS), "-i", str(tmp / "%03d.jpg"),
                    "-frames:v", "1", "-vf", f"tile={COLS}x{ROWS}:padding=3:color=0x666666", "-q:v", "4",
                    str(an / "sheets" / f"big-{p}.jpg")], check=True)
(an / "big-index.txt").write_text("\n".join(idx) + "\n")
print(n, "events")
