"""A film from its cues (film.json's cues). Run from the film's folder with $VORGE_PY -I film.py <step>.

  script    script.md, for people to read (made from cues.json; edit cues.json, not script.md)
  tts       work/tts/narration.json, the input of the narrator (spec.narrate: each line's say, a wav and word times back)
  plan      work/plan.json and work/take.tape: every key planned on the word it goes with, the take paced to the narration
  measure   work/keys.json: each key's real time in the take, snapped to the frame where the screen changed
  timeline  work/timeline.json and out/<name>.en.srt: film time of every segment, line and subtitle

Nothing here is measured by hand: key times come from the narration's word times and the take's frames.
"""
import json
import re
import subprocess
import sys
import unicodedata
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402

B = cfg.FILM
CUES = cfg.CUES
WORK, OUT = cfg.WORK, cfg.OUT
TERM = cfg.LOOK["terminal"]
FILM_W = 1920
TTS = WORK / "tts"
TYPING = 0.05  # VHS TypingSpeed: each key and each typed character takes this long
LEAD_IN = 0.8  # the prompt is on screen this long before the first line
GAP = 0.45  # between one line and the next
SETTLE = 0.3  # after the last key of a line, before the next line may start (0.6 until v4: a key at the end of a
# line then left 1.25 s without narration; vorge 2026-12-10: no gap over 1 s but at the chapter cards)
OVER = 0.3  # a card and the take cross-fade this long, at both ends (the next line starts as the card fades out)
TAIL = 1.0  # after the last line of the take
SCALE = cfg.SCALE
# VHS's take runs faster than its tape, more so the bigger the frame: at 1920x976 the first take (2026-12-10) was
# 150.68 s for a 157.82 s tape (0.9547); at 3840x1952 a 5.3 s test came out 3.44 s (0.649), and the first whole take
# with that came out 0.9857 of its plan (0.649 x 0.9857 = 0.6397).
# The tape's sleeps are stretched by this much so that the take keeps the narration's time; measure checks it.
STRETCH = 1 / cfg.stretch(SCALE)


def chapters():
    return {c["id"]: c["title"] for c in CUES["chapters"]}


def cmd_script():
    ch = chapters()
    words = json.loads((TTS / "final/words.json").read_text()) if (TTS / "final/words.json").exists() else {}
    out = list(cfg.F.get("script_head") or [f"# {cfg.NAME}: script", "",
                                            "Made from the cues by `film.py script`. Edit the cues, not this file.", ""])
    if words:
        total = sum(_dur(c["id"]) for c in CUES["cues"] if c.get("say"))
        out += [f"Narration: {total:.1f} s of speech in {sum(1 for c in CUES['cues'] if c.get('say'))} lines.", ""]
    cur = None
    for c in CUES["cues"]:
        if c["chapter"] != cur:
            cur = c["chapter"]
            out += ["", f"## {cur} {ch[cur]}", "", "| id | narration (subtitle) | keys | on screen | look |", "|---|---|---|---|---|"]
        sub = c.get("sub", "")
        if c.get("card"):
            sub = f"*({c['card']} card{', ' + str(c['hold']) + ' s' if c.get('hold') else ''})* " + sub
        for k in c.get("keys", []):
            if k.get("at") and k["at"] != "end":
                sub = re.sub(rf"(?<![\w*])({re.escape(k['at'])})(?![\w*])", r"**\1**", sub, count=1)
        keys = " ".join(_keyname(k) for k in c.get("keys", []))
        say = c.get("say", "")
        reading = f"<br>reads: {say}" if say and _plain(say) != sub.replace("**", "") and "card" not in c else ""
        # a word told how to be said (read as red, c as see); the product's own name is given once at the top
        said = [f"{w} /{p}/" for w, p in re.findall(MARKUP, say) if w != cfg.PRODUCT.get("name")] if MARKUP else []
        if said and not reading:
            reading = "<br>said: " + ", ".join(said)
        dur = f" ({_dur(c['id']):.1f} s)" if words and c.get("say") else ""
        looks = ", ".join(l if isinstance(l, str) else f"{l['t']} ({l.get('at', 'start')})" for l in c.get("look", []))
        out.append(f"| {c['id']} | {sub}{dur}{reading} | {keys} | {c.get('shows', '')} | {looks} |")
    (B / "script.md").write_text("\n".join(out) + "\n")
    print("script.md")


# the narrator's markup for a word told how to be said: a regex, group 1 the word shown, group 2 how it is said
MARKUP = cfg.LOOK.get("narration", {}).get("markup")


def _plain(say):
    return re.sub(MARKUP, r"\1", say) if MARKUP else say


def _keyname(k):
    if "type" in k:
        return f"type “{k['type']}”"
    return {"Escape": "Esc"}.get(k["k"], k["k"])


def cmd_tts():
    TTS.mkdir(parents=True, exist_ok=True)
    scenes = [{"id": c["id"], "text": c["say"], "display": c["sub"]} for c in CUES["cues"] if c.get("say")]
    (TTS / "narration.json").write_text(json.dumps({"scenes": scenes}, indent=1, ensure_ascii=False))
    print(f"{len(scenes)} lines → work/tts/narration.json")


def _dur(cid):
    with wave.open(str(TTS / f"final/takes/{cid}-1.wav")) as w:
        return w.getnframes() / w.getframerate()


def _word_time(ws, word, start_index):
    """The start of the first word at or after start_index that is word (letters only, any case)."""
    norm = lambda s: re.sub(r"[^a-z0-9'↓]", "", s.lower())
    for i in range(start_index, len(ws)):
        if norm(ws[i][0]) == norm(word):
            return ws[i][1], i + 1
    raise SystemExit(f"word {word!r} not in the narration after word {start_index}: {[w[0] for w in ws]}")


def cmd_plan():
    words = json.loads((TTS / "final/words.json").read_text())
    T = LEAD_IN  # take time
    F = 0.0  # film time
    plan = []
    cues = CUES["cues"]
    for n, c in enumerate(cues):
        dur = _dur(c["id"]) if c.get("say") else 0.0
        item = {"id": c["id"], "chapter": c["chapter"], "dur": round(dur, 3)}
        if c.get("card"):
            hold = c.get("hold") or dur + c.get("after", GAP)
            item.update(card=c["card"], film=round(F, 3), hold=round(hold, 3))
            if c.get("say"):
                item["say_film"] = round(F + 0.3, 3)
                hold = max(hold, 0.3 + dur + c.get("after", GAP))
                item["hold"] = round(hold, 3)
            F += hold - (OVER if _take_follows(cues, n) else 0.0)
            plan.append(item)
            continue
        S = T
        V = S + c.get("lead", 0.0)  # the voice starts here: a lead keeps a key (at "start") out of the speech
        keys, wi, last = [], 0, None
        for k in c.get("keys", []):
            at = k.get("at")
            if at == "start":
                t = S
            elif at == "end":
                t = V + dur + 0.15
            elif at:
                wt, wi = _word_time(words[c["id"]], at, wi)
                t = V + wt
            else:
                t = last["t"] + last["len"] + k.get("gap", 0.5)
            if last and t < last["t"] + last["len"] + 0.12:
                t = last["t"] + last["len"] + 0.12
            ln = TYPING * (len(k["type"]) if "type" in k else 1)
            last = {"t": round(t, 3), "len": ln, **({"type": k["type"]} if "type" in k else {"k": k["k"]})}
            keys.append(last)
        end = V + dur
        if keys:
            end = max(end, keys[-1]["t"] + keys[-1]["len"] + SETTLE)
        end += c.get("after", GAP)
        item.update(take=round(S, 3), film=round(F + (S - T), 3), end=round(end, 3), keys=keys)
        if c.get("lead"):
            item["lead"] = c["lead"]
        plan.append(item)
        F += end - T
        T = end
    take_end = T + TAIL
    (WORK / "plan.json").write_text(json.dumps({"take_end": round(take_end, 3), "film_end": round(F, 3), "cues": plan}, indent=1, ensure_ascii=False))
    _tape(plan, take_end)
    print(f"take {take_end:.1f} s, film {F:.1f} s → work/plan.json, work/take.tape")


def _take_follows(cues, n):
    """Whether the take comes back after card n (then the card fades out over it), not another card."""
    return n + 1 < len(cues) and not cues[n + 1].get("card")


def _tape(plan, take_end):
    theme = TERM["theme"]
    lines = ["# Made by film.py plan from the cues; do not edit. Run from the film's folder: vhs work/take.tape",
             "Output work/take/take.mp4",
             f'Set Shell "{cfg.F["sandbox"]["shell"]}"', f'Set FontFamily "{TERM["font"]}"', f"Set FontSize {TERM['font_size'] * SCALE}",
             f"Set Width {FILM_W * SCALE}", f"Set Height {TERM['take_h'] * SCALE}", f"Set Theme {theme}",
             f"Set Padding {TERM['padding'] * SCALE}",
             "Set Framerate 30",
             f"Set TypingSpeed {int(TYPING * 1000)}ms", "",
             "Hide",
             f'Type "{cfg.F["sandbox"]["enter"]}"',
             "Enter", "Sleep 3s", "Show", ""]
    t = 0.0
    for item in plan:
        for k in item.get("keys", []):
            wait = (k["t"] - t) * STRETCH
            if wait > 0:
                lines.append(f"Sleep {int(round(wait * 1000))}ms")
            if "type" in k:
                lines.append(f'Type "{k["type"]}"')
            elif len(k["k"]) == 1:
                lines.append(f'Type "{k["k"]}"')
            else:
                lines.append(k["k"])
            t = k["t"] + k["len"]
    lines.append(f"Sleep {int(round((take_end - t) * STRETCH * 1000))}ms")
    (WORK / "take.tape").write_text("\n".join(lines) + "\n")


def _changes(video):
    """The times of the frames that differ from the one before: grey, 480 wide, a pixel counts when it moved by more
    than 24 levels, a frame counts when at least 4 pixels did. A terminal take is still between keys, so this is every
    key that drew something (and every animation frame after it)."""
    import numpy as np
    W, H = 480, round(480 * TERM["take_h"] / FILM_W)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=avg_frame_rate",
                            "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip()
    num, den = (probe.split("/") + ["1"])[:2]
    fps = float(num) / float(den)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    prev, i, out = None, 0, []
    while True:
        buf = p.stdout.read(W * H)
        if len(buf) < W * H:
            break
        f = np.frombuffer(buf, np.uint8).astype(np.int16)
        if prev is not None and int((np.abs(f - prev) > 24).sum()) >= 4:
            out.append(round(i / fps, 3))
        prev, i = f, i + 1
    p.wait()
    # a burst is changes no more than two frames apart (a toast sliding in, text being typed); keep where each starts
    starts = [t for j, t in enumerate(out) if j == 0 or t - out[j - 1] > 2.5 / fps]
    return starts, i / fps, fps


def _assign(plans, changes, rate):
    """Which burst of change each key made: the keys and the bursts are matched in order, each burst to one key at most,
    so that the take's gap between two matched keys keeps the plan's gap (times the overall rate) as closely as it can.
    A dynamic programme over (key, burst), not the nearest burst key by key: when the take's speed wanders (VHS drops
    frames unevenly, the more so the bigger the frame) a key's window can reach the next key's burst, and the nearest
    burst then belongs to the wrong key (2026-12-10, at 3840x2000: 2-6's Esc took 3-1's burst). Bursts no key made (a
    toast closing) are left over at no cost; a key with no burst that fits is not snapped, at a cost of U."""
    import math
    U, WIN = 1.0, 6.0  # the cost of a key with no burst; how far from the overall rate a key's burst may be (4.0 until
    # v4; draft v5 at 3840x2000 drifted 4.1 s from the overall rate and 2-7's Esc took 3-1's burst)

    def gapcost(p0, b0, p1, b1):
        r = (b1 - b0) / max((p1 - p0) * rate, 1e-3)
        return 4 * math.log(r) ** 2 if r > 0 else math.inf

    cand = [[j for j, b in enumerate(changes) if abs(b - p * rate) <= WIN] for p in plans]
    best = {}  # (key, burst) → (cost, previous (key, burst) or None)
    for k, p in enumerate(plans):
        for j in cand[k]:
            b = changes[j]
            prior = 0.2 * ((b - p * rate) / WIN) ** 2
            c0 = U * k + gapcost(0.0, 0.0, p, b) + prior if b > 0.02 else math.inf  # from the start of the take
            choice = (c0, None)
            for (k0, i), (c, _) in best.items():
                if k0 < k and changes[i] < b - 0.02:
                    c1 = c + U * (k - k0 - 1) + gapcost(plans[k0], changes[i], p, b) + prior
                    if c1 < choice[0]:
                        choice = (c1, (k0, i))
            best[(k, j)] = choice
    end, cost = None, U * len(plans)
    for (k, j), (c, _) in best.items():
        if c + U * (len(plans) - 1 - k) < cost:
            end, cost = (k, j), c + U * (len(plans) - 1 - k)
    hit = {}
    while end is not None:
        hit[end[0]] = changes[end[1]]
        end = best[end][1]
    # a key with no burst: between its matched neighbours, in the plan's proportion
    anchors = [(0.0, 0.0)] + sorted((plans[k], b) for k, b in hit.items())
    out = []
    for k, p in enumerate(plans):
        if k in hit:
            out.append((hit[k], True))
            continue
        before = max((a for a in anchors if a[0] <= p), key=lambda a: a[0])
        after = [a for a in anchors if a[0] > p]
        if after:
            a1 = min(after, key=lambda a: a[0])
            out.append((before[1] + (p - before[0]) * (a1[1] - before[1]) / (a1[0] - before[0]), False))
        else:
            out.append((before[1] + (p - before[0]) * rate, False))
    return out


def cmd_measure():
    plan = json.loads((WORK / "plan.json").read_text())
    video = Path(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == "measure" else WORK / "take/take.mp4"
    changes, length, fps = _changes(video)
    rate = length / plan["take_end"]  # VHS's take runs a little faster than its tape; start from the overall rate
    pk = [(item["id"], k) for item in plan["cues"] for k in item.get("keys", [])]
    found = _assign([k["t"] for _, k in pk], changes, rate)
    keys = [{"cue": cid, "key": k.get("k") or k["type"], "plan": k["t"], "real": round(real, 3), "snapped": snapped}
            for (cid, k), (real, snapped) in zip(pk, found)]
    (WORK / "keys.json").write_text(json.dumps({"take_length": round(length, 3), "fps": fps, "rate": round(rate, 4), "keys": keys},
                                               indent=1, ensure_ascii=False))
    n = sum(k["snapped"] for k in keys)
    print(f"take {length:.2f} s at {fps:g} fps (plan {plan['take_end']:.2f} s, rate {rate:.4f}); {len(keys)} keys, {n} snapped → work/keys.json")
    for k in keys:
        print(f"{k['real']:7.2f}  plan {k['plan']:7.2f}  {k['cue']:5} {k['key']}{'' if k['snapped'] else '  NOT SNAPPED'}")


def cmd_retime():
    """The take put back on the plan, key by key (vorge 2026-12-10). VHS drops frames unevenly, the more so the bigger the
    frame, so one overall rate (STRETCH) cannot keep every key on its word. Every key that drew something (snapped) is an
    anchor: its frame is moved to the planned time of the key; between two anchors the take is stretched or squeezed
    evenly (a terminal is still between keys). STRETCH stays as the rough correction, so the stretch stays near 1.
    The raw take is kept (take/take-raw.mp4, keys-raw.json); take.mp4 becomes the retimed take and is measured again."""
    plan = json.loads((WORK / "plan.json").read_text())
    rawk = json.loads((WORK / "keys.json").read_text())
    take, raw = WORK / "take/take.mp4", WORK / "take/take-raw.mp4"
    take.replace(raw)
    (WORK / "keys-raw.json").write_text(json.dumps(rawk, indent=1, ensure_ascii=False))
    fps = rawk["fps"]
    anchors = [(0.0, 0.0)]
    for k in rawk["keys"]:
        if k["snapped"] and k["plan"] > anchors[-1][0] + 0.05 and k["real"] > anchors[-1][1] + 0.02:
            anchors.append((k["plan"], k["real"]))
    anchors.append((max(plan["take_end"], anchors[-1][0] + 0.1), max(rawk["take_length"], anchors[-1][1] + 0.1)))
    segs = list(zip(anchors[:-1], anchors[1:]))

    def lin(a, b):  # output time for source time T on this piece
        return f"{a[0]:.4f}+(T-{a[1]:.4f})*{(b[0] - a[0]) / (b[1] - a[1]):.6f}"

    expr = lin(*segs[-1])
    for a, b in reversed(segs[:-1]):
        expr = f"if(lt(T,{b[1]:.4f}),{lin(a, b)},{expr})"
    flt = WORK / "take/retime.txt"
    flt.write_text(f"setpts='({expr})/TB',fps={fps:g}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-/vf", str(flt), "-an", "-c:v", "libx264", "-crf", "12",
                    "-preset", "medium", "-pix_fmt", "yuv420p", str(take)], check=True)
    # pieces stretched or squeezed by more than 15%, and whether anything moves inside them (a toast closing, typing)
    changes, _, _ = _changes(raw)
    far = []
    for a, b in segs:
        f = (b[0] - a[0]) / (b[1] - a[1])
        if abs(f - 1) > 0.15:
            moving = [c for c in changes if a[1] + 3 / fps < c < b[1] - 0.02]
            far.append(f"piece: plan {a[0]:7.2f}–{b[0]:7.2f}  x{f:.3f}  " + (f"{len(moving)} changes inside (first at take {moving[0]:.2f})" if moving else "still"))
    print(f"retimed on {len(anchors) - 2} keys ({sum(not k['snapped'] for k in rawk['keys'])} not snapped, not anchors); "
          f"{len(far)} pieces beyond ±15%" + "".join("\n  " + x for x in far))
    cmd_measure()
    k2 = json.loads((WORK / "keys.json").read_text())["keys"]
    off = [k for k in k2 if not k["snapped"] or abs(k["real"] - k["plan"]) > 1.01 / fps]
    print(f"after retiming: {len(k2) - len(off)} of {len(k2)} keys draw within one frame of their planned time"
          + "".join(f"\n  {k['cue']} {k['key']}: plan {k['plan']:.3f}, screen {k['real']:.3f}{'' if k['snapped'] else ' (not snapped)'}" for k in off))


def cmd_timeline():
    plan = json.loads((WORK / "plan.json").read_text())
    measured = json.loads((WORK / "keys.json").read_text())
    keys, take_len = measured["keys"], measured["take_length"]
    words = json.loads((TTS / "final/words.json").read_text())
    drift_points = [(k["plan"], k["real"] - k["plan"]) for k in keys]

    def real(t_plan):  # a planned take time moved by the drift of the last key at or before it
        d = 0.0
        for p, dd in drift_points:
            if p <= t_plan + 1e-6:
                d = dd
        return t_plan + d

    segs, lines, F, take_at, pushed = [], [], 0.0, 0.0, []
    cues = plan["cues"]
    for n, item in enumerate(cues):
        if item.get("card"):
            # a card is a cut: the take stops where it is and goes on after the card
            if segs and segs[-1]["kind"] == "take" and "to" not in segs[-1]:
                segs[-1]["to"] = round(take_at, 3)
            segs.append({"kind": "card", "card": item["card"], "chapter": item["chapter"], "film": round(F, 3), "dur": item["hold"]})
            if item.get("say_film") is not None:
                lines.append({"id": item["id"], "film": round(F + 0.3, 3), "dur": item["dur"]})
            F += item["hold"] - (OVER if _take_follows(cues, n) else 0.0)
            continue
        if not segs or segs[-1]["kind"] != "take" or "to" in segs[-1]:
            segs.append({"kind": "take", "film": round(F, 3), "from": round(take_at, 3)})
        if item.get("keys"):
            # anchor the line on its first key: the key goes on its word
            k0 = item["keys"][0]
            kr = next(k["real"] for k in keys if k["cue"] == item["id"])
            start = kr - (k0["t"] - item["take"])
        else:
            start = real(item["take"])
        seg = segs[-1]
        line_film = seg["film"] + (start - seg["from"]) + item.get("lead", 0.0)
        if lines and line_film < lines[-1]["film"] + lines[-1]["dur"] + 0.15:
            # the take ran faster than planned: never let two lines overlap, even if the key comes a little early
            pushed.append(item["id"])
            line_film = lines[-1]["film"] + lines[-1]["dur"] + 0.15
        lines.append({"id": item["id"], "film": round(line_film, 3), "dur": item["dur"]})
        take_at = real(item["end"])
        F = seg["film"] + (take_at - seg["from"])
    if segs[-1]["kind"] == "take" and "to" not in segs[-1]:
        segs[-1]["to"] = round(min(real(plan["take_end"]), take_len - 0.05), 3)
        F = segs[-1]["film"] + segs[-1]["to"] - segs[-1]["from"]
    film_end = max(F, *(s["film"] + s.get("dur", 0) for s in segs))
    # subtitles: each line cut at its punctuation into pieces of at most 84 characters, timed by its words
    subs = []
    cue_by = {c["id"]: c for c in CUES["cues"]}
    for ln in lines:
        text = cue_by[ln["id"]]["sub"]
        for piece, a, b in _pieces(text, words[ln["id"]], ln["dur"]):
            subs.append({"id": ln["id"], "from": round(ln["film"] + a, 3), "to": round(ln["film"] + b, 3), "text": piece})
    # a piece starts 0.05 s before its first word, so it would overlap the end of the piece before it: end each piece
    # at least one frame (0.04 s at 25 fps) before the next one starts (vorge 2026-12-10), and check none overlap
    for s, nxt in zip(subs, subs[1:]):
        s["to"] = round(min(s["to"], nxt["from"] - 0.04), 3)
    bad = [i for i, (s, nxt) in enumerate(zip(subs, subs[1:]), 1) if s["to"] > nxt["from"] - 0.04 + 1e-6 or s["to"] <= s["from"]]
    if bad:
        sys.exit(f"subtitles {bad} overlap the next one, or end before they start")
    tl = {"film_end": round(film_end, 3), "segments": segs, "lines": lines, "subtitles": subs, "chapters": _chapter_times(segs)}
    (WORK / "timeline.json").write_text(json.dumps(tl, indent=1, ensure_ascii=False))
    OUT.mkdir(exist_ok=True)
    srt = []
    for i, s in enumerate(subs, 1):
        srt += [str(i), f"{_ts(s['from'])} --> {_ts(s['to'])}", _wrap(s["text"]), ""]
    (OUT / f"{cfg.NAME}.en.srt").write_text("\n".join(srt))
    # zh-TW: one piece for each English piece (sub_zh in cues.json), on the same times
    zh, srt = [], []
    for ln in lines:
        en = [s for s in subs if s["id"] == ln["id"]]
        tr = cue_by[ln["id"]].get("sub_zh", [])
        if len(tr) != len(en):
            sys.exit(f"{ln['id']}: {len(en)} English subtitle pieces but {len(tr)} in sub_zh")
        zh += [{**s, "text": t} for s, t in zip(en, tr)]
    for i, s in enumerate(zh, 1):
        srt += [str(i), f"{_ts(s['from'])} --> {_ts(s['to'])}", _wrap_zh(s["text"]), ""]
    (OUT / f"{cfg.NAME}.zh-TW.srt").write_text("\n".join(srt))
    print(f"film {film_end:.1f} s, {len(subs)} subtitles → work/timeline.json, out/{cfg.NAME}.en.srt")
    if pushed:
        print(f"  lines pushed later so they do not overlap: {pushed}")
    for c in tl["chapters"]:
        print(f"  {int(c['film'] // 60)}:{int(c['film'] % 60):02d} {c['title']}")


def _chapter_times(segs):
    ch, out, seen = chapters(), [], set()
    for s in segs:
        cid = s.get("chapter")
        if s["kind"] == "card" and cid not in seen:
            seen.add(cid)
            out.append({"film": s["film"], "id": cid, "title": ch[cid]})
    return out


def _pieces(text, ws, dur):
    """Cut a subtitle at sentence ends, then at commas and colons, into pieces of at most 84 characters, each timed
    from its first word to the start of the next piece (or the end of the line)."""
    parts = re.split(r"(?<=[.?!])\s+", text)
    out = []
    for p in parts:
        if len(p) <= 84:
            out.append(p)
            continue
        sub = re.split(r"(?<=[,:;])\s+", p)
        cur = ""
        for s in sub:
            if cur and len(cur) + 1 + len(s) > 84:
                out.append(cur)
                cur = s
            else:
                cur = f"{cur} {s}".strip()
        out.append(cur)
    # time each piece by counting its words against the narrator's word list (punctuation tokens skipped)
    wt = [w for w in ws if re.search(r"\w", w[0])]
    total = sum(len(re.findall(r"[\w'/↓-]+", p)) for p in out)
    res, idx = [], 0
    for j, p in enumerate(out):
        n = len(re.findall(r"[\w'/↓-]+", p))
        a = wt[min(idx, len(wt) - 1)][1] if wt else dur * idx / max(total, 1)
        idx += n
        b = wt[min(idx, len(wt) - 1)][1] if (wt and j < len(out) - 1) else dur
        res.append((p, max(a - 0.05, 0), b))
    return res


def _wrap(t, width=42):
    if len(t) <= width:
        return t
    words, best = t.split(), None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        score = max(len(a), len(b))
        if best is None or score < best[0]:
            best = (score, a + "\n" + b)
    return best[1]


def _wrap_zh(t, width=18):
    """Two lines at the comma (or pause mark) nearest the middle when a line is wider than width characters, a Latin
    letter counted as half of one (2026-12-11: counted as a whole one, lines that fit were cut in two and left a word
    alone on a line)."""
    if sum(1 if unicodedata.east_asian_width(ch) in "WF" else 0.5 for ch in t) <= width:
        return t
    cuts = [i + 1 for i, ch in enumerate(t[:-1]) if ch in "，、：；"]
    if not cuts:
        cuts = [i for i, ch in enumerate(t) if ch == " "] or [len(t) // 2]
    k = min(cuts, key=lambda i: abs(i - len(t) / 2))
    return t[:k].rstrip() + "\n" + t[k:].lstrip()


def _ts(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


if __name__ == "__main__":
    {"script": cmd_script, "tts": cmd_tts, "plan": cmd_plan, "measure": cmd_measure, "retime": cmd_retime, "timeline": cmd_timeline}[
        sys.argv[1]]()
