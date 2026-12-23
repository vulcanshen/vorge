"""排配樂:片子做好(要加速的也加速完)之後,照成品的長度把配樂排上去,旁白出聲時壓低,整體響度調好。
配樂的聲音不經過任何變速。

用法:<有 numpy 的 python> -I music.py <成品(還沒配樂).mp4> <輸出.mp4> --voice <原速旁白.wav> --music <配樂.wav>
        [--theme <theme.json>] [--speed 1.25] [--lufs -16] [--tp -1.5] [--work 暫存資料夾]

- <成品(還沒配樂)>:旁白與提示音已經混好的片子。有 delivery_speed 時是 speed.py 加速後的那一份。
- --voice:旁白單獨一軌,原速、從第 0 秒算起(screen-film/mix.py 暫存資料夾裡的 voice.wav)。只拿來觸發壓低配樂,
  成品裡聽不到這一軌;工具照 --speed 把它加速,對上成品。
- --music:配樂錄音(theme 的 audio.music.recording),或照成品長度合成好的配樂。比成品短就一份接一份排,不交叉淡化
  (檔案本身頭尾要接得起來);取樣率不同只轉取樣率。
- --theme:讀 audio.music 的 below_narration_db、duck、fade_in_seconds、fade_out_frames;沒寫的用 themes/neutral.json
  的值。時間都是原速的,換到成品時除以 --speed;fade_out_frames 用片子的每秒格數換成秒(加速不改每秒格數)。
- --speed:plan 的 delivery_speed,沒加速就是 1。
- --lufs、--tp:plan 的 sound.loudness。

印出收工清單要的四件事:配樂軌長度跟成品差幾格、配樂經過哪些處理(沒有變速)、每段旁白期間配樂比旁白低多少、
成品的響度與真實峰值。有一件沒過,結束碼是 1(輸出檔照樣寫出來)。
暫存檔放 --work(預設輸出旁邊的 music-work/)。要 ffmpeg 與 numpy(Vorge 的環境是 ~/.vorge/venv/bin/python)。
"""
import argparse
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

NEUTRAL = Path(__file__).resolve().parents[2] / "themes" / "neutral.json"

ap = argparse.ArgumentParser()
ap.add_argument("film")
ap.add_argument("out")
ap.add_argument("--voice", required=True)
ap.add_argument("--music", required=True)
ap.add_argument("--theme")
ap.add_argument("--speed", type=float, default=1.0)
ap.add_argument("--lufs", type=float, default=-16.0)
ap.add_argument("--tp", type=float, default=-1.5)
ap.add_argument("--work")
A = ap.parse_args()
if not 0.5 <= A.speed <= 2:
    sys.exit("--speed 要在 0.5 到 2 之間")

base = json.loads(NEUTRAL.read_text())["audio"]["music"]
mine = (json.loads(Path(A.theme).read_text()).get("audio") or {}).get("music") or {} if A.theme else {}
M = {**base, **{k: v for k, v in mine.items() if v is not None}}
DUCK = {**base["duck"], **(mine.get("duck") or {})}
out = Path(A.out)
WORK = Path(A.work) if A.work else out.parent / "music-work"
WORK.mkdir(parents=True, exist_ok=True)


def run(args):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"失敗:{' '.join(str(a) for a in args[:6])}…\n{r.stderr[-1500:]}")
    return r


def lufs(path):
    err = run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"]).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])


def rms_windows(path, sr=48000, win=0.1):
    with wave.open(str(path)) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
        a = a.reshape(-1, w.getnchannels()).mean(axis=1)
    n = int(sr * win)
    a = a[: len(a) // n * n].reshape(-1, n)
    return np.sqrt((a ** 2).mean(axis=1))


v = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                    "-show_entries", "format=duration", "-of", "json", A.film]).stdout)
dur = float(v["format"]["duration"])
a, b = v["streams"][0]["r_frame_rate"].split("/")
fps = float(a) / float(b)
k = A.speed
fade_in = M["fade_in_seconds"] / k
fade_out = M["fade_out_frames"] / fps / k

# 1. 觸發:旁白加速成成品的速度,補滿或切齊成品長度。聽不到它。
key = WORK / "key.wav"
tempo = f"atempo={k:g}," if k != 1 else ""
run(["ffmpeg", "-y", "-v", "error", "-i", A.voice, "-af",
     f"{tempo}aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}", key])

# 2. 配樂:一份接一份排到成品長度。只轉取樣率,不變速。
raw = WORK / "music-raw.wav"
run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", A.music, "-af",
     f"aresample=48000,aformat=channel_layouts=stereo,atrim=0:{dur:.3f}", "-t", f"{dur:.3f}", raw])

# 3. 壓之前的底:配樂整軌比加速後的旁白整軌低 below_narration_db;淡入淡出;旁白出聲時壓低。
gain = lufs(key) - M["below_narration_db"] - lufs(raw)
bed = WORK / "music.wav"
chain = (f"volume={gain:.2f}dB,afade=t=in:st=0:d={fade_in:.3f},afade=t=out:st={max(dur - fade_out, 0):.3f}:d={fade_out:.3f}")
duck = (f"sidechaincompress=threshold={DUCK['threshold']}:ratio={DUCK['ratio']}:attack={DUCK['attack_ms']}"
        f":release={DUCK['release_ms']}")
# sidechaincompress 在輸入結束時會少吐最後幾塊,長度每次跑都不一樣(2026-12-23 同一個指令連跑 6 次:50.77～51.00 秒,
# 成品 51.00 秒):兩條輸入都補長 1 秒再壓,壓完剪成成品的長度。
pad = f"apad=whole_dur={dur + 1:.3f}"
run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-i", key, "-filter_complex",
     f"[0:a]{chain},{pad}[m];[1:a]{pad}[k];[m][k]{duck},atrim=0:{dur:.3f}[d]", "-map", "[d]", bed])

# 4. 跟片子原本的聲音(旁白加提示音)相加,再兩段式調響度(多壓 0.2 dB:壓成 AAC 後真實峰值會多一點)。
mix, loud = WORK / "mix.wav", WORK / "loud.wav"
run(["ffmpeg", "-y", "-v", "error", "-i", A.film, "-i", bed, "-filter_complex",
     "[0:a]aresample=48000,aformat=channel_layouts=stereo[f];[f][1:a]amix=inputs=2:normalize=0:duration=first:dropout_transition=0[o]",
     "-map", "[o]", mix])
target = f"I={A.lufs}:TP={A.tp - 0.2}:LRA=20"
m1 = json.loads(re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", run(["ffmpeg", "-nostats", "-i", mix, "-af",
                            f"loudnorm={target}:print_format=json", "-f", "null", "-"]).stderr)[-1])
r2 = run(["ffmpeg", "-y", "-nostats", "-i", mix, "-af",
          f"loudnorm={target}:measured_I={m1['input_i']}:measured_TP={m1['input_tp']}:measured_LRA={m1['input_lra']}"
          f":measured_thresh={m1['input_thresh']}:offset={m1['target_offset']}:linear=true:print_format=summary",
          "-ar", "48000", loud])
mode = "線性" if re.search(r"Normalization Type:\s*Linear", r2.stderr) else "動態"
run(["ffmpeg", "-y", "-v", "error", "-i", A.film, "-i", loud, "-map", "0:v", "-map", "1:a", "-map_metadata", "0",
     "-map_chapters", "0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])

# 5. 收工要的四件事
bad = []
with wave.open(str(bed)) as w:
    bed_len = w.getnframes() / w.getframerate()
off = abs(bed_len - dur) * fps
print(f"配樂軌 {bed_len:.3f} 秒,成品 {dur:.3f} 秒,差 {off:.1f} 格" + ("" if off <= 1 else "  ← 沒過(要在 1 格內)"))
bad += [] if off <= 1 else ["長度"]
print(f"配樂經過的處理:轉取樣率、一份接一份排、音量 {gain:+.1f} dB、淡入 {fade_in:.2f} 秒、淡出 {fade_out:.2f} 秒、"
      f"旁白出聲時壓低({DUCK['threshold']}/{DUCK['ratio']}/{DUCK['attack_ms']}/{DUCK['release_ms']});沒有變速")
kv, km = rms_windows(key), rms_windows(bed)
n = min(len(kv), len(km))
talk = kv[:n] > DUCK["threshold"]
segs, start = [], None
for i, t in enumerate(list(talk) + [False]):
    if t and start is None:
        start = i
    elif not t and start is not None:
        if i - start >= 5:
            segs.append((start, i))
        start = None
gaps = []
for s, e in segs:
    pv = (kv[s:e] ** 2).mean()
    pm = max((km[s:e] ** 2).mean(), 1e-12)
    gaps.append(10 * np.log10(pv / pm))
need = M["below_narration_db"]
if gaps:
    low = [g for g in gaps if g < need]
    print(f"旁白出聲的 {len(gaps)} 段裡,配樂比旁白低 {min(gaps):.1f} 到 {max(gaps):.1f} dB(中位 {np.median(gaps):.1f});"
          f"要求至少 {need:g} dB" + (f"  ← {len(low)} 段沒過" if low else ""))
    bad += ["壓低"] if low else []
else:
    print("觸發軌裡找不到旁白出聲的段落(--voice 給對了嗎?)")
    bad.append("旁白")
err = run(["ffmpeg", "-nostats", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
li = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])
tp = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err)[-1])
ok = abs(li - A.lufs) <= 0.5 and tp <= A.tp
print(f"成品響度 {li:.1f} LUFS(目標 {A.lufs:g} ±0.5)、真實峰值 {tp:.1f} dBFS(上限 {A.tp:g});調響度用{mode}的方式"
      + ("" if ok else "  ← 沒過"))
bad += [] if ok else ["響度"]
print("輸出", out)
sys.exit(1 if bad else 0)
