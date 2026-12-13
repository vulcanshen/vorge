"""零件：每一句旁白裡，稿子的每一個字大約在第幾秒念到。

讀旁白資料夾（narration.json、picks.json、takes/），用 Whisper 聽每句選到的那個 take、取逐字時間，
跟稿子（念法那一欄）用不分聲調的拼音對齊，寫出 <資料夾>/spoken.json：
  { "<句子 id>": { "wav": "<檔名>", "dur": 秒數, "at": [第 0 個字的秒數, 第 1 個字…, 最後再加一個＝整句長度], "matched": 對到的比例 } }
標點與空白的秒數取它後面那個字。Whisper 沒聽到、或聽成別的字的地方，用前後對到的字內插。
已經算過、take 沒換的句子不重算。

用法：<有 whisper 與 pypinyin 的 python> -I spoken.py <旁白資料夾>
"""
import difflib
import json
import re
import sys
import soundfile as sf
from pathlib import Path

from pypinyin import lazy_pinyin

CJK = re.compile(r"[㐀-鿿]")
LATIN = re.compile(r"[A-Za-z0-9]")


def units(s):
    """一個中文字一個單位（不分聲調的拼音）、英文與數字一個字母一個單位。回傳 [(單位, 在 s 裡的位置)]。"""
    out = []
    for i, ch in enumerate(s):
        if CJK.match(ch):
            out.append((lazy_pinyin(ch)[0], i))
        elif LATIN.match(ch):
            out.append((ch.lower(), i))
    return out


def heard(model, wav, prompt):
    """Whisper 聽到的每個單位與它的起訖秒數；一個詞裡有幾個單位就平分那個詞的時間。"""
    r = model.transcribe(str(wav), language="zh", fp16=False, word_timestamps=True, initial_prompt=prompt)
    out = []
    for seg in r["segments"]:
        for w in seg["words"]:
            us = units(w["word"])
            for k, (u, _) in enumerate(us):
                step = (w["end"] - w["start"]) / len(us)
                out.append((u, w["start"] + step * k, w["start"] + step * (k + 1)))
    return out


def align(text, got, dur):
    want = units(text)
    a = [u for u, _ in want]
    b = [u for u, _, _ in got]
    t = [None] * len(want)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            t[blk.a + k] = got[blk.b + k][1]
    matched = sum(x is not None for x in t) / max(1, len(t))
    # 沒對到的用前後對到的字照位置內插；頭尾沒有對到的字就用 0 與整句長度
    known = [(-1, 0.0)] + [(k, x) for k, x in enumerate(t) if x is not None] + [(len(t), dur)]
    for (k0, x0), (k1, x1) in zip(known, known[1:]):
        for k in range(k0 + 1, k1):
            t[k] = x0 + (x1 - x0) * (k - k0) / (k1 - k0)
    at = [dur] * (len(text) + 1)
    nxt = dur
    for i in range(len(text) - 1, -1, -1):
        hit = [k for k, (_, pos) in enumerate(want) if pos == i]
        if hit:
            nxt = t[hit[0]]
        at[i] = round(nxt, 3)
    for i in range(1, len(at)):
        at[i] = max(at[i], at[i - 1])
    return at, round(matched, 3)


def main():
    folder = Path(sys.argv[1])
    lines = {s["id"]: s for s in json.loads((folder / "narration.json").read_text())["scenes"]}
    picks = json.loads((folder / "picks.json").read_text())
    out_path = folder / "spoken.json"
    old = json.loads(out_path.read_text()) if out_path.exists() else {}
    model = None
    out = {}
    for sid, line in lines.items():
        wav = folder / "takes" / f"{sid}-{picks[sid]}.wav"
        dur = sf.info(str(wav)).duration
        prev = old.get(sid)
        # 檔名一樣不代表內容一樣:take 重修過靜音後長度會變,所以長度差超過 5 毫秒也重算
        if prev and prev["wav"] == wav.name and abs(prev["dur"] - dur) < 0.005 and len(prev["at"]) == len(line["text"]) + 1 and prev["matched"] >= 0.6:
            out[sid] = prev
            continue
        if model is None:
            import whisper
            model = whisper.load_model("medium")
        at, matched = align(line["text"], heard(model, wav, "以下是繁體中文的句子。"), dur)
        if matched < 0.6:
            # 開逐字時間時 Whisper 偶爾只聽前半句、後面整段沒轉出字；不給開頭提示詞再聽一次，取對到比較多的
            again = align(line["text"], heard(model, wav, None), dur)
            if again[1] > matched:
                at, matched = again
        out[sid] = {"wav": wav.name, "dur": round(dur, 3), "at": at, "matched": matched}
        print(f"{sid}：對到 {matched:.0%}" + ("  << 對到的太少，這句改用字數比例" if matched < 0.6 else ""), flush=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False))
    print(f"寫好 {out_path}（{len(out)} 句）")


if __name__ == "__main__":
    main()
