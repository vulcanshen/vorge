"""測試片:從錄影到成品整條跑一次,記下每一步花多久,存一筆紀錄,跟這台機器上一次比。

usage: python3 -I bench.py --narration <旁白資料夾> --whisper-python <python>
                           [--formula <formula.json>] [--speed 1.25] [--scenes] [--dictate] [--work <資料夾>] [--note <備註>]

  --narration       旁白合成工具念好的測試旁白:工作目錄(裡面有 final/ 與 takes/timing.tsv)或 final/ 本身。
                    稿子是這個資料夾的 narration.json。旁白合成的時間不在這裡量,從 takes/timing.tsv 讀。
  --whisper-python  有 whisper、pypinyin、soundfile 的 python(量逐字時間用,加 --dictate 時也拿來整片聽寫)。
  --formula         用這份配方的 theme.json(顏色、字型、配方的配樂);不給就用 themes/neutral.json、配樂用合成的一段。
  --speed           整支加速的倍數(plan 的 delivery_speed)。
  --scenes          另外一場一場算畫面(hyperframes render --start/--end),量分場算的速度。
  --dictate         另外量整片聽寫(預設不做這一步,收工清單第 9 項用逐句出聲檢查)。
  --work            放中間檔的資料夾;不給就開一個暫存資料夾,跑完留著(印出位置)。

每一步的紀錄:<work>/timing.tsv(跟 ../timing/step.sh 同格式)、<work>/logs/<步驟>.log。
整次的紀錄:~/.vorge/bench/runs.jsonl 加一行(日期、機器、Vorge 版本、配方與版本、每一步秒數)。
不量的:代理想事情、跟使用者來回的時間;旁白合成(在旁白合成工具那邊量,這裡只讀它的紀錄)。
需要:~/.vorge/bin/node-hyperframes、~/.vorge/bin/hyperframes、vhs、ffmpeg、~/.vorge/venv/bin/python(numpy)。
"""
import argparse
import datetime
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
HOME = Path.home()
NODE = HOME / ".vorge/bin/node-hyperframes"
HF = HOME / ".vorge/bin/hyperframes"
NUMPY_PY = HOME / ".vorge/venv/bin/python"
RECORDS = HOME / ".vorge/bench/runs.jsonl"
SAY = {
    "spoken": "量旁白每個字的時間",
    "record-browser": "錄瀏覽器",
    "record-terminal": "錄終端機",
    "schedule": "排時間表",
    "resample": "錄影照時間表取格",
    "page": "組頁面(含剪終端機)",
    "render": "算畫面",
    "mix": "混旁白",
    "speed": "整支加速",
    "music": "排配樂、調響度",
    "lines": "逐句出聲檢查",
    "dictate": "整片聽寫",
    "scenes": "一場一場算畫面(合計)",
}

p = argparse.ArgumentParser(description="測試片的測量")
p.add_argument("--narration", required=True)
p.add_argument("--whisper-python", required=True)
p.add_argument("--formula")
p.add_argument("--speed", type=float, default=1.25)
p.add_argument("--scenes", action="store_true")
p.add_argument("--dictate", action="store_true")
p.add_argument("--work")
p.add_argument("--note", default="")
a = p.parse_args()

for tool in (NODE, HF, NUMPY_PY):
    if not tool.exists():
        sys.exit(f"找不到 {tool}:先照 Vorge 的安裝步驟裝好")
for tool in ("vhs", "ffmpeg", "ffprobe"):
    if not shutil.which(tool):
        sys.exit(f"找不到 {tool}")

src = Path(a.narration).expanduser().resolve()
final = src / "final" if (src / "final" / "narration.json").exists() else src
if not (final / "narration.json").exists() or not (final / "picks.json").exists():
    sys.exit(f"{src} 裡找不到 narration.json 與 picks.json(要旁白合成工具的工作目錄或它的 final/)")
timing_tsv = next((t for t in (src / "takes" / "timing.tsv", final / "takes" / "timing.tsv") if t.exists()), None)

work = Path(a.work).expanduser().resolve() if a.work else Path(tempfile.mkdtemp(prefix="vorge-bench-"))
work.mkdir(parents=True, exist_ok=True)
(work / "logs").mkdir(exist_ok=True)
narr = work / "narration"
if narr.exists():
    sys.exit(f"{narr} 已經有東西:換一個 --work")
shutil.copytree(final, narr, ignore=shutil.ignore_patterns("spoken.json"))

theme_p = TOOLS.parent / "themes" / "neutral.json"
formula = {"name": "neutral", "version": None}
if a.formula:
    fp = Path(a.formula).expanduser().resolve()
    fj = json.loads(fp.read_text())
    formula = {"name": fj.get("name", fp.parent.name), "version": fj.get("version")}
    if (fp.parent / "theme.json").exists():
        theme_p = fp.parent / "theme.json"
theme = json.loads(theme_p.read_text())
music = None
rec = (theme.get("audio", {}).get("music") or {}).get("recording")
if rec:
    m = Path(rec) if Path(rec).is_absolute() else theme_p.parent / rec
    music = m if m.exists() else None
if music is None:   # 沒有配方的配樂:合成一段 16 秒、頭尾接得起來的聲音(不算時間)
    music = work / "loop.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    "aevalsrc=0.10*sin(2*PI*220*t)*(0.6+0.4*sin(2*PI*0.25*t))+0.06*sin(2*PI*330*t):s=48000:d=16",
                    "-ac", "2", str(music)], check=True)

steps, failed = {}, None


def step(name, *cmds, cwd=None):
    """跑一步(可以是好幾個指令),記時間;失敗就停。"""
    global failed
    if failed:
        return False
    t0, start = time.monotonic(), datetime.datetime.now().astimezone()
    print(f"[步驟] {name} 開始 {start:%H:%M:%S}", flush=True)
    code = 0
    with open(work / "logs" / f"{name}.log", "w") as log:
        for c in cmds:
            code = subprocess.run([str(x) for x in c], cwd=cwd, stdout=log, stderr=subprocess.STDOUT).returncode
            if code:
                break
    sec = round(time.monotonic() - t0, 2)
    end = datetime.datetime.now().astimezone()
    with open(work / "timing.tsv", "a") as f:
        f.write(f"{start.isoformat(timespec='seconds')}\t{end.isoformat(timespec='seconds')}\t{sec}\t{code}\t{name}\t"
                + " ; ".join(" ".join(str(x) for x in c) for c in cmds) + "\n")
    steps[name] = sec
    print(f"[步驟] {name} 結束 {end:%H:%M:%S},花 {sec} 秒,結束碼 {code}", flush=True)
    if code:
        failed = name
        tail = (work / "logs" / f"{name}.log").read_text().splitlines()[-15:]
        print("  " + "\n  ".join(tail))
    return code == 0


def dur(f):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                         capture_output=True, text=True).stdout.strip()
    return float(out) if out else 0.0


py = sys.executable
step("spoken", [a.whisper_python, "-I", TOOLS / "spoken/spoken.py", narr])
step("record-browser", [NODE, HERE / "browser.mjs", work / "rec-browser"], cwd=HERE)
(work / "rec-term").mkdir(exist_ok=True)
step("record-terminal", [py, "-I", "-B", TOOLS / "record/tape.py", HERE / "terminal.json", work / "rec-term"], ["vhs", "take.tape"],
     cwd=work / "rec-term")
step("schedule", [py, "-I", "-B", TOOLS / "schedule/schedule.py", HERE / "content.json", "--rec", work / "rec-browser",
                  "--narration", narr / "narration.json", "--spoken", narr / "spoken.json", "-o", work / "timetable.json"])
if not failed:
    tt = json.loads((work / "timetable.json").read_text())
    (work / "parts.json").write_text(json.dumps({"fps": 30, "crf": 16, "parts": tt["runs"][0]["parts"]}))
    (work / "hf" / "media").mkdir(parents=True, exist_ok=True)
step("resample", [py, "-I", "-B", TOOLS / "screen-film/resample.py", work / "parts.json", work / "hf/media/b.mp4", work / "track.json"])
step("page", [py, "-I", "-B", HERE / "film.py", work, narr, "--theme", theme_p])
step("render", [HF, "render", work / "hf", "-o", work / "picture.mp4"])
step("mix", [py, "-I", "-B", TOOLS / "screen-film/mix.py", work / "picture.mp4", work / "orig.mp4", "--plan", work / "voice-plan.json",
             "--chapters", work / "chapters.txt", "--title", "Vorge 測試片", "--work", work / "mix-work"])
step("speed", [py, "-I", "-B", TOOLS / "finish/speed.py", work / "orig.mp4", work / "sped.mp4", a.speed, work / "subs.srt"])
step("music", [NUMPY_PY, "-I", "-B", TOOLS / "finish/music.py", work / "sped.mp4", work / "film.mp4", "--voice", work / "mix-work/voice.wav",
               "--music", music, "--theme", theme_p, "--speed", a.speed])
step("lines", [NUMPY_PY, "-I", "-B", TOOLS / "finish/lines.py", work / "film.mp4", "--voice", work / "mix-work/voice.wav",
               "--plan", work / "voice-plan.json", "--speed", a.speed])
if a.dictate:
    step("dictate", [a.whisper_python, "-I", "-B", HERE / "dictate.py", work / "film.mp4", narr / "narration.json"])
per_scene = {}
if a.scenes and not failed:
    t0 = time.monotonic()
    for s in json.loads((work / "scenes.json").read_text()):
        name = f"scene-{s['id']}"
        step(name, [HF, "render", work / "hf", "--start", f"{s['from'] / 30:.3f}", "--end", f"{s['to'] / 30:.3f}",
                    "-o", work / "scenes" / f"{s['id']}.mp4"])
        per_scene[s["id"]] = {"kind": s["kind"], "seconds_of_film": round((s["to"] - s["from"]) / 30, 2), "render": steps.pop(name, None)}
    steps["scenes"] = round(time.monotonic() - t0, 2)


def sysctl(k):
    return subprocess.run(["sysctl", "-n", k], capture_output=True, text=True).stdout.strip()


def vorge_version():
    for d in [HERE] + list(HERE.parents):
        f = d / ".claude-plugin" / "plugin.json"
        if f.exists():
            return json.loads(f.read_text()).get("version")
    return None


synth = None
if timing_tsv:
    rows = [r.split("\t") for r in timing_tsv.read_text().splitlines() if r.strip()]
    s_sum = sum(float(r[1]) for r in rows if len(r) >= 3)
    v_sum = sum(float(r[2]) for r in rows if len(r) >= 3)
    synth = {"takes": len(rows), "synth_seconds": round(s_sum, 1), "spoken_seconds": round(v_sum, 1),
             "ratio": round(s_sum / v_sum, 2) if v_sum else None}
raw = dur(work / "picture.mp4") if (work / "picture.mp4").exists() else None
fin = dur(work / "film.mp4") if (work / "film.mp4").exists() else None
record = {
    "date": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    "machine": {"chip": sysctl("machdep.cpu.brand_string") or platform.processor(), "cores": int(sysctl("hw.ncpu") or 0),
                "memory_gb": round(int(sysctl("hw.memsize") or 0) / 2 ** 30), "os": platform.mac_ver()[0] or platform.platform()},
    "vorge": vorge_version(), "formula": formula, "speed": a.speed, "note": a.note,
    "film": {"raw_seconds": round(raw, 2) if raw else None, "final_seconds": round(fin, 2) if fin else None, "lines": len(json.loads((narr / "narration.json").read_text())["scenes"])},
    "narration_synth": synth, "steps": steps, "per_scene": per_scene, "failed": failed, "work": str(work),
}
RECORDS.parent.mkdir(parents=True, exist_ok=True)
prev = None
if RECORDS.exists():
    for line in RECORDS.read_text().splitlines():
        r = json.loads(line)
        if r["machine"]["chip"] == record["machine"]["chip"] and r["formula"] == formula and not r.get("failed"):
            prev = r
with open(RECORDS, "a") as f:
    f.write(json.dumps(record, ensure_ascii=False) + "\n")

print()
if failed:
    print(f"在「{failed}」這一步停了;紀錄照樣存了一筆(標失敗)。中間檔:{work}")
    sys.exit(1)
per_min = 60 / fin if fin else 0
print(f"測試片:原速 {raw:.1f} 秒,加速 {a.speed:g} 倍後 {fin:.1f} 秒,{record['film']['lines']} 句旁白")
print(f"機器:{record['machine']['chip']},{record['machine']['cores']} 核,{record['machine']['memory_gb']} GB;Vorge {record['vorge']};配方 {formula['name']}")
print()
print("| 步驟 | 這次(秒) | 每分鐘成品(秒) |" + (" 上次(秒) |" if prev else ""))
print("|---|---:|---:|" + ("---:|" if prev else ""))
total = 0
for k, v in steps.items():
    if k == "scenes":
        continue
    total += v
    last = f" {prev['steps'].get(k, '—')} |" if prev else ""
    print(f"| {SAY.get(k, k)} | {v:.1f} | {v * per_min:.1f} |{last}")
print(f"| **合計** | **{total:.1f}** | **{total * per_min:.1f}** |" + (f" {sum(v for k, v in prev['steps'].items() if k != 'scenes'):.1f} |" if prev else ""))
if "scenes" in steps:
    print(f"| {SAY['scenes']} | {steps['scenes']:.1f} | {steps['scenes'] * per_min:.1f} |" + (f" {prev['steps'].get('scenes', '—')} |" if prev else ""))
if synth:
    print()
    print(f"旁白合成(合成工具的紀錄):{synth['takes']} 個版本,合成 {synth['synth_seconds']} 秒、念出 {synth['spoken_seconds']} 秒,"
          f"念出 1 秒要合成 {synth['ratio']} 秒")
else:
    print("\n旁白合成:旁白資料夾裡沒有 takes/timing.tsv,沒有合成時間")
print(f"\n紀錄:{RECORDS}(第 {len(RECORDS.read_text().splitlines())} 筆);中間檔:{work}")
