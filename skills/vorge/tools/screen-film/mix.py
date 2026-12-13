"""聲音與成品:把每句旁白放到指定的秒數,可加配樂,接上畫面,整體響度調好,寫入章節與說明。

usage: python3 -I mix.py <畫面.mp4> <成品.mp4> --plan <voice-plan.json> [--music <music.wav>] [--chapters <chapters.txt>]
                         [--title 片名] [--comment 說明(例:旁白為 AI 合成語音)] [--work 暫存資料夾]
                         [--voice-db -21] [--music-db 15] [--lufs -16] [--tp -1.5]

voice-plan.json:[[第幾秒, "那一句的 wav"], …]。chapters.txt:一行一章「秒數 名稱」,第一行從 0 開始。
做法:每句的平均音量先拉到 voice-db 附近(最多加減 8 dB);配樂比旁白低 music-db,講話時再自動壓低、沒人講話時浮上來。
**沒給 --music 就沒有配樂**,會印出來。原本的畫面檔與 wav 都不改;暫存檔放在 --work(預設成品旁邊的 mix-work/)。
需要:ffmpeg,以及 Vorge 裝的 ffmpeg-skill(VORGE_TOOLS 可以改位置)。
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("final")
ap.add_argument("--plan", required=True)
for k in ("music", "chapters", "title", "comment", "work"):
    ap.add_argument("--" + k)
for k, v in (("voice-db", -21.0), ("music-db", 15.0), ("lufs", -16.0), ("tp", -1.5)):
    ap.add_argument("--" + k, type=float, default=v)
A = ap.parse_args()
SKILL = Path(os.environ.get("VORGE_TOOLS") or Path.home() / ".vorge/tools") / "ffmpeg-skill/scripts"
video, final = Path(A.video), Path(A.final)
WORK = Path(A.work) if A.work else final.parent / "mix-work"
WORK.mkdir(parents=True, exist_ok=True)
plan = json.loads(Path(A.plan).read_text())


def run(args):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"失敗:{' '.join(str(a) for a in args[:5])}…\n{(r.stderr or r.stdout)[-1500:]}")
    return r


def skill(name, *args):
    j = json.loads(run([sys.executable, SKILL / f"{name}.py", *args, "--overwrite", "--json-brief"]).stdout)
    print(f"  {name}: {j.get('status')},verified={j.get('verified')}")


dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video]).stdout)
inputs, filters, labels = [], [], []
for k, (at, wav) in enumerate(plan):
    mean = float(re.search(r"mean_volume: (-?[\d.]+) dB", run(["ffmpeg", "-v", "info", "-i", wav, "-af", "volumedetect", "-f", "null", "-"]).stderr).group(1))
    db = max(-8.0, min(8.0, A.voice_db - mean))
    ms = int(round(at * 1000))
    inputs += ["-i", wav]
    filters.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=mono,volume={db:.2f}dB,adelay={ms}|{ms}[a{k}]")
    labels.append(f"[a{k}]")
filters.append(f"{''.join(labels)}amix=inputs={len(plan)}:normalize=0:dropout_transition=0,apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[mix]")
(WORK / "filter.txt").write_text(";\n".join(filters), encoding="utf-8")
voice, track = WORK / "voice.wav", WORK / "track.wav"
run(["ffmpeg", "-y", "-v", "error", *inputs, "-/filter_complex", WORK / "filter.txt", "-map", "[mix]", "-ac", "2", "-ar", "48000", voice])
print("音軌排好:", len(plan), "句旁白")
if A.music:
    lufs = lambda f: float(json.loads(run([sys.executable, SKILL / "loudness.py", f, "--measure-only", "--json"]).stdout)["measured"]["input_i"])
    gain = (lufs(voice) - A.music_db) - lufs(A.music)
    run(["ffmpeg", "-y", "-v", "error", "-i", voice, "-i", A.music, "-filter_complex",
         f"[0:a]asplit=2[v][key];[1:a]volume={gain:.2f}dB[m];[m][key]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=700[duck];[v][duck]amix=inputs=2:normalize=0:dropout_transition=0[out]",
         "-map", "[out]", "-ac", "2", "-ar", "48000", track])
    print(f"加上配樂:配樂調 {gain:+.1f} dB(比旁白低 {A.music_db:.0f} dB,講話時再壓低)")
else:
    track = voice
    print("沒有配樂(沒給 --music)")
a, b = WORK / "with-audio.mp4", WORK / "loud.mp4"
skill("audio", video, "--replace", track, "-o", a)
# 壓成 AAC 之後真實峰值會多零點一到零點幾 dB(做過的一支:目標 -1.5,成品量到 -1.4),所以這裡多壓 0.2
skill("loudness", a, "-I", str(A.lufs), "--tp", str(A.tp - 0.2), "-o", b)
meta = []
for k in ("chapters", "title", "comment"):
    if getattr(A, k):
        meta += ["--" + k, getattr(A, k)]
if meta:
    skill("metadata", b, *meta, "-o", final)
    b.unlink()
else:
    b.replace(final)
a.unlink()
print("輸出", final)
