"""機制動畫的規格檢查與對時。畫的部分在 mechanism.js(同一個資料夾)。

usage: python3 -I mechanism.py <spec.json>      檢查規格、印出每一步從第幾格演到第幾格、演完後每個方塊掛著什麼

當函式庫用:
  place(spec, word_time, start, anchors=None)
                                  把 steps 裡寫了 shot 與 word(或寫了 mark、由 anchors 查)的步驟換成 at(這一段開始後第幾格)。
                                  word_time(shot, word) 回傳那個詞在成品第幾秒開口;start 是這一段從成品第幾格開始。
  check(spec)                     回傳 (每一步的列, 錯誤, 演完之後每個方塊的狀態) 三個;有錯誤就不要出片。
動作在詞開口前 EARLY 格開始演(東西在詞念出來的時候正在動、念完前後到位)。做過一支(2026-12-12):每一步在詞開口前 0.29 到 0.31 秒開始,做片的一方看過是順的。
"""
import json
import re
import sys
from pathlib import Path

FPS = 30
EARLY = 9
HERE = Path(__file__).resolve().parent
_js = (HERE / "mechanism.js").read_text()
DUR = {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", re.search(r"const DUR = \{(.*?)\};", _js).group(1))}
STAGGER = int(re.search(r"const STAGGER = (\d+);", _js).group(1))
PING = {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", re.search(r"const PING = \{(.*?)\};", _js).group(1))}
SIZE = {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", re.search(r"const SIZE = \{(.*?)\};", _js).group(1))}


def as_list(v):
    return [] if v is None else v if isinstance(v, list) else [v]


def step_frames(s):
    if s["do"] == "ping":
        return s.get("frames", PING["trip"]) + s.get("hold", PING["hold_label"] if s.get("label") else PING["hold"])
    n = max(1, len(as_list(s.get("to"))), len(as_list(s.get("from"))))
    return DUR[s["do"]] + ((n - 1) * STAGGER if s["do"] in ("copy", "move", "drop") else 0)


def place(spec, word_time, start, anchors=None):
    """anchors:{ 標記: (shot, word) }。詞只寫在 content 的 anchors 時,步驟寫 "mark" 就好,這裡查出 shot 與 word。"""
    for s in spec["steps"]:
        if "mark" in s and "word" not in s:
            if not anchors or s["mark"] not in anchors:
                raise SystemExit(f"步驟的 mark「{s['mark']}」在 content 的 anchors 裡找不到")
            s["shot"], s["word"] = anchors[s["mark"]]
        if "word" in s:
            s["at"] = int(round(word_time(s["shot"], s["word"]) * FPS)) - EARLY - start
    return spec


def text_width(text, size):
    return sum(size if ord(ch) > 0x2E7F else size * 0.6 for ch in text)


def check(spec):
    errs, rows = [], []
    nodes = {n["id"]: n for n in spec["nodes"]}
    chips = {c["id"] for c in spec["chips"]}
    holds = {i: list(n.get("holds", [])) for i, n in nodes.items()}
    tags = {i: list(n.get("tags", [])) for i, n in nodes.items()}
    shown = {i: not n.get("hidden") for i, n in nodes.items()}
    cols, rows_n = spec["grid"]
    for o in list(spec["nodes"]) + list(spec.get("groups", [])):
        c, r = o["at"]
        w, h = o.get("span", [1, 1])
        if c < 0 or r < 0 or c + w > cols or r + h > rows_n:
            errs.append(f"{o.get('id', o.get('label'))}:位置超出 {cols}×{rows_n} 的格子")
    for a, b in spec.get("links", []):
        for i in (a, b):
            if i not in nodes:
                errs.append(f"連線用到不存在的方塊 {i}")
    busy = {}
    peak = {i: (len(holds[i]), len(tags[i])) for i in nodes}
    steps = sorted(spec["steps"], key=lambda s: s.get("at", 0))
    for n, s in enumerate(steps):
        kind, name = s.get("do"), f"第 {n + 1} 步({s.get('do')})"
        if kind not in DUR:
            errs.append(f"{name}:不認得的動作")
            continue
        if "at" not in s:
            errs.append(f"{name}:沒有 at(寫了 word 的要先過 place())")
            continue
        touched = [x for k in ("node", "from", "to") for x in as_list(s.get(k))]
        for i in touched:
            if i not in nodes:
                errs.append(f"{name}:不存在的方塊 {i}")
        for c in as_list(s.get("chip")) + as_list(s.get("chips")) + as_list(s.get("with")) + as_list(s.get("into")) + as_list(s.get("drop")) + (as_list(s.get("hold")) if kind == "restart" else []) + as_list(s.get("carry")):
            if c not in chips:
                errs.append(f"{name}:不存在的東西 {c}")
        if any(i not in nodes for i in touched):
            continue
        end = s["at"] + step_frames(s)
        if kind == "ping" and s.get("frames", PING["trip"]) < 8:
            errs.append(f"{name}:frames 不到 8 格,點來回一趟看不到")
        for i in touched:
            if i in busy and s["at"] < busy[i][0]:
                errs.append(f"{name}:第 {s['at']} 格開始時,方塊 {i} 上一個動作({busy[i][1]})要到第 {busy[i][0]} 格才演完")
            busy[i] = (end, name)
            if kind not in ("appear",) and not shown[i]:
                errs.append(f"{name}:方塊 {i} 這時候還沒出現")
        if kind == "appear":
            shown[s["node"]] = True
        elif kind == "remove":
            shown[s["node"]] = False
        elif kind in ("copy", "move"):
            if s["chip"] not in holds[s["from"]]:
                errs.append(f"{name}:{s['from']} 這時候沒有掛著 {s['chip']}")
            if kind == "move" and s["chip"] in holds[s["from"]]:
                holds[s["from"]].remove(s["chip"])
            for to in as_list(s["to"]):
                if to not in as_list(s.get("fail")) and s["chip"] not in holds[to]:
                    holds[to].append(s["chip"])
        elif kind == "drop":
            for i in as_list(s["from"]):
                if s["chip"] not in holds[i]:
                    errs.append(f"{name}:{i} 這時候沒有掛著 {s['chip']}")
                else:
                    holds[i].remove(s["chip"])
        elif kind == "merge":
            if len(s["chips"]) != len(s["from"]):
                errs.append(f"{name}:chips 與 from 要一樣多")
            for c, i in zip(s["chips"], s["from"]):
                if c not in holds[i]:
                    errs.append(f"{name}:{i} 這時候沒有掛著 {c}")
            holds[s["to"]].append(s["into"])
        elif kind == "swap":
            if s["chip"] not in holds[s["node"]]:
                errs.append(f"{name}:{s['node']} 這時候沒有掛著 {s['chip']}")
            else:
                holds[s["node"]][holds[s["node"]].index(s["chip"])] = s["with"]
        elif kind == "restart":
            holds[s["node"]] = [c for c in holds[s["node"]] if c not in as_list(s.get("drop"))] + [c for c in as_list(s.get("hold")) if c not in holds[s["node"]]]
            tags[s["node"]] = [t for t in tags[s["node"]] if t not in as_list(s.get("untag"))] + as_list(s.get("tag"))
        elif kind == "tag":
            tags[s["node"]].append(s["text"])
        elif kind == "untag":
            if s["text"] not in tags[s["node"]]:
                errs.append(f"{name}:{s['node']} 這時候沒有「{s['text']}」這行字")
            else:
                tags[s["node"]].remove(s["text"])
        for i in nodes:
            peak[i] = (max(peak[i][0], len(holds[i])), max(peak[i][1], len(tags[i])))
        rows.append({"step": n + 1, "do": kind, "from": s["at"], "to": end, "word": s.get("word"), "touches": touched})
    if "rect" in spec:
        # 字與膠囊的大小固定,方塊多高是 rect 決定的:名字、副標、幾行字由上往下排,膠囊貼著底,兩邊不能疊到
        for i, n in nodes.items():
            h = n.get("span", [1, 1])[1] * spec["rect"]["h"] / rows_n - 52
            text = SIZE["pad"] + SIZE["label"] + ((10 + SIZE["sub"]) if n.get("sub") else 0) + (2 + peak[i][1] * (SIZE["tag"] + 8) if peak[i][1] else 0)
            need = text + (4 + SIZE["chipH"] + SIZE["pad"] if peak[i][0] else 12)
            if need > h:
                errs.append(f"方塊 {i}:高 {h:.0f},裡面的字{'與膠囊' if peak[i][0] else ''}要 {need:.0f},會疊在一起(把 rect 開高、少一列,或拿掉副標)")
        # 字寬是估的(中文字算一個字高、其他算 0.6 個),不是照字型量的:寧可多報。方塊多寬是 rect 與 span 決定的
        for i, n in nodes.items():
            if n.get("width_checked"):  # 看過算好的那一格、確定放得下的方塊不再估
                continue
            w = n.get("span", [1, 1])[0] * spec["rect"]["w"] / cols - 56 - 2 * SIZE["pad"]
            texts = [("名字", n["label"], SIZE["label"], w - (58 + SIZE["pad"] if "switch" in n else 0))]
            if n.get("sub"):
                texts.append(("副標", n["sub"], SIZE["sub"], w))
            for t in dict.fromkeys(list(n.get("tags", [])) + [x for st in spec["steps"] if st.get("node") == i
                                                               for x in ([st["text"]] if st.get("do") == "tag" else as_list(st.get("tag")) if st.get("do") == "restart" else [])]):
                texts.append(("一行字", t, SIZE["tag"], w))
            for what, text, size, room in texts:
                need = text_width(text, size)
                if need > room:
                    errs.append(f"方塊 {i} 的{what}「{text}」:估寬 {need:.0f},方塊裡只有 {room:.0f},會被切掉或疊到旁邊(改短、把方塊的 span 開寬,或少一欄)")
    return rows, errs, {i: {"shown": shown[i], "holds": holds[i], "tags": tags[i]} for i in nodes}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    spec = json.loads(Path(sys.argv[1]).read_text())
    rows, errs, final = check(spec)
    for r in rows:
        print(f"  第 {r['step']:2} 步 {r['do']:8} 第 {r['from']:4}～{r['to']:4} 格({r['from'] / FPS:6.2f}～{r['to'] / FPS:6.2f} 秒) {'、'.join(r['touches'])}")
    print("演完之後:")
    for i, st in final.items():
        print(f"  {i}:{'在' if st['shown'] else '不在'},掛著 {st['holds']},字 {st['tags']}")
    for e in errs:
        print("  ✗ " + e)
    sys.exit(1 if errs else 0)
