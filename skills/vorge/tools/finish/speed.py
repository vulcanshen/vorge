"""整支加速:把原速版做成 plan 的 delivery_speed 倍,聲音的音高不變。

用法:python3 -I speed.py <原速版.mp4> <成品.mp4> <倍數> [字幕.srt …]

- 畫面用 setpts、聲音用 atempo(保持音高);倍數要在 0.5 到 2 之間。
- 原速版裡的章節,時間除以倍數寫進成品;片名與說明照搬。
- 後面給的每個 .srt 另存一份 <原檔名>.x<倍數>.srt,每條的起訖除以倍數;印出加速後最短的一條停多久。
- 聲音重新壓過,響度與真實峰值要對成品再量一次(收工清單第 5 項)。
"""
import json
import re
import subprocess
import sys
from pathlib import Path


def stamp(sec):
    ms = int(round(sec * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def srt(path, k):
    pat = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+) --> (\d+):(\d+):(\d+)[,.](\d+)")
    shortest = None

    def conv(m):
        nonlocal shortest
        v = [int(x) for x in m.groups()]
        a = (v[0] * 3600 + v[1] * 60 + v[2] + v[3] / 1000) / k
        b = (v[4] * 3600 + v[5] * 60 + v[6] + v[7] / 1000) / k
        shortest = b - a if shortest is None else min(shortest, b - a)
        return f"{stamp(a)} --> {stamp(b)}"

    out = path.with_name(f"{path.stem}.x{k:g}.srt")
    out.write_text(pat.sub(conv, path.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"{out}:最短的一條停 {shortest:.2f} 秒" if shortest is not None else f"{out}:沒有找到時間")


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    src, dst, k = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3])
    if not 0.5 <= k <= 2:
        sys.exit("倍數要在 0.5 到 2 之間")
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_chapters", "-show_format", "-of", "json", str(src)],
                                     capture_output=True, text=True, check=True).stdout)
    meta = [";FFMETADATA1"]
    for key in ("title", "comment"):
        v = info["format"].get("tags", {}).get(key)
        if v:
            meta.append(f"{key}=" + re.sub(r"([=;#\\\n])", r"\\\1", v))
    for c in info.get("chapters", []):
        meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(round(float(c['start_time']) / k * 1000))}",
                 f"END={int(round(float(c['end_time']) / k * 1000))}", "title=" + re.sub(r"([=;#\\\n])", r"\\\1", c.get("tags", {}).get("title", ""))]
    mf = dst.with_suffix(".ffmeta")
    mf.write_text("\n".join(meta) + "\n", encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-i", str(mf), "-map", "0:v", "-map", "0:a?",
                    "-map_metadata", "1", "-map_chapters", "1", "-vf", f"setpts=PTS/{k}", "-af", f"atempo={k}",
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)], check=True)
    mf.unlink()
    a = float(info["format"]["duration"])
    b = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(dst)],
                             capture_output=True, text=True, check=True).stdout)
    print(f"{dst}:原速 {a:.1f} 秒 → {k:g} 倍 {b:.1f} 秒(應為 {a / k:.1f}),章節 {len(info.get('chapters', []))} 個")
    for p in sys.argv[4:]:
        srt(Path(p), k)


main()
