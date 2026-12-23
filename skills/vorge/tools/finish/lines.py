"""逐句出聲檢查:成品裡每一句旁白該出聲的時候都有聲音、跟旁白單獨那一軌對得上、沒有被切掉或錯開。
每一版都用它,不做整片聽寫(收工清單第 9 項)。

用法:<有 numpy 的 python> -I lines.py <成品.mp4> --voice <原速旁白.wav> --plan <voice-plan.json> [--speed 1.25]

- <成品>:要交的那一份(加速、配樂都做完)。
- --voice:旁白單獨一軌,原速(screen-film/mix.py 暫存資料夾裡的 voice.wav)。
- --plan:給 mix.py 的那一份 [[第幾秒, "那一句的 wav"], …](原速)。
- --speed:plan 的 delivery_speed,沒加速就是 1。

做法:旁白那一軌照 --speed 加速,跟成品的聲音每 0.05 秒算一次大小。旁白在出聲的那些時間點,
成品的大小 ÷ 旁白的大小,整片取中位數當「成品把旁白放大了幾倍」。每一句看三件事:
  1. 有聲音:這一句出聲的時間點裡,成品比「旁白 × 那個倍數」小 6 dB 以上的不能超過 10%(切掉、漏混的會整段掉下去)。
  2. 對得上:成品跟旁白的大小起伏,錯開最多 1 格(0.05 秒);相關係數至少 0.8。
  3. 長度:這一句在旁白那一軌出聲的長度,跟那一句的 wav 加速後自己出聲的長度差不超過 0.15 秒。兩邊用同一個量法:
     比「這一句自己的峰值」低 30 dB 以內算出聲(跟旁白修靜音的門檻一樣以每一句為準)。不拿 wav 的檔案長度比:
     修靜音會刻意留頭尾的空白和低 30～34 dB 的尾音;用整條旁白的門檻,比較小聲的句子尾音會被算成沒出聲。
抓不到的:念錯字、念法不對(要聽寫)。旁白那一軌本身錯了也抓不到(它就是拿來比的標準)。
有一句沒過,結束碼是 1。要 ffmpeg 與 numpy(Vorge 的環境是 ~/.vorge/venv/bin/python)。
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

SR, WIN = 16000, 0.05
LOW_DB, LOW_SHARE, MIN_CORR, MAX_LAG, LEN_TOL = 6.0, 0.10, 0.8, 1, 0.15

ap = argparse.ArgumentParser()
ap.add_argument("film")
ap.add_argument("--voice", required=True)
ap.add_argument("--plan", required=True)
ap.add_argument("--speed", type=float, default=1.0)
A = ap.parse_args()
k = A.speed


def pcm(path, af=""):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-af", (af + "," if af else "") + f"aresample={SR}",
                        "-ac", "1", "-f", "f32le", "-"], capture_output=True)
    if r.returncode:
        sys.exit(f"讀不到聲音:{path}\n{r.stderr.decode()[-800:]}")
    return np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64)


def rms(a):
    n = int(SR * WIN)
    a = a[: len(a) // n * n].reshape(-1, n)
    return np.sqrt((a ** 2).mean(axis=1))


def wav_len(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                capture_output=True, text=True).stdout)


def voiced(r):
    """比這一段自己最大聲低 30 dB 以內的第一格到最後一格,幾秒。"""
    i = np.nonzero(r > max(r.max() * 10 ** (-30 / 20), 1e-4))[0] if len(r) else []
    return (i[-1] - i[0] + 1) * WIN if len(i) else 0.0


film = rms(pcm(A.film))
voice = rms(pcm(A.voice, f"atempo={k:g}" if k != 1 else ""))
n = min(len(film), len(voice))
film, voice = film[:n], voice[:n]
on = voice > max(voice.max() * 10 ** (-30 / 20), 1e-4)       # 旁白在出聲的時間點(比最大聲低 30 dB 以內)
gain = float(np.median(film[on] / voice[on]))
print(f"成品把旁白放大 {20 * np.log10(gain):+.1f} dB(旁白出聲的 {on.sum()} 個時間點取中位數);每 {WIN} 秒算一次")

plan = json.loads(Path(A.plan).read_text())
bad = 0
for at, wav in plan:
    name = Path(wav).stem
    want = wav_len(wav) / k
    a = int(at / k / WIN)
    b = min(n, int((at / k + want) / WIN) + 1)
    seg = np.arange(a, b)
    mine = seg[on[seg]] if len(seg) else seg
    msg = []
    if len(mine) < 4:
        print(f"  ✗ {name:14} {at / k:7.2f} 秒:旁白那一軌在這裡幾乎沒有聲音(先查 voice.wav 與 plan)")
        bad += 1
        continue
    low = film[mine] < gain * voice[mine] * 10 ** (-LOW_DB / 20)
    share = float(low.mean())
    if share > LOW_SHARE:
        msg.append(f"成品小了 {LOW_DB:g} dB 以上的時間佔 {share:.0%}")
    lo, hi = max(a - 10, 0), min(b + 10, n)
    fv, vv = film[lo:hi], voice[lo:hi]      # 不取對數:取對數會把句子前後空檔裡的配樂放大,蓋過講話的起伏
    lags = range(-6, 7)
    cs = [np.corrcoef(fv[max(L, 0): len(fv) + min(L, 0)], vv[max(-L, 0): len(vv) + min(-L, 0)])[0, 1] for L in lags]
    best = int(np.nanargmax(cs))
    lag, corr = list(lags)[best], cs[best]
    if abs(lag) > MAX_LAG:
        msg.append(f"錯開 {lag * WIN * 1000:+.0f} 毫秒")
    if corr < MIN_CORR:
        msg.append(f"起伏對不上(相關 {corr:.2f})")
    span = voiced(voice[a:b])
    # 先補 1 秒靜音再加速、再切格,跟它在整條旁白裡的情況一樣:不補的話,atempo 在檔案結尾會少送最後一小段,
    # 不滿一格的最後一段也會被切掉;結尾若有一點過門檻的聲音,兩邊就差出中間整段安靜的尾音(遇過差 0.4 秒)。
    own = voiced(rms(pcm(wav, "apad=pad_dur=1" + (f",atempo={k:g}" if k != 1 else ""))))
    if abs(span - own) > LEN_TOL + 2 * WIN:
        msg.append(f"出聲 {span:.2f} 秒,那一句加速後自己出聲 {own:.2f} 秒")
    mark = "✗" if msg else "✓"
    bad += bool(msg)
    print(f"  {mark} {name:14} {at / k:7.2f} 秒 長 {want:5.2f} 秒 小掉的 {share:4.0%} 錯開 {lag * WIN * 1000:+4.0f} 毫秒 相關 {corr:.2f}"
          + ("  ← " + ";".join(msg) if msg else ""))
print(f"{len(plan)} 句,{bad} 句沒過" if bad else f"{len(plan)} 句都過了")
sys.exit(1 if bad else 0)
