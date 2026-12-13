"""排程:操作錄影照旁白排時間。吃 content、錄影紀錄、逐字時間,排出哪裡照原速、哪裡快轉、哪裡停住,每個框從第幾格畫到第幾格。

usage:
  python3 -I schedule.py <content.json> --rec <錄影資料夾> [--rec …] [--narration narration.json] [--spoken spoken.json]
                         [--cps 4] [--plan plan.json] [-o timetable.json]

  --plan:讀 plan 頂層的 limits(配方的門檻),蓋過檔頭的值。
  沒給 --spoken:旁白還沒合成,照每秒 --cps 個字估(可行性檢查,合成聲音之前跑;吃的是試錄)。
  給了 --spoken:照量到的逐字時間排(出片前的乾跑)。
  有一條超過上限就列出來、結束碼 1:回去改稿或重錄那一步,不在合成時切開旁白。

讀:
  content.json   任何一層的 "shots": [ { id, say, anchors: [ { word, mark, until?, stays?, gone_after?, shows? } ] } ]
  錄影資料夾      ../record 留下的 log.json(marks、clicks、end)。一個 shot 從名字等於它 id 的標記開始;
                 同一份紀錄裡、content 裡連著的 shot 接成一串;名字叫 cut 的標記是一串的結尾。
  narration.json { scenes: [ { id, text } ] },text 是念法;anchors 的詞要在念法裡找得到。沒給就用 say。
  spoken.json    ../spoken 的輸出。

寫 timetable.json:每一串 { rec, from, to, parts(直接給 ../screen-film/resample.py), scenes, groups(框), fast },
  加上 over(超過上限的)、failed(沒過的檢查)、text(框住的字對不對得上)、early_words(離句首太近的詞)。
  格數從 0 起算;要接在別的東西後面,當函式庫用 schedule_run(start=…)。

規則(plans/timing/footage-waits-for-anchor-words;數值是做過的一支片定的):
  框開始畫在詞開口前 BOX_EARLY 秒(畫完離詞約 0.35 秒);框留到它對的詞(或 until 的詞)念完再 KEEP_AFTER 秒。
  快轉最多 MAX_SPEED 倍,停格最多 MAX_HOLD 秒。框住的東西會被下一次點擊收掉(anchor 沒寫 stays)而詞還沒念完時,
  先在標記那一格停住保住框,點擊之後補快。錄影到第一個框太長時旁白晚開口,最多 LEAD_MAX 秒。
  兩個框同時在畫面上時,前一個的調暗在後一個開始畫後 SPOT_HANDOVER 格交棒(spot_to,給 overlay.outline)。
不管的:版面、鏡頭、框的位置修正、終端機與畫出來的圖(各片的排法不同;它們的 anchors 只查「離句首夠不夠遠」)。
"""
import json
import re
import sys
from pathlib import Path

FPS = 30
LEAD = 0.3            # 畫面開始後幾秒開口
LEAD_MAX = 1.3        # 等錄影播到第一個框,旁白最多晚到幾秒開口
GAP_MAX = 1.3         # 一場中間、兩句之間最多可以多留幾秒等錄影(還沒有排法用到它:現在只收下這個門檻,中段趕不上照舊報錯)
TAIL = 0.6            # 念完至少留幾秒
SLACK = 1.5           # 錄影比旁白多出這麼多秒以內不快轉
MAX_SPEED = 2.0
MAX_HOLD = 4.0
BOX_DRAW = 16         # 框從開始畫到畫完的格數(overlay.outline)
BOX_EARLY = BOX_DRAW / FPS + 0.35
BOX_MIN = 45          # 框至少留幾格
KEEP_AFTER = 0.1
CAM_MOVE = 22         # 鏡頭移一次的格數
SPOT_HANDOVER = 8
FIRST_WORD_MIN = 0.6  # 要畫框的詞離句首至少幾秒
LIMITS = {"LEAD", "LEAD_MAX", "GAP_MAX", "TAIL", "SLACK", "MAX_SPEED", "MAX_HOLD", "BOX_EARLY", "BOX_MIN", "KEEP_AFTER", "FIRST_WORD_MIN"}   # plan 的 limits 可以改的
PUNCT = "，。、：；「」？！ ,.:;?!"


def fr(sec):
    return int(round(sec * FPS))


def fit(picture, narration, lead, tail):
    need = narration + lead + tail
    return min(MAX_SPEED, picture / (need + SLACK)) if picture > need + SLACK else 1.0


def play(rec, a, b, speed):
    return {"rec": rec, "from": a, "to": b, "speed": speed}


def hold(rec, t, n):
    """停在錄影第 t 秒前一點點的那一格,停 n 格。"""
    return {"rec": rec, "from": t - 0.011, "to": t - 0.010, "speed": 0.001 / (n / FPS)}


def part_frames(p):
    return fr((p["to"] - p["from"]) / p["speed"])


def rec_frame(parts, f0, t):
    """錄影第 t 秒在第幾格(跟 resample.py 一樣每段各自四捨五入);parts 從第 f0 格開始。"""
    f = f0
    for p in parts:
        is_play = p["speed"] >= 0.5
        if is_play and p["from"] <= t < p["to"]:
            return f + fr((t - p["from"]) / p["speed"])
        if not is_play and abs(p["from"] - t) < 0.002:
            return f
        f += part_frames(p)
    return f


class Line:
    """一句旁白:念法、長度、每個字的秒數(沒有就照字數比例)。"""

    def __init__(self, sid, text, dur=None, at=None, cps=4.0):
        self.id, self.text = sid, text
        self.estimated = dur is None
        self.dur = dur if dur is not None else round(len([c for c in text if c not in PUNCT]) / cps, 2)
        self.at = at if at is not None and len(at) == len(text) + 1 else None

    def spoken(self, i):
        return self.at[i] if self.at is not None else self.dur * i / len(self.text)

    def index(self, word):
        i = self.text.find(word)
        if i < 0:
            raise SystemExit(f"{self.id} 的旁白(念法)裡找不到「{word}」")
        return i

    def word_at(self, word):
        return self.spoken(self.index(word))

    def word_end(self, word):
        j = self.index(word) + len(word)
        return self.dur if j >= len(self.text) else self.spoken(j)


def place_scene(rec, log, line, a, b, anchors, lead, over):
    """這一場錄影 [a, b) 怎麼播。anchors:[{t, i, j, boxed, gone_after}],照錄影時間排好;
    i 是對的詞從念法第幾個字開始,j 是要留到念完的詞結束在第幾個字。回傳 (parts, 播完的格數, 快轉的區段)。"""
    sid, dur = line.id, line.dur
    end_t = b - 0.0005
    if not anchors:
        speed = fit(end_t - a, dur, lead, TAIL)
        if (end_t - a) / speed > dur + lead + TAIL + SLACK + 0.05:
            over(f"{sid}:錄影 {end_t - a:.1f} 秒,旁白連前後 {dur + lead + TAIL:.1f} 秒,加速到 {MAX_SPEED:g} 倍也太長")
        p = play(rec, a, end_t, speed)
        n = part_frames(p)
        return [p], n, ([(0, n, speed)] if speed > 1.05 else [])
    parts, fast, cur, t0 = [], [], 0, a
    keep_to, prev = None, None

    def add(p):
        nonlocal cur
        parts.append(p)
        n = part_frames(p)
        if p["speed"] > 1.05 and p["to"] - p["from"] > 0.01:
            fast.append((cur, cur + n, p["speed"]))
        cur += n

    def gone_in(x0, x1):
        ts = [c["t"] / 1000 for c in log["clicks"] if x0 < c["t"] / 1000 < x1]
        if prev and prev.get("gone_after") is not None and x0 + prev["gone_after"] < x1:
            ts.append(x0 + prev["gone_after"])
        return min(ts) if ts else None

    def keep_first(x0, c):
        k = keep_to - cur
        natural = fr(c - x0)
        if natural >= k:
            add(play(rec, x0, c, (c - x0) / (k / FPS)))
        else:
            add(hold(rec, x0 + 0.011, k - natural))
            add(play(rec, x0, c, 1.0))

    def wait(t, target):
        if target > cur:
            if (target - cur) / FPS > MAX_HOLD:
                over(f"{sid}:錄影第 {t:.1f} 秒的框前面要停格 {(target - cur) / FPS:.1f} 秒(超過 {MAX_HOLD:g} 秒)")
            add(hold(rec, t, target - cur))

    for an in anchors:
        t = an["t"]
        w = line.spoken(an["i"])
        target = fr(lead + w - BOX_EARLY)
        span = t - t0
        c = gone_in(t0, t) if keep_to is not None else None
        uniform = MAX_SPEED if target - cur <= 0 else min(MAX_SPEED, max(1.0, span / ((target - cur) / FPS)))
        if c is not None and cur + fr((c - t0) / uniform) < keep_to:
            keep_first(t0, c)
            rest = target - cur
            if rest <= 0 or (t - c) / (rest / FPS) > MAX_SPEED:
                over(f"{sid}:錄影第 {t0:.1f} 秒的框留到詞念完,下一個框之前的錄影要快轉到 {(t - c) / max(rest / FPS, 0.01):.1f} 倍")
                add(play(rec, c, t, MAX_SPEED))
            elif fr(t - c) <= rest:
                add(play(rec, c, t, 1.0))
                wait(t, target)
            else:
                add(play(rec, c, t, (t - c) / (rest / FPS)))
        elif span > 0 and fr(span) > target - cur:
            add(play(rec, t0, t, uniform))
        else:
            if span > 0:
                add(play(rec, t0, t, 1.0))
            wait(t, target)
        late = cur / FPS - (lead + w - BOX_EARLY)
        if late > 0.1 and t > a:
            over(f"{sid}:錄影第 {t:.1f} 秒的框比旁白晚 {late:.1f} 秒(加速到 {MAX_SPEED:g} 倍也趕不上)")
        t0, prev = t, an
        keep_to = max(fr(lead + line.spoken(an["j"]) + KEEP_AFTER) + 2, cur + FPS + 3) if an["boxed"] else None
    remain = max(0.0, lead + dur - cur / FPS)
    speed = fit(end_t - t0, remain, 0, TAIL)
    c = gone_in(t0, end_t) if keep_to is not None else None
    if c is not None and cur + fr((c - t0) / speed) < keep_to:
        keep_first(t0, c)
        remain = max(0.0, lead + dur - cur / FPS)
        speed = fit(end_t - c, remain, 0, TAIL)
        t0 = c
    if (end_t - t0) / speed > remain + TAIL + SLACK + 0.05:
        over(f"{sid}:最後一個框之後的錄影 {end_t - t0:.1f} 秒,加速到 {MAX_SPEED:g} 倍也比旁白長")
    add(play(rec, t0, end_t, speed))
    return parts, cur, fast


def keep_word(an):
    return an.get("until") or an["word"]


def schedule_run(rec, log, scenes, b_last, start=0, end_of=None, note=print):
    """同一段錄影接著的幾場。scenes:[{id, line: Line, anchors: [{mark, word, until?, stays?, gone_after?}]}]。
    b_last:最後一場在錄影第幾秒結束。start:這一串從成品第幾格開始。
    end_of(scene, start, play_end, said_end, last_box_at) → (這一場結束的格, 框最晚收在第幾格或 None):
    場尾還要演別的(項目飛到中間打勾之類)時自己給;不給就是「播完與念完加 TAIL 取晚的」。"""
    rec = str(rec)
    marks = {}
    for m in log["marks"]:
        marks.setdefault(m["name"], m)
    overs = []
    over = overs.append

    def mt(name):
        if name not in marks:
            raise SystemExit(f"{rec} 的錄影紀錄裡沒有標記 {name}")
        return marks[name]["t"] / 1000

    own = [sorted(((mt(an["mark"]), an) for an in sc["anchors"]), key=lambda x: x[0]) for sc in scenes]
    by_mark = {an["mark"]: an for sc in scenes for an in sc["anchors"]}
    bounds = [min([mt(sc["id"])] + [t for t, _ in o]) for sc, o in zip(scenes, own)]
    F = start
    parts, groups, rows, fasts = [], [], [], []
    prev_freeze = 0
    for k, sc in enumerate(scenes):
        sid, line = sc["id"], sc["line"]
        a = bounds[k]
        b = bounds[k + 1] if k + 1 < len(scenes) else b_last
        s0 = F
        anchors = [{"t": t, "i": line.index(an["word"]), "j": line.index(keep_word(an)) + len(keep_word(an)),
                    "boxed": "box" in marks[an["mark"]] and not an.get("stays"), "gone_after": an.get("gone_after")} for t, an in own[k]]
        need = [(t - a) / MAX_SPEED - (line.word_at(an["word"]) - BOX_EARLY) + 0.05 for t, an in own[k] if t > a]
        lead = round(min(max([LEAD] + need), LEAD_MAX), 2)
        early = {}
        for t, an in own[k]:
            box_from = lead + line.word_at(an["word"]) - BOX_EARLY
            if t <= a + 0.0005 and box_from < 0:
                early[an["mark"]] = s0 + fr(box_from)
                if prev_freeze < -fr(box_from):
                    over(f"{sid}:{an['mark']} 的框要從上一場結束前 {-box_from:.2f} 秒開始畫,上一場最後只停 {prev_freeze / FPS:.2f} 秒")
        sp, play_f, fast = place_scene(rec, log, line, a, b, anchors, lead, over)
        voice_at = s0 / FPS + lead
        said = fr(voice_at + line.dur)
        bs = []
        for m in log["marks"]:
            t = m["t"] / 1000
            if not (a <= t < b) or "box" not in m or m["name"] not in by_mark or marks[m["name"]] is not m:
                continue
            f = early.get(m["name"], rec_frame(sp, s0, t))
            if bs and f - bs[-1]["at"] <= fr(0.6):
                bs[-1]["boxes"].append(m["box"])
                bs[-1]["names"].append(m["name"])
            else:
                bs.append({"scene": sid, "at": f, "boxes": [m["box"]], "names": [m["name"]]})
        last_box = bs[-1]["at"] if bs else s0
        if end_of:
            end, close_at = end_of(sc, s0, s0 + play_f, said, last_box)
        else:
            end, close_at = max(s0 + play_f, said + fr(TAIL)), None
        freeze = end - s0 - play_f
        parts += sp
        fasts += [{"from": s0 + f0, "to": s0 + f1, "speed": round(v, 2)} for f0, f1, v in fast]
        if freeze > 0:
            parts.append(hold(rec, b, freeze))
        prev_freeze = max(freeze, 0)
        for g, nxt in zip(bs, bs[1:] + [None]):
            ans = [by_mark[n] for n in g["names"]]
            keep = max(s0 + fr(lead + line.word_end(keep_word(an)) + KEEP_AFTER) for an in ans)
            near = nxt is not None and (nxt["at"] - g["at"] < FPS + CAM_MOVE or nxt["at"] - CAM_MOVE < keep)
            g["cam_with_next"] = near
            gap = 0 if near else CAM_MOVE
            stop = max(nxt["at"], keep) if near else (nxt["at"] - gap) if nxt else (close_at if close_at is not None else end - 8)
            g["to"] = max(min(stop, end - 8), g["at"] + BOX_MIN)
            if nxt and not near:
                g["to"] = min(g["to"], nxt["at"] - gap)
            if not all(an.get("stays") for an in ans):
                t_last = max(mt(n) for n in g["names"])
                ts = [c["t"] / 1000 for c in log["clicks"] if t_last < c["t"] / 1000 < b]
                ts += [mt(an["mark"]) + an["gone_after"] for an in ans if an.get("gone_after") is not None]
                if ts:
                    g["to"] = min(g["to"], rec_frame(sp, s0, min(ts)) - 2)
            if close_at is not None:
                g["to"] = min(g["to"], close_at)
            g["keep"] = keep
            g["word_at"] = [round(voice_at + line.word_at(an["word"]), 3) for an in ans]
            if g["to"] - g["at"] < 30:
                note(f"  {g['names']} 的框只留 {g['to'] - g['at']} 格")
            if g["to"] < keep:
                over(f"{sid}:{g['names']} 的框在詞念完前 {(keep - g['to']) / FPS:.2f} 秒就收掉")
        for g, nxt in zip(bs, bs[1:] + [None]):
            g["spot"] = len(g["boxes"]) == 1
            g["spot_to"] = nxt["at"] + SPOT_HANDOVER if g["spot"] and nxt and nxt["at"] < g["to"] else None
        groups += bs
        rows.append({"id": sid, "from": s0, "to": end, "lead": lead, "voice_at": round(voice_at, 3), "dur": round(line.dur, 3),
                     "play": play_f, "freeze": max(freeze, 0), "estimated": line.estimated or line.at is None})
        F = end
    return {"rec": rec, "from": start, "to": F, "parts": parts, "scenes": rows, "groups": groups, "fast": fasts, "over": overs}


def checks(run):
    """收工清單用的數字,全部從時間表算。回傳 (每一列, 沒過的)。"""
    rows, bad = [], []
    gs = run["groups"]
    for g in gs:
        ready = [round(w - (g["at"] + BOX_DRAW) / FPS, 2) for w in g["word_at"]]
        kept = round((g["to"] - g["keep"]) / FPS + KEEP_AFTER, 2)
        rows.append({"names": g["names"], "from": g["at"], "to": g["to"], "drawn_before_word": ready, "kept_after_word": kept, "spot_to": g["spot_to"]})
        if kept < KEEP_AFTER:
            bad.append(f"{g['names']}:框在詞念完後只留 {kept:.2f} 秒(要 {KEEP_AFTER} 秒以上)")
        if min(ready) < 0.2 - 0.02:
            bad.append(f"{g['names']}:框畫完離詞開口只有 {min(ready):.2f} 秒(要 0.2 秒以上)")
    for x, y in zip(gs, gs[1:]):
        if y["at"] < x["to"] and x["spot"] and x["spot_to"] is None:
            bad.append(f"{x['names']} 與 {y['names']} 同時在畫面上,前一個沒有設 spot_to")
    for s in run["scenes"]:
        if s["lead"] > LEAD_MAX + 0.001:
            bad.append(f"{s['id']}:旁白晚 {s['lead']:.2f} 秒開口(上限 {LEAD_MAX})")
    f = run["from"]
    for p in run["parts"]:
        if p["speed"] > MAX_SPEED + 0.005:
            bad.append(f"第 {f / FPS:.2f} 秒:快轉 {p['speed']:.2f} 倍")
        f += part_frames(p)
    return rows, bad


def grams(s):
    s = re.sub(r"[\s%s]" % re.escape(PUNCT), "", s).casefold()
    return {s[i:i + 2] for i in range(len(s) - 1)}


def text_rows(log, shots):
    """每個框:畫面上被框住的字、對的詞、那一句旁白。兩邊沒有任何相同的兩個字就標出來(可能框錯東西或對錯句);
    看過確定沒錯的,在那個 anchor 寫 "shows": "畫面上是什麼" 就不再標。"""
    marks = {}
    for m in log["marks"]:
        marks.setdefault(m["name"], m)
    out = []
    for sh in shots:
        for an in sh["anchors"]:
            m = marks.get(an["mark"])
            if not m or "box" not in m:
                continue
            seen = m.get("text")
            said = sh["line"].text + sh.get("say", "")
            flag = "沒記字" if seen is None else ("" if grams(seen) & grams(said) or an.get("shows") else "對不上")
            out.append({"mark": an["mark"], "on_screen": seen, "word": an["word"], "say": sh.get("say", sh["line"].text), "flag": flag})
    return out


def find_shots(node, out):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "shots" and isinstance(v, list):
                out += [s for s in v if isinstance(s, dict)]
            else:
                find_shots(v, out)
    elif isinstance(node, list):
        for v in node:
            find_shots(v, out)
    return out


def main(argv):
    def opt(name, default=None, many=False):
        vals = [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == name]
        return vals if many else (vals[-1] if vals else default)

    if len(argv) < 2 or not opt("--rec", many=True):
        sys.exit(__doc__)
    content = json.loads(Path(argv[1]).read_text())
    if opt("--plan"):
        # 配方或這支片自己的門檻:plan 頂層的 limits,鍵名是檔頭常數的小寫(max_speed、max_hold、lead_max、keep_after …)
        for k, v in json.loads(Path(opt("--plan")).read_text()).get("limits", {}).items():
            if k.upper() not in LIMITS:
                sys.exit(f"plan 的 limits 有不認得的鍵:{k}(認得的:{sorted(x.lower() for x in LIMITS)})")
            globals()[k.upper()] = v
    cps = float(opt("--cps", 4))
    says = {}
    if opt("--narration"):
        says = {s["id"]: s["text"] for s in json.loads(Path(opt("--narration")).read_text())["scenes"]}
    spoken = json.loads(Path(opt("--spoken")).read_text()) if opt("--spoken") else {}
    shots = find_shots(content, [])
    for n, sh in enumerate(shots):
        sh.setdefault("id", f"shot{n + 1}")
        sh.setdefault("anchors", [])
        sp = spoken.get(sh["id"])
        sh["line"] = Line(sh["id"], says.get(sh["id"], sh.get("say", "")), sp["dur"] if sp else None,
                          sp["at"] if sp and sp.get("matched", 1) >= 0.6 else None, cps)
    order = {sh["id"]: n for n, sh in enumerate(shots)}
    out = {"fps": FPS, "mode": "measured" if spoken else "estimate", "runs": [], "over": [], "failed": [], "text": [], "early_words": []}
    placed = set()
    for d in opt("--rec", many=True):
        log = json.loads((Path(d) / "log.json").read_text())
        names = [m["name"] for m in log["marks"]]
        mine = sorted((sh for sh in shots if sh["id"] in names), key=lambda sh: order[sh["id"]])
        runs = []
        for sh in mine:
            if runs and order[sh["id"]] == order[runs[-1][-1]["id"]] + 1:
                runs[-1].append(sh)
            else:
                runs.append([sh])

        def t_of(n):
            return next(m["t"] for m in log["marks"] if m["name"] == n) / 1000

        for k, run in enumerate(runs):
            nxt = t_of(runs[k + 1][0]["id"]) if k + 1 < len(runs) else log["end"] / 1000
            cuts = [m["t"] / 1000 for m in log["marks"] if m["name"] == "cut" and t_of(run[-1]["id"]) < m["t"] / 1000 <= nxt]
            r = schedule_run(Path(d).resolve(), log, run, min(cuts) if cuts else nxt)
            r["checks"], r["failed"] = checks(r)
            out["runs"].append(r)
            out["over"] += r["over"]
            out["failed"] += r["failed"]
            placed |= {sh["id"] for sh in run}
        out["text"] += text_rows(log, mine)
    for sh in shots:
        for an in sh["anchors"]:
            ln = sh["line"]
            if an["word"] in ln.text and ln.word_at(an["word"]) < FIRST_WORD_MIN:
                out["early_words"].append(f"{sh['id']}:「{an['word']}」離句首 {ln.word_at(an['word']):.2f} 秒(不到 {FIRST_WORD_MIN} 秒;框只能從上一場的尾巴畫起)")
    how = "照量到的逐字時間" if spoken else f"旁白照每秒 {cps:g} 字估"
    print(f"排程({how}):{len(out['runs'])} 串、{len(placed)} 場;不在錄影紀錄裡的 shot {len(shots) - len(placed)} 個(沒排)")
    for r in out["runs"]:
        for s in r["scenes"]:
            late = f",旁白晚 {s['lead'] - LEAD:.2f} 秒開口" if s["lead"] > LEAD else ""
            print(f"  {s['id']:10} {s['from'] / FPS:7.2f}～{s['to'] / FPS:7.2f} 旁白 {s['dur']:5.2f} 秒{late}")
        top = max([x["speed"] for x in r["fast"]], default=0)
        holds = [part_frames(p) / FPS for p in r["parts"] if p["speed"] < 0.5]
        print(f"    快轉 {len(r['fast'])} 段(最高 {top:.2f} 倍),停格最長 {max(holds, default=0):.2f} 秒,"
              f"框 {len(r['groups'])} 組,其中 {sum(1 for g in r['groups'] if g['spot_to'])} 組的調暗要交棒")
    for t in out["text"]:
        if t["flag"] == "對不上":
            print(f"  框的字對不上:{t['mark']} 畫面上「{t['on_screen']}」,對的詞「{t['word']}」")
    no_text = sum(1 for t in out["text"] if t["flag"] == "沒記字")
    if no_text:
        print(f"  {no_text} 個框的錄影紀錄沒有記下畫面上的字(舊版錄影工具錄的),沒辦法比對")
    for title, key in (("離句首太近的詞", "early_words"), ("沒過的檢查", "failed"), ("超過上限的(回去改稿或重錄那一步)", "over")):
        if out[key]:
            print(title + ":")
            for m in out[key]:
                print("  ✗ " + m)
    if opt("-o"):
        for sh in shots:
            sh.pop("line", None)
        Path(opt("-o")).write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return 1 if out["over"] or out["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
