"""配樂與提示音的聲音零件:直接算出聲音,不用音色檔、不用模型。需要 numpy。

    import sound
    c = sound.Canvas(片長秒數)
    c.put(sound.mallet(69), 1.0, gain=0.2, pan=-0.3, send=0.4)   # 在第 1 秒放一個音;send 是送進殘響的量
    c.put(sound.whoosh(), 5.0 - 0.65, 0.3)                        # 轉場聲:讓它的最響處落在換段那一刻
    c.duck(0.63)                                                  # 把到目前為止放的東西整個退後(之後放的不受影響)
    c.write("music.wav", fade_in=0.6, fade_out=2.2, peak=0.5)

音高用 MIDI 編號(69 = A4)。調性、速度、和弦進行、每段的份量、哪個提示點配哪個音,都是呼叫者的(風格),不在這裡。
照提示點清單擺聲音時,提示點要對畫面實際變化的那一格,並且跟畫面的動畫常數讀同一份(不要各寫一次)。
每項配一個音時,音的數目要等於項數:比項目少就停下來說缺幾個,不要循環、也不要靜音帶過。
學到的:鐘類的泛音加長殘響加沒有節拍,會被聽成教堂;轉場聲要自己夠大聲,不能靠背景撐。
"""
import wave

import numpy as np

SR = 48000
_rng = np.random.default_rng(7)
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
_cache = {}


def _cached(fn):
    def w(*a):
        k = (fn.__name__, a)
        if k not in _cache:
            _cache[k] = fn(*a)
        return _cache[k]
    return w


def _ramp(s, ms=3):
    n = int(ms / 1000 * SR)
    s[:n] *= np.linspace(0, 1, n)
    return s


@_cached
def mallet(midi, dur=0.9):
    """木琴、鐵琴那一類:整數倍泛音、很快消失,乾淨明亮。"""
    f, t = hz(midi), np.arange(int(dur * SR)) / SR
    return _ramp(sum(a * np.exp(-t * d) * np.sin(2 * np.pi * f * r * t) for r, a, d in ((1, 1.0, 5.5), (2, 0.35, 9), (3, 0.16, 14), (4, 0.08, 20))))


@_cached
def bass(midi, dur=0.45):
    """低音:短、圓。"""
    f, t = hz(midi), np.arange(int(dur * SR)) / SR
    s = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3 * f * t)) * np.exp(-t * 5)
    s[-int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR))
    return _ramp(s)


@_cached
def kick():
    """大鼓:音高很快往下掉的一聲。"""
    t = np.arange(int(0.22 * SR)) / SR
    return _ramp(np.sin(2 * np.pi * (48 * t + 70 / 22 * (1 - np.exp(-t * 22)))) * np.exp(-t * 13), 1)


def noise(dur, lo, hi, decay):
    """一段濾過的雜訊(lo 到 hi 赫茲),照 decay 消失。腳踏鈸:noise(0.06, 7000, 14000, 70);輕拍:noise(0.09, 1800, 6000, 45)。"""
    n = int(dur * SR)
    spec = np.fft.rfft(_rng.standard_normal(n))
    fr = np.fft.rfftfreq(n, 1 / SR)
    spec[(fr < lo) | (fr > hi)] = 0
    s = np.fft.irfft(spec, n)
    return s / np.max(np.abs(s)) * np.exp(-np.arange(n) / SR * decay)


@_cached
def pad(midi, dur):
    """墊在最底下的長音,頭尾各半秒淡入淡出。"""
    f, t = hz(midi), np.arange(int(dur * SR)) / SR
    s = np.sin(2 * np.pi * (f - 0.3) * t) + 0.8 * np.sin(2 * np.pi * (f + 0.35) * t + 1.3) + 0.15 * np.sin(2 * np.pi * 2 * f * t)
    e, k = np.ones(len(s)), min(int(0.5 * SR), len(s) // 2)
    e[:k], e[-k:] = np.linspace(0, 1, k), np.linspace(1, 0, k)
    return s * e


def whoosh(dur=1.3, lo=400, hi=2500):
    """轉場聲:漸強到一半再收。"""
    n = int(dur * SR)
    return noise(dur, lo, hi, 0) * np.concatenate([np.linspace(0, 1, int(n * 0.5)) ** 2, np.linspace(1, 0, n - int(n * 0.5)) ** 1.6])


def chime(canvas, midi, t, gain=1.0):
    """「完成」的聲音:三個音很快往上跳。"""
    for j, add in enumerate((0, 7, 12)):
        canvas.put(mallet(midi + 12 + add, 1.4), t + j * 0.085, 0.26 * gain, 0.0, 0.5)


class Canvas:
    def __init__(self, dur):
        self.dur, self.n = dur, int((dur + 0.5) * SR)
        self.dry, self.wet = np.zeros((self.n, 2)), np.zeros(self.n)

    def put(self, sig, t, gain=1.0, pan=0.0, send=0.15):
        i = int(t * SR)
        if i < 0:
            sig, i = sig[-i:], 0
        if i >= self.n:
            return
        sig = sig[: self.n - i] * gain
        self.dry[i:i + len(sig), 0] += sig * np.sqrt((1 - pan) / 2)
        self.dry[i:i + len(sig), 1] += sig * np.sqrt((1 + pan) / 2)
        self.wet[i:i + len(sig)] += sig * send

    def duck(self, k):
        self.dry *= k
        self.wet *= k

    def write(self, path, fade_in=0.6, fade_out=2.2, peak=0.5, reverb=1.1):
        """加一個短殘響、頭尾淡入淡出、存成 48 kHz 立體聲。回傳正規化前的峰值。fade_out 要跟畫面淡出的長度一樣。"""
        L = int(reverb * SR)
        tt = np.arange(L) / SR
        out = self.dry.copy()
        W = np.fft.rfft(self.wet, self.n + L)
        for c in (0, 1):
            ir = _rng.standard_normal(L) * np.exp(-tt * 5.5)
            ir[: int(0.008 * SR)] = 0
            out[:, c] += np.fft.irfft(W * np.fft.rfft(ir, self.n + L), self.n + L)[: self.n] * 0.03
        out = out[: int(self.dur * SR)]
        a, b = int(fade_in * SR), int(fade_out * SR)
        out[:a] *= np.linspace(0, 1, a)[:, None]
        out[-b:] *= (np.cos(np.linspace(0, np.pi / 2, b)) ** 2)[:, None]
        raw = float(np.max(np.abs(out)))
        out = out / raw * peak
        with wave.open(str(path), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((out * 32767).astype("<i2").tobytes())
        return raw
