"""The finished state of each board: one frame just before every change at least <minshare> big. usage: before.py <video> <an_dir> [minshare=0.1]"""
import subprocess, sys
from pathlib import Path
v, an = sys.argv[1], Path(sys.argv[2]); ms = float(sys.argv[3]) if len(sys.argv) > 3 else 0.1
ts = [float(l.split("\t")[0]) for l in open(an / "events.tsv").read().splitlines()[1:] if l.split("\t")[3] != "local" or float(l.split("\t")[4]) >= ms]
ts = [t for i, t in enumerate(ts) if t > 3 and (i == 0 or t - ts[i - 1] > 4)]
tmp = an / "before"; tmp.mkdir(exist_ok=True); (an / "sheets").mkdir(exist_ok=True)
for i, t in enumerate(ts):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t - 0.3:.3f}", "-i", v, "-frames:v", "1", "-vf", "scale=512:288", "-q:v", "4", str(tmp / f"{i:03d}.jpg")], check=True)
for p in range((len(ts) + 29) // 30):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-start_number", str(p * 30), "-i", str(tmp / "%03d.jpg"), "-frames:v", "1", "-vf", "tile=5x6:padding=3:color=0x666666", "-q:v", "4", str(an / "sheets" / f"before-{p}.jpg")], check=True)
(an / "before-index.txt").write_text("\n".join(f"#{i} {t - 0.3:.1f}" for i, t in enumerate(ts)) + "\n")
print(len(ts))
