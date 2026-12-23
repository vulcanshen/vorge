"""錄影的格(畫面有變才有一格)→ 固定影格率的影片,加一份逐格的紀錄。

usage: python3 -I resample.py <parts.json> <out.mp4> <track.json>

parts.json:
  { "fps": 30, "crf": 16,
    "parts": [ { "rec": "錄影的資料夾(裡面有 shots/ 與 log.json)", "from": 8.1, "to": 12.3, "speed": 1 } ] }
  一段一段照順序接;from/to 是錄影裡的秒數,speed 是幾倍速。沒列進來的時間就是剪掉。
  哪裡快轉、哪裡剪掉由寫 parts 的人決定(可以照 log 的 marks 查秒數),這支不猜。

做法:每個輸出格換算回錄影的時間,取「不晚於它的最後一張」。影片用格子原本的大小(鏡頭要推近才不會糊)。

track.json(座標都是頁面的像素,跟 log.json 一樣;要換成版面上的像素自己乘):
  { fps, frames, size: [影片的寬, 高], view: {width, height},
    cursor: [[x, y] 每格], speed: [每格的倍速,不到 1.05 記 0],
    clicks: [[第幾格, x, y]], marks: [{name, frame, box?}], parts: [每段從第幾格開始] }
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

spec = json.load(open(sys.argv[1], encoding="utf-8"))
out, track = Path(sys.argv[2]), Path(sys.argv[3])
FPS = spec.get("fps", 30)
fr = lambda s: int(round(s * FPS))
parts = spec["parts"]
logs = [json.loads((Path(p["rec"]) / "log.json").read_text()) for p in parts]
starts, f = [], 0
for p in parts:
    starts.append(f)
    f += fr((p["to"] - p["from"]) / p.get("speed", 1))
D = f


def at(i, t):
    p = parts[i]
    return starts[i] + fr((min(max(t, p["from"]), p["to"]) - p["from"]) / p.get("speed", 1))


frames, cursor, speed = [], [], []
for j in range(D):
    i = max(q for q in range(len(parts)) if starts[q] <= j)
    p, lg = parts[i], logs[i]
    sp = p.get("speed", 1)
    ms = (p["from"] + (j - starts[i]) / FPS * sp) * 1000
    shot = [x for x in lg["frames"] if x["t"] <= ms]
    frames.append((Path(p["rec"]) / "shots" / (shot[-1] if shot else lg["frames"][0])["src"]).resolve())
    cur = [c for c in lg["cursor"] if c["t"] <= ms]
    c = cur[-1] if cur else lg["cursor"][0]
    cursor.append([c["x"], c["y"]])
    speed.append(sp if sp > 1.05 else 0)
clicks, marks = [], []
for i, (p, lg) in enumerate(zip(parts, logs)):
    for c in lg["clicks"]:
        if p["from"] <= c["t"] / 1000 <= p["to"]:
            clicks.append([at(i, c["t"] / 1000), c["x"], c["y"]])
    for m in lg["marks"]:
        if p["from"] <= m["t"] / 1000 <= p["to"]:
            marks.append({"name": m["name"], "frame": at(i, m["t"] / 1000), **({"box": m["box"]} if "box" in m else {})})
# 格子可以是 jpg 或 png(桌面程式由 app 自己截圖時多半是 png),但同一支要同一種:ffmpeg 一次只吃一種副檔名
ext = {s.suffix.lower() for s in frames}
if len(ext) > 1:
    sys.exit(f"錄影的格副檔名不只一種:{sorted(ext)};先轉成同一種")
ext = ext.pop()
with tempfile.TemporaryDirectory() as d:
    for j, src in enumerate(frames):
        os.symlink(src, f"{d}/f_{j:05d}{ext}")
    out.parent.mkdir(parents=True, exist_ok=True)
    # 寬高要是偶數;其他不動
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{d}/f_%05d{ext}", "-vf", "crop=trunc(iw/2)*2:trunc(ih/2)*2",
                        "-c:v", "libx264", "-crf", str(spec.get("crf", 16)), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-1500:])
size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(out)],
                      capture_output=True, text=True).stdout.strip().split(",")
track.write_text(json.dumps({"fps": FPS, "frames": D, "size": [int(size[0]), int(size[1])], "view": logs[0]["view"], "cursor": cursor,
                             "speed": speed, "clicks": clicks, "marks": marks, "parts": starts}, separators=(",", ":")), encoding="utf-8")
print(f"{out}: {D} 格({D / FPS:.1f} 秒),{size[0]}x{size[1]};{len(clicks)} 次點擊,{len(marks)} 個標記")
