"""只改聲音時:重念的句子放進舊的時間表,塞不塞得進。塞得進就只重混聲音、畫面沿用;塞不進的列出是哪幾場。

usage:
  python3 -I fits.py <舊的 timetable.json> <content.json> --spoken <新的 spoken.json> [--narration narration.json] [--plan plan.json]
                     [--only id,id]

  舊的 timetable.json:算那一版畫面時 schedule.py -o 寫的那一份。
  新的 spoken.json:重念之後 ../spoken 的輸出(全部的句子都在裡面;長度跟舊時間表不同的就是重念的)。
  --only:只看這幾句(長度沒變、但換了一個版本時用)。
  --plan:跟 schedule.py 一樣讀 plan 頂層的 limits。

每一句重念的,旁白開口的時間不動(畫面沿用),看三件事:
  1. 念完再留 TAIL 秒,還在這一場的結尾之前(下一場從這裡開始)。
  2. 這一場每個框:畫完離它對的詞開口至少 0.2 秒(跟 schedule.py 的檢查一樣)。
  3. 這一場每個框:留到它對的詞(或 until 的詞)念完再 KEEP_AFTER 秒。
**只看操作錄影的場**(schedule.py 排的)。終端機、卡片、畫出來的圖的場不在時間表裡,這支量不到,會列出來。
**字幕**:畫面上的字幕如果照旁白念完的時間收,長度變了的那一句,那一場的畫面還是會變;這支只印出新舊的結束時間,
畫不畫在畫面上由那支片的程式決定。
全部塞得進,結束碼 0;有一句塞不進,結束碼 1。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schedule as S  # noqa: E402


def main(argv):
    def opt(name, default=None):
        vals = [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == name]
        return vals[-1] if vals else default

    if len(argv) < 3 or not opt("--spoken"):
        sys.exit(__doc__)
    old = json.loads(Path(argv[1]).read_text())
    shots = S.find_shots(json.loads(Path(argv[2]).read_text()), [])
    if opt("--plan"):
        for k, v in json.loads(Path(opt("--plan")).read_text()).get("limits", {}).items():
            if k.upper() not in S.LIMITS:
                sys.exit(f"plan 的 limits 有不認得的鍵:{k}")
            setattr(S, k.upper(), v)
    says = {s["id"]: s["text"] for s in json.loads(Path(opt("--narration")).read_text())["scenes"]} if opt("--narration") else {}
    spoken = json.loads(Path(opt("--spoken")).read_text())
    only = set(opt("--only").split(",")) if opt("--only") else None
    anchor = {an["mark"]: an for sh in shots for an in sh.get("anchors", [])}
    text = {sh.get("id"): says.get(sh.get("id"), sh.get("say", "")) for sh in shots}
    fps = old.get("fps", S.FPS)
    rows = {s["id"]: (s, r) for r in old["runs"] for s in r["scenes"]}

    changed = [i for i in spoken if (only is not None and i in only) or
               (only is None and (i not in rows or abs(spoken[i]["dur"] - rows[i][0]["dur"]) > 0.005))]
    bad, unknown = [], []
    for sid in changed:
        if sid not in rows:
            unknown.append(sid)
            continue
        row, run = rows[sid]
        sp = spoken[sid]
        line = S.Line(sid, text.get(sid, ""), sp["dur"], sp["at"] if sp.get("matched", 1) >= 0.6 else None)
        msg = []
        room = row["to"] / fps - (row["voice_at"] + line.dur + S.TAIL)
        if room < -0.5 / fps:
            msg.append(f"念完加 {S.TAIL:g} 秒超過這一場的結尾 {-room:.2f} 秒")
        for g in (g for g in run["groups"] if g["scene"] == sid):
            for name in g["names"]:
                an = anchor.get(name)
                if not an or an["word"] not in line.text:
                    msg.append(f"框 {name}:在新的念法裡找不到它對的詞")
                    continue
                ready = row["voice_at"] + line.word_at(an["word"]) - (g["at"] + S.BOX_DRAW) / fps
                if ready < 0.2 - 0.02:
                    msg.append(f"框 {name}:畫完離「{an['word']}」開口只剩 {ready:.2f} 秒(要 0.2 秒)")
                keep = row["voice_at"] + line.word_end(S.keep_word(an)) + S.KEEP_AFTER
                if keep > g["to"] / fps + 0.5 / fps:
                    msg.append(f"框 {name}:「{S.keep_word(an)}」念完前 {keep - g['to'] / fps:.2f} 秒就收掉了")
        sub_old, sub_new = row["voice_at"] + row["dur"], row["voice_at"] + line.dur
        print(f"  {'✗' if msg else '✓'} {sid:10} 旁白 {row['dur']:.2f} → {line.dur:.2f} 秒,這一場還剩 {room:+.2f} 秒;"
              f"念完的時間 {sub_old:.2f} → {sub_new:.2f} 秒" + ("  ← " + ";".join(msg) if msg else ""))
        if msg:
            bad.append(sid)
    if unknown:
        print(f"  ? 不在這份時間表裡(不是操作錄影的場),量不到:{', '.join(unknown)}。照那一段自己的排法查")
    if not changed:
        print("沒有長度變了的句子(換了版本、長度沒變的,用 --only 指定)")
    elif bad:
        print(f"塞不進:{', '.join(bad)}。這幾場要重排時間(schedule.py)、重算畫面;它們之後的場都會跟著移")
    elif not unknown:
        print("全部塞得進:畫面沿用,只重混聲音(mix.py → 有加速的話 speed.py → finish/music.py)。"
              "字幕畫在畫面上、又照念完的時間收的話,上面念完時間變了的那幾場還是要重算")
    return 1 if bad or unknown else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
