"""粗略預覽:把 plan + content 排成一場一場,每場一張草圖、電腦內建的聲音念旁白(不用任何人的聲音),接成一支片。
用來確認順序、有沒有漏、長度;不是成品的樣子。格式見 ../../plan.md。

usage: python3 -I preview.py <plan.json> <content.json> <版號>        在片子的資料夾執行(或設 VORGE_FILM)

寫出:out/preview-v<版號>.mp4(有章節)、work/preview/(每場的草圖與聲音;字沒改的句子不重念)、
      work/preview-timeline.json、script.md(時間、場、畫面、旁白的表)、work/preview/sheet.png(每場縮小排成一張,自己檢查用)

plan 的每個 beat 畫成哪一種草圖(照 beat 的名字):
  title 片頭卡 / compare 以前與現在(講到才出現)/ outline 列出有哪幾段 / section-open 段名卡與這一段的幾件事 /
  show 產品畫面的位置(虛線框、畫面種類、這裡是什麼;content 的 shot 有 panes 就畫並排的框)加角落這一段的圓圈 /
  section-recap 這一段的回顧 / recap 全片回顧 / end 片尾卡
顏色與字型讀 plan 指的那份 theme(themes/<名字>.json,或一個路徑)。

需要:ffmpeg、rsvg-convert;念旁白用 macOS 的 say(沒有就不出聲,每句照字數估長度);總覽圖用 magick(沒有就不出)。
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

SKILL = Path(__file__).resolve().parents[2]
FILM = Path(os.environ.get("VORGE_FILM") or Path.cwd()).resolve()
PLAN = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
CONTENT = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
VERSION = sys.argv[3] if len(sys.argv) > 3 else "1"
WORK = FILM / "work" / "preview"
OUT = FILM / "out" / f"preview-v{VERSION}.mp4"


def expand(plan, c):
    """plan 的 beats 配上 content,展開成一場一場。"""
    secs = c.get("sections", [])
    scenes, last = [], len(secs) + 1

    def add(**kw):
        scenes.append({"id": f"{len(scenes):03d}", **{k: v for k, v in kw.items() if v is not None}})

    def one(b, ctx):
        name, si = b["beat"], ctx.get("si", 0)
        if name == "title":
            add(seg=0, kind="title", hold=2)
        elif name == "compare":
            for side in ("before", "now"):
                add(seg=0, kind="compare", row=ctx["i"], side=side, say=ctx["x"].get("say_" + side, ""))
        elif name == "outline":
            add(seg=0, kind="outline", say=c.get("outline_say", ""))
        elif name == "section-open":
            add(seg=si, kind="segcard", say=ctx["sec"].get("say", ""))
        elif name == "show":
            sh, it = ctx["x"], ctx["item"]
            add(seg=si, kind=sh.get("source", "footage"), item=ctx["ii"], shot=sh.get("what", ""), say=sh.get("say", ""), panes=sh.get("panes"),
                done=True if sh is it["shots"][-1] else None)
        elif name == "section-recap":
            add(seg=si, kind="segrecap", say=ctx["sec"].get("recap_say", ""))
        elif name == "recap":
            add(seg=last, kind="recap", row=ctx["i"], say=ctx["x"].get("film_recap_say", ""))
        elif name == "end":
            add(seg=last, kind="end", hold=3)
        else:
            sys.exit(f"preview 不認得這個 beat:{name}(認得的見檔頭)")

    def walk(beats, ctx):
        for b in beats:
            if "when" in b:
                key, op, n = b["when"].split()
                if not {">": len(c.get(key, [])) > int(n), ">=": len(c.get(key, [])) >= int(n)}[op]:
                    continue
            if "each" not in b:
                one(b, ctx)
                continue
            src = {"sections": secs, "items": ctx.get("sec", {}).get("items", []), "shots": ctx.get("item", {}).get("shots", [])}.get(b["each"], c.get(b["each"], []))
            for i, x in enumerate(src):
                cx = {**ctx, "i": i, "x": x}
                if b["each"] == "sections" and "beats" in b:
                    cx.update(si=i + 1, sec=x)
                if b["each"] == "items":
                    cx.update(ii=i + 1, item=x)
                walk(b["beats"], cx) if "beats" in b else one(b, cx)

    walk(plan["beats"], {})
    return {"title": c["title"], "kicker": c.get("kicker", ""), "voice": c.get("voice"), "end_lines": c.get("end_lines", []), "footer": c.get("footer"),
            "kinds": c.get("sources", {}), "compare": c.get("compare", []),
            "segments": [{"chapter": s["name"], "items": [it["name"] for it in s.get("items", [])]} for s in secs], "scenes": scenes}


P = expand(PLAN, CONTENT)
th = PLAN.get("theme", "neutral")
THEME = json.loads((Path(th) if th.endswith(".json") else SKILL / "themes" / f"{th}.json").read_text(encoding="utf-8"))
W, H, FPS, GAP = 1920, 1080, 30, 0.4   # GAP:每句念完後留的空白(秒)

C = THEME["colors"]
FONT = ", ".join(f"'{f}'" for f in THEME["fonts"])
SUB = THEME["sizes"]["subtitle"]
SEGS, COMPARE, KINDS = P.get("segments", []), P.get("compare", []), P.get("kinds", {})
SCENES = P["scenes"]
LAST = len(SEGS) + 1


def text_width(s, size):
    return sum(size * (0.56 if ord(ch) < 128 else 1.0) for ch in s)


NO_LINE_START = "，。、：；！？」）,.:;!?)"


def wrap(s, size, max_w):
    """英文字與數字整段不拆;標點不放行首。"""
    lines, cur = [], ""
    for tok in re.findall(r"[A-Za-z0-9.!_\-/]+|.", s):
        if text_width(cur + tok, size) <= max_w or not cur or tok in NO_LINE_START:
            cur += tok
        else:
            lines.append(cur.rstrip())
            cur = tok.lstrip()
    return lines + ([cur] if cur else [])


def text(x, y, s, size, fill, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>'


def block(x, y, s, size, fill, max_w, weight=400, anchor="start"):
    return "".join(text(x, y + i * size * 1.4, ln, size, fill, weight, anchor) for i, ln in enumerate(wrap(s, size, max_w)))


SUB_LINES = max((len(wrap(s.get("say", ""), SUB, 1600)) for s in SCENES), default=1)   # 全片最長那句字幕幾行
SUB_TOP = H - 40 - (SUB_LINES - 1) * SUB * 1.4 - SUB                                  # 字幕最高會到哪;別的字排在它上面


def subtitle(s):
    lines = wrap(s, SUB, 1600)
    y0 = H - 40 - (len(lines) - 1) * SUB * 1.4
    return "".join(text(W / 2, y0 + i * SUB * 1.4, ln, SUB, C["ink"], 500, "middle") for i, ln in enumerate(lines))


def seg_title(seg):
    if seg == 0:
        return "開場"
    if seg >= LAST:
        return "回顧"
    return (f"第 {seg} 段　" if len(SEGS) > 1 else "") + SEGS[seg - 1]["chapter"]


def bar(title):
    return (f'<rect width="{W}" height="56" fill="{C["bar"]}"/>' + "".join(f'<circle cx="{28 + i * 26}" cy="28" r="8" fill="{C["bar_dots"]}"/>' for i in range(3))
            + text(120, 37, title, 26, C["dim"], 500))


def corner(seg, active, done):
    """右上角:這一段的每件事一顆圓圈;正在講的那件展開成膠囊。"""
    if not 1 <= seg < LAST:
        return ""
    items, out = SEGS[seg - 1]["items"], []
    x = W - 40 - (len(items) - 1) * 46
    for i in range(1, len(items) + 1):
        st = "done" if i in done else ("active" if i == active else "idle")
        out.append(f'<circle cx="{x}" cy="28" r="17" fill="{C[st + "_bg"]}" stroke="{C[st + "_border"]}" stroke-width="2"/>'
                   + text(x, 37, "✓" if st == "done" else str(i), 22, C["ink"], 600, "middle"))
        x += 46
    if active:
        label = wrap(f"{active}　{items[active - 1]}", 26, 1050)[0]
        w = text_width(label, 26) + 48
        out.append(f'<rect x="{W - 24 - w}" y="70" width="{w}" height="50" rx="25" fill="{C["active_bg"]}" stroke="{C["active_border"]}" stroke-width="2"/>'
                   + text(W - w, 104, label, 26, C["ink"], 500))
    return "".join(out)


def item_list(seg, y, ticks):
    out = []
    n = len(SEGS[seg - 1]["items"])
    step = min(92, (SUB_TOP - 50 - y) / max(n - 1, 1))   # 最後一件事留在字幕上面;全片最長那句字幕排成三行時也不疊到
    for i, it in enumerate(SEGS[seg - 1]["items"], 1):
        st = "done" if ticks else "idle"
        out.append(f'<circle cx="260" cy="{y - 12}" r="26" fill="{C[st + "_bg"]}" stroke="{C[st + "_border"]}" stroke-width="2"/>'
                   + text(260, y - 2, "✓" if ticks else str(i), 28, C["ink"], 600, "middle") + text(310, y, it, 36, C["ink"], 500))
        y += step
    return "".join(out)


def footage(sc):
    top, bottom = 140, min(900, SUB_TOP - 30)
    out = [f'<rect x="80" y="{top}" width="{W - 160}" height="{bottom - top}" rx="12" fill="{C["card"]}" stroke="{C["border"]}" stroke-width="3" stroke-dasharray="14 10"/>',
           text(110, top + 44, KINDS.get(sc["kind"], sc["kind"]), 26, C["dim"], 500)]
    if sc.get("panes"):
        n = len(sc["panes"])
        pw = (W - 240 - (n - 1) * 50) / n
        for i, name in enumerate(sc["panes"]):
            x = 120 + i * (pw + 50)
            out.append(f'<rect x="{x}" y="{top + 80}" width="{pw}" height="{bottom - top - 260}" rx="8" fill="#05070c" stroke="{C["border"]}" stroke-width="2"/>'
                       + text(x + 24, top + 120, name, 24, C["accent"], 500))
        out.append(block(W / 2, bottom - 120, sc.get("shot", ""), 34, C["title"], 1600, 500, "middle"))
    else:
        out.append(block(W / 2, (top + bottom) / 2, sc.get("shot", ""), 40, C["title"], 1500, 500, "middle"))
    return "".join(out)


def draw(sc, state):
    kind, seg = sc["kind"], sc["seg"]
    b = [f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>']
    if kind == "title":
        b += [text(W / 2, 470, P.get("kicker", ""), 40, C["dim"], 500, "middle"), block(W / 2, 640, P["title"], 96, C["title"], 1700, 700, "middle")]
    elif kind == "end":
        b.append(block(W / 2, 440, P["title"], 96, C["title"], 1700, 700, "middle"))
        b += [text(W / 2, 600 + i * 50, ln, 30, C["dim"], 400, "middle") for i, ln in enumerate(P.get("end_lines", []))]
    else:
        b.append(bar(seg_title(seg)))
        if kind == "compare":
            b.append(block(W / 2, 220, P["title"], 64, C["title"], 1700, 700, "middle"))
            for r, pair in enumerate(COMPARE):
                y = 380 + r * 260
                shown = [s for s in ("before", "now") if (r, s) in state["revealed"]]
                if shown and pair.get("label"):
                    b.append(text(160, y + 60, pair["label"], 34, C["accent"], 600))
                for j, side in enumerate(shown):
                    yy = y + j * 100
                    b.append(f'<rect x="300" y="{yy}" width="130" height="64" rx="10" fill="{C[side + "_bg"]}"/>'
                             + text(365, yy + 43, "以前" if side == "before" else "現在", 30, C[side + "_text"], 600, "middle")
                             + text(460, yy + 44, pair[side], 36, C["ink"] if side == "now" else C["dim"], 500))
        elif kind == "outline":
            b.append(text(W / 2, 220, f"這支片分 {len(SEGS)} 段", 56, C["title"], 700, "middle"))
            b += [text(560, 330 + i * 92, f"{i}　{s['chapter']}", 44, C["ink"], 500) for i, s in enumerate(SEGS, 1)]
        elif kind == "segcard":
            b += [text(200, 260, f"第 {seg} 段", 40, C["dim"], 500), text(200, 360, SEGS[seg - 1]["chapter"], 80, C["title"], 700), item_list(seg, 500, False)]
        elif kind == "segrecap":
            b += [text(200, 300, f"回顧　{SEGS[seg - 1]['chapter']}", 56, C["title"], 700), item_list(seg, 440, True)]
        elif kind == "recap":
            b.append(text(W / 2, 200, "回顧", 64, C["title"], 700, "middle"))
            step = min(110, (SUB_TOP - 60 - 270) / max(len(SEGS), 1))
            for i, s in enumerate(SEGS):
                on, y = i == sc.get("row"), 270 + i * step
                st = "active" if on else "idle"
                b.append(f'<rect x="300" y="{y}" width="1320" height="{step - 18}" rx="{(step - 18) / 2}" fill="{C[st + "_bg"]}" stroke="{C[st + "_border"]}" stroke-width="2"/>'
                         + text(360, y + (step - 18) / 2 + 14, f"{i + 1}　{s['chapter']}", 44 if on else 36, C["ink"], 600 if on else 400))
            if P.get("footer"):   # 排在最長那句字幕的上面,不會跟字幕疊在一起
                b.append(text(W / 2, SUB_TOP - 24, P["footer"], 24, C["dim"], 400, "middle"))
        else:
            b += [footage(sc), corner(seg, sc.get("item"), state["done"].get(seg, set()))]
        b.append(subtitle(sc.get("say", "")))
    b.append(text(40, 100 if kind not in ("title", "end") else 60, f"粗略預覽 v{VERSION}　電腦的聲音　畫面是草圖", 20, C["dim"]))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{"".join(b)}</svg>'


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"失敗:{' '.join(str(c) for c in cmd[:4])}…\n{r.stderr[-1200:]}")
    return r.stdout


def pick_voice():
    """沒指定語音時:旁白有中文就找系統裡第一個中文的語音(預設的語音多半念不出中文,會整句跳過)。"""
    if not any("\u4e00" <= ch <= "\u9fff" for sc in SCENES for ch in sc.get("say", "")):
        return None
    rows = [ln.split("#")[0].split() for ln in run(["say", "-v", "?"]).splitlines()]
    for want in ("zh_TW", "zh_HK", "zh_CN"):
        for r in rows:
            if len(r) >= 2 and r[-1] == want:
                return " ".join(r[:-1])
    return None


def mmss(s):
    return f"{int(s // 60)}:{s % 60:04.1f}"


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    can_say = shutil.which("say") is not None
    voice = P.get("voice") or (pick_voice() if can_say else None)
    state, clips, tl, t = {"revealed": set(), "done": {}}, [], [], 0.0
    for n, sc in enumerate(SCENES):
        if sc["kind"] == "compare":
            state["revealed"].add((sc["row"], sc["side"]))
        stem = WORK / f"{n:03d}-{sc['id']}"
        stem.with_suffix(".svg").write_text(draw(sc, state), encoding="utf-8")
        run(["rsvg-convert", "-w", W, "-h", H, "-o", stem.with_suffix(".png"), stem.with_suffix(".svg")])
        silent = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        if sc.get("say") and can_say:
            aiff, said = stem.with_suffix(".aiff"), stem.with_suffix(".say.txt")
            if not (aiff.exists() and said.exists() and said.read_text(encoding="utf-8") == sc["say"]):   # 字沒改就不重念
                run(["say", *(["-v", voice] if voice else []), "-o", aiff, sc["say"]])
                said.write_text(sc["say"], encoding="utf-8")
            dur = round(float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", aiff])) + GAP, 2)
            audio = ["-i", aiff]
        elif sc.get("say"):
            dur, audio = round(len(sc["say"]) / 5.0 + GAP, 2), silent
        else:
            dur, audio = float(sc.get("hold", 2)), silent
        clip = stem.with_suffix(".mp4")
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", FPS, "-i", stem.with_suffix(".png"), *audio, "-t", dur, "-af", "apad",
             "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", FPS, "-c:a", "aac", "-ar", "48000", "-ac", "2", clip])
        clips.append(clip)
        tl.append({"id": sc["id"], "seg": sc["seg"], "start": round(t, 2), "end": round(t + dur, 2)})
        t += dur
        if sc.get("done"):
            state["done"].setdefault(sc["seg"], set()).add(sc["item"])
    (WORK / "list.txt").write_text("".join(f"file '{c}'\n" for c in clips), encoding="utf-8")
    first = {}
    for r in tl:
        first.setdefault(r["seg"], r["start"])
    ids, meta = sorted(first), [";FFMETADATA1"]
    for i, seg in enumerate(ids):
        end = first[ids[i + 1]] if i + 1 < len(ids) else t
        meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(first[seg] * 1000)}", f"END={int(end * 1000)}", f"title={seg_title(seg)}"]
    (WORK / "chapters.txt").write_text("\n".join(meta) + "\n", encoding="utf-8")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", WORK / "list.txt", "-i", WORK / "chapters.txt", "-map_metadata", "1", "-c", "copy", OUT])
    (FILM / "work" / "preview-timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    at, out, seg = {r["id"]: r for r in tl}, ["# 稿子(由預覽的程式產生,不要手改)", "", "時間是粗略預覽的(電腦的聲音念的),換成真的旁白會變。", ""], None
    cards = {"title": "片頭卡", "end": "片尾卡", "compare": "以前/現在", "outline": "先列有哪幾段", "segcard": "段名卡、這一段的幾件事", "segrecap": "這一段的回顧", "recap": "全片回顧"}
    for sc in SCENES:
        if sc["seg"] != seg:
            seg = sc["seg"]
            out += ["", f"## {seg_title(seg)}", ""]
            if 1 <= seg < LAST:
                out += [f"{i}. {it}" for i, it in enumerate(SEGS[seg - 1]["items"], 1)] + [""]
            out += ["| 時間 | 場 | 畫面 | 旁白(也是字幕) |", "|---|---|---|---|"]
        item = f"(第 {sc['item']} 件{',做完' if sc.get('done') else ''})" if sc.get("item") else ""
        out.append(f"| {mmss(at[sc['id']]['start'])} | {sc['id']} | {sc.get('shot') or cards.get(sc['kind'], sc['kind'])}{item} | {sc.get('say', '')} |")
    (FILM / "script.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    if shutil.which("magick"):
        run(["magick", "montage", *sorted(WORK.glob("*.png")), "-tile", "6x", "-geometry", "480x270+6+6", "-background", "#000000", WORK / "sheet.png"])
    print(f"{OUT}  {t:.1f} 秒  {len(tl)} 場" + (f"  語音:{voice or '系統預設'}" if can_say else "  (沒有 say:沒有聲音,長度照字數估)"))
    words = sum(len(sc.get("say", "")) for sc in SCENES)
    spoken = sum(r["end"] - r["start"] for r, sc in zip(tl, SCENES) if sc.get("say"))
    if can_say and words and words / max(spoken, 0.1) > 9:
        print(f"  注意:每秒 {words / spoken:.0f} 個字,太快了,多半是這個語音念不出這種語言;在 content 的 voice 指定一個")
    for seg in ids:
        rows = [r for r in tl if r["seg"] == seg]
        print(f"  {seg_title(seg)}:{mmss(rows[0]['start'])}–{mmss(rows[-1]['end'])}({rows[-1]['end'] - rows[0]['start']:.1f} 秒)")
    print(f"自己先看 {WORK / 'sheet.png'}:字幕換行、底部有沒有字疊在一起、角落的圓圈對不對")


if __name__ == "__main__":
    main()
