"""錄完自己檢查用:每個有框的標記,取「記下之後過一下」的那一格,畫上框、裁出框周圍一圈,排成一張總表。
一眼看出:框有沒有對到東西、框是不是只框到字沒框到整塊、記下之後馬上被下一步蓋住的(框在畫面上停不到一秒)。

usage: python3 -I marksheet.py <錄影的資料夾> <輸出.png> [記下之後幾毫秒,預設 1000]
需要:ffmpeg、magick。
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

rec, out = Path(sys.argv[1]), Path(sys.argv[2])
after = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
log = json.loads((rec / "log.json").read_text())
marks = [m for m in log["marks"] if "box" in m]
if not marks:
    sys.exit("這段錄影沒有帶框的標記")
first = rec / "shots" / log["frames"][0]["src"]
fw = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width", "-of", "csv=p=0", str(first)],
                        capture_output=True, text=True).stdout.strip())
k = fw / log["view"]["width"]   # 格子的像素 ÷ 頁面的像素:從第一格量,不照設定算
with tempfile.TemporaryDirectory() as d:
    tiles = []
    for n, m in enumerate(marks):
        shot = [f for f in log["frames"] if f["t"] <= m["t"] + after] or log["frames"][:1]
        b = m["box"]
        x, y, w, h = (round(v * k) for v in (b["x"], b["y"], b["w"], b["h"]))
        pad = round(90 * k)
        cx, cy = max(0, x - pad), max(0, y - pad)
        tile = f"{d}/{n:03d}.png"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(rec / "shots" / shot[-1]["src"]), "-vf",
                            f"drawbox=x={x}:y={y}:w={w}:h={h}:color=red:t={max(2, round(3 * k))},"
                            f"crop=min(iw-{cx}\\,{w + 2 * pad}):min(ih-{cy}\\,{h + 2 * pad}):{cx}:{cy}", "-frames:v", "1", tile], capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr[-800:])
        tiles.append(tile)
    r = subprocess.run(["magick", "montage", *tiles, "-tile", "3x", "-geometry", "620x300>+8+8", "-background", "#222", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-800:])
print(out, len(marks), "個框;格子是頁面的", round(k, 3), "倍。由左到右、由上到下:")
for n, m in enumerate(marks, 1):   # 名字印在這裡,不畫在圖上(畫字要靠機器上的字型,不一定有)
    print(f"  {n}. {m['name']}  {m['t'] / 1000:.1f}s 後 {after}ms" + ("  (框收進畫面過)" if m.get("clipped") else ""))
for w in log.get("warnings", []):
    print("  錄的時候的警告:", w)
