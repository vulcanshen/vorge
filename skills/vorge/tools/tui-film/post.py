"""Post-production of a film, from its cues and what the earlier steps measured.

  grid     work/layout/grid.json: the size of a cell in the take, from the panel borders in a frame of it
  build    work/post.json and work/hf-draft (hyperframes, picture only): the take cut for the cards, the camera
           (push-ins), the boxes, the keycap strip, the cards. build joined: work/hf-joined, the same without the fade
           to black at the end, for the film with an ending segment after it (join.py)
  check    the frames after every push-in, shrunk to 400 px wide → work/check/zoom/ (to read on a phone's width)
  report   the checks before every draft → work/check/report.txt: camera moves against line starts, gaps in the
           narration, stretches with nothing moving, how long each conclusion stays, the corner map after every
           push-in, frame 0, every mark at its closest

Camera and boxes are written in the cues as specs (panel:N, popup, toast, text:X, row:X, rows:A..B, @N for inside
panel N; see layout.py) and found on the app's own screen (the tmux replay), never measured by hand.
Run from the film's folder with $VORGE_PY -I post.py <step>.
"""
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402
import layout  # noqa: E402

B = cfg.FILM
WORK, OUT = cfg.WORK, cfg.OUT
CUES = cfg.CUES
TERM, PAGE = cfg.LOOK["terminal"], cfg.LOOK["page"]
FW, FH, SH = 1920, 1080, TERM["take_h"]  # the frame, and the take's part of it (the keycap strip is under it)
PADDING = TERM["padding"]  # the tape's Padding: the first cell starts here
MOVE = 1.2  # a camera move: fast, then slow (ease out); 0.7 eased in and out until v4. vorge 2026-12-10, from the
# explainer channel: a push-in of about 1.1 to 1.3 s, fast then slow, on the start of a line
OVER = 0.3  # a card and the take cross-fade this long (film.py OVER)
FADE = 0.25  # what is put on the take (a lit part, a box, a label) fades in this long, in place
PUSH = 0.03  # the title and install cards grow by this much while they are on, so they are never quite still
MINI_W = 216  # the map of the whole screen in a corner while the camera is pushed in
MINI_M = 22  # its margin from the corner
SMAX = 2.4  # the closest the camera goes
# A bar across the top, like the keycap strip under the take (vorge 2026-12-10: the steps sit at its right as small
# circled numbers and cover none of the take). The take is not shrunk for it: the take has
# an empty edge of about 30 px above its first row and below its last, and 22 px of each is cut, so the letters stay
# 22 px. The take's part of the frame is VH high from TOP; the camera's whole view starts at the take's y OFF.
TOP = 44
VH = SH - TOP
OFF = TOP / 2
FULL = {"s": 1.0, "x": 0.0, "y": OFF}
MINI_H = round(MINI_W * VH / FW)
# the steps (vorge 2026-12-10): in the bar, a circle d wide for each, every pitch px, the
# last ending at x right; the chapter on now drops out of its circle as a capsule under the bar on the right (cap_top,
# cap_h high; its own circle cd wide, its item in bold font px). A step moves in 0.5 s, fast then slow; the preview's
# capsules go to the bar one after another, stagger s apart.
# A chapter's end (user 2026-12-11, after the whole film v10; vorge's way): the chapter's capsule flies from under the
# bar to the middle of the frame, growing k times (about the preview page's capsules), the take behind it dimmed by
# dim; there it is ticked, then turns green, stays, and flies straight home into its circle in the bar, shrinking as
# one piece, its item and then its pill fading on the way so that it lands as the circle (user, after the first
# clip: no stop at the capsule's old place). It leaves read s after the last thing its chapter did came on the screen
# (its last key, its last mark) and beat s after its conclusion line ends (cues.json label; the label is no longer
# shown, user after the first clip: the flight says it). out, tick, hold, back: seconds, eased in and out, no bounce.
# The film's pauses after those lines were made long enough (cues.json after).
STEPS = {"top": TOP, "right": 1896, "d": 26, "pitch": 34, "cap_top": TOP + 10, "cap_h": 40, "cd": 28, "pad": 6, "font": 22,
         "move": 0.5, "stagger": 0.1, "read": 1.2, "beat": 0.3, "k": 1.8, "dim": 0.45, "out": 0.5, "tick": 0.4, "hold": 0.7,
         "back": 0.5, "under": 0.8, "wait": 0.4, "arrive": 0.45, "grow": 0.3}
FLIGHT = STEPS["out"] + STEPS["tick"] + STEPS["hold"] + STEPS["back"]
FULL_BELOW = 1.15  # a push-in smaller than this is not worth a move: stay on the whole screen
HF_GSAP = cfg.ENV["VORGE_GSAP"]
READER = cfg.reader()  # how the app's screens are read: which boxes are panels, and when they make a whole layout
MONO_FILE = cfg.font("mono") or "Courier"  # the labels of the check sheets


def camera_at(cam, t):
    """The camera at film time t, as the draft's camera(t) draws it: s, x, y."""
    cur = dict(FULL)
    for m in cam:
        if m["t"] > t:
            break
        if m["dur"] and t < m["t"] + m["dur"]:
            u = 1 - (1 - (t - m["t"]) / m["dur"]) ** 3
            return {k: cur[k] + (m[k] - cur[k]) * u for k in ("s", "x", "y")}
        cur = m
    return cur


def frame(video, t):
    """One frame of a video in grey, at the video's own size."""
    import numpy as np
    w, h = (int(v) for v in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                                            "-of", "csv=p=0", str(video)], capture_output=True, text=True, check=True).stdout.split(","))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(video), "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w).astype(int)


def cmd_grid():
    """Panel borders are long straight lines: the first and last vertical ones are the centres of columns 0 and 130,
    the top and bottom ones are rows 0 and 29 (the bottom of the panels, from the replay). Measured at the take's own
    size (scaled down, the thin unfocused lines fade below the threshold) and given in the 1920-wide space the film
    shows the take in."""
    import numpy as np
    tl = json.loads((WORK / "timeline.json").read_text())
    S = layout.Screens()
    seg = next(s for s in tl["segments"] if s["kind"] == "take")
    # the line whose middle shows the whole layout (film.json grid_line); without one, the first line on the take
    gl = cfg.F.get("grid_line")
    line = next(l for l in tl["lines"] if (l["id"] == gl if gl else seg["film"] <= l["film"] < seg["film"] + seg["to"] - seg["from"]))
    t_take = seg["from"] + (line["film"] + line["dur"] / 2 - seg["film"])
    f = frame(WORK / "take/take.mp4", t_take)
    H, W = f.shape
    k = W / FW
    m = np.abs(f - np.median(f)) > 30
    col = m[int(60 * k):H - int(80 * k)].sum(axis=0)
    xs = [x / k for x in range(W) if col[x] > 0.7 * (H - 140 * k)]
    row = m[:, int(30 * k):W - int(30 * k)].sum(axis=1)
    ys = [y / k for y in range(H) if row[y] > 0.6 * (W - 60 * k)]
    bottom = max(p["r1"] for p in S.at(t_take)["panels"].values())
    cw = (xs[-1] - xs[0]) / (layout.COLS - 1) if xs else 0
    ch = (ys[-1] - ys[0]) / bottom if ys else 0
    if not (10 < cw < 20 and 20 < ch < 40):  # the font is 22 px in the 1920 space: a cell is about 14 x 30
        raise SystemExit(f"grid: cell {cw:.3f} x {ch:.3f} px from lines at x {xs[:1]}..{xs[-1:]}, y {ys[:1]}..{ys[-1:]}: "
                         "the borders were not found; nothing written")
    # the lines only say where columns 0 and COLS-1 are if the take has COLS columns: check the pitch of the letters.
    # Each letter starts at the same place in its cell, so with the right cell width the starts line up (draft v5's
    # take had 137 columns, the replay 131, and the lines gave a cell 0.6 px too wide)
    starts = []
    for r in range(1, bottom):
        a, b = int((ys[0] + (r - 0.5) * ch + 6) * k), int((ys[0] + (r + 0.5) * ch - 6) * k)
        on = (np.abs(f[a:b] - np.median(f)) > 40).any(axis=0)
        starts += list((np.nonzero(on[1:] & ~on[:-1])[0] + 1) / k)
    starts = np.array(starts)
    pitch = max(np.arange(10.0, 20.0, 0.002), key=lambda w: abs(np.exp(2j * np.pi * starts / w).mean()))
    if abs(pitch - cw) > 0.05:
        raise SystemExit(f"grid: the letters are {pitch:.3f} px apart but the borders give {cw:.3f} px for {layout.COLS} "
                         f"columns: the take has about {(xs[-1] - xs[0]) / pitch + 1:.0f} columns; write that in this "
                         "machine's grid (VORGE_LOCAL) and replay again; nothing written")
    # VHS centres the rows it fits: what is left over goes above and below, so row 0 is below the padding
    x0, y0 = xs[0] - cw / 2, ys[0] - ch / 2
    g = {"cw": round(cw, 4), "ch": round(ch, 4), "x0": round(x0, 2), "y0": round(y0, 2), "pitch": round(float(pitch), 3),
         "from_take_time": round(t_take, 2),
         "lines_x": [round(xs[0], 1), round(xs[-1], 1)], "lines_y": [round(ys[0], 1), round(ys[-1], 1)], "bottom_row": bottom,
         "take_scale": k}
    (WORK / "layout/grid.json").write_text(json.dumps(g, indent=1))
    print(f"cell {cw:.3f} x {ch:.3f} px (from lines at x {xs[0]:.1f}..{xs[-1]:.1f}, y {ys[0]:.1f}..{ys[-1]:.1f}; take at x{k:g}) "
          "→ work/layout/grid.json")


class Film:
    """Film time ↔ take time ↔ replay time, and what is on the screen at a film time."""

    def __init__(self):
        self.tl = json.loads((WORK / "timeline.json").read_text())
        self.plan = json.loads((WORK / "plan.json").read_text())
        self.meas = json.loads((WORK / "keys.json").read_text())
        self.words = json.loads((WORK / "tts/final/words.json").read_text())
        self.grid = json.loads((WORK / "layout/grid.json").read_text())
        self.S = layout.Screens()
        self.takes = [s for s in self.tl["segments"] if s["kind"] == "take"]
        self.lines = {l["id"]: l for l in self.tl["lines"]}
        # every key: cue, label, film time (the frame where the screen changed)
        self.keys = []
        pk = [(item["id"], k) for item in self.plan["cues"] for k in item.get("keys", [])]
        for (cid, k), m, r in zip(pk, self.meas["keys"], self.S.keys):
            assert cid == m["cue"] == r["cue"], (cid, m, r)
            self.keys.append({"cue": cid, "k": k.get("k"), "type": k.get("type"), "take": m["real"],
                              "film": self.film_of_take(m["real"]), "sent": r["sent"]})

    def film_of_take(self, t):
        for s in self.takes:
            if s["from"] - 1e-6 <= t <= s["to"] + 1e-6:
                return round(s["film"] + t - s["from"], 3)
        return None

    def take_of_film(self, t):
        # a line after a card starts where the take does, give or take the rounding of the two (0.01 s in draft v5)
        for s in self.takes:
            if s["film"] - 0.05 <= t <= s["film"] + s["to"] - s["from"] + 0.05:
                return min(max(s["from"] + t - s["film"], s["from"]), s["to"])
        return None

    def screen(self, t):
        tau = self.take_of_film(t)
        sig = tau
        for k in self.keys:
            if k["take"] <= tau:
                sig = k["sent"] + (tau - k["take"])
        return self.S.at(sig)

    def segment_of(self, t):
        return next((s for s in self.takes if s["film"] - 1e-6 <= t < s["film"] + s["to"] - s["from"]), None)

    def when(self, cid, at):
        """A time in a line: start | end | key:N | a word of it; any of them +/-seconds. Another line's: its id first
        (4-8 key:0), for a part that stays on over the next lines (one box, not one a line that fades and comes again)."""
        other = re.match(r"^(\d+-\d+) (.+)$", at)
        if other:
            cid, at = other.groups()
        m = re.match(r"^(.*?)([+-]\d+(?:\.\d+)?)?$", at)
        base, d = m.group(1), float(m.group(2) or 0)
        ln = self.lines[cid]
        if base == "start":
            t = ln["film"]
        elif base == "end":
            t = ln["film"] + ln["dur"]
        elif base.startswith("key:"):
            t = [k for k in self.keys if k["cue"] == cid][int(base[4:])]["film"]
        else:
            ws = [w for w in self.words[cid] if re.sub(r"\W", "", w[0]).lower() == re.sub(r"\W", "", base).lower()]
            if not ws:
                raise SystemExit(f"{cid}: no word {base!r}")
            t = ln["film"] + ws[0][1]
        return round(t + d, 3)

    def rect(self, specs, t, look_ahead=1.5):
        """The cell rectangle around every spec at film time t (or a little later, for what is still opening)."""
        for dt in [x * 0.1 for x in range(int(look_ahead * 10) + 1)]:
            s = self.screen(t + dt)
            rs = [layout.find(s, sp) for sp in specs]
            if all(rs):
                return (min(r[0] for r in rs), min(r[1] for r in rs), max(r[2] for r in rs), max(r[3] for r in rs))
        return None

    def px(self, r):
        g = self.grid
        return (g["x0"] + r[0] * g["cw"], g["y0"] + r[1] * g["ch"], g["x0"] + (r[2] + 1) * g["cw"], g["y0"] + (r[3] + 1) * g["ch"])


def framing(px_rect):
    """The camera for a pixel rectangle: scale and the top-left of the view, kept inside the take's part of the frame."""
    x0, y0, x1, y1 = px_rect
    m = 28
    s = min(FW / (x1 - x0 + 2 * m), VH / (y1 - y0 + 2 * m), SMAX)
    if s < FULL_BELOW:
        return dict(FULL)
    vw, vh = FW / s, VH / s
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return {"s": round(s, 3), "x": round(min(max(cx - vw / 2, 0), FW - vw), 1),
            "y": round(min(max(cy - vh / 2, OFF), OFF + VH - vh), 1)}


def on_frame(b, v):
    """Where a mark on the take (x, y, w, h in the take) is in the frame with the camera at v: x0, y0, x1, y1."""
    return ((b["x"] - v["x"]) * v["s"], TOP + (b["y"] - v["y"]) * v["s"], (b["x"] + b["w"] - v["x"]) * v["s"],
            TOP + (b["y"] + b["h"] - v["y"]) * v["s"])


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def capsule(post, k):
    """Where chapter k's step capsule is in the frame, 6 px round it: x0, y0, x1, y1 (its item's width from the font's
    advance, 0.6 em; the draft measures it, the same)."""
    g = STEPS
    w = g["pad"] + g["cd"] + 10 + len(post["steps"]["items"][k]) * g["font"] * 0.6 + 16
    return g["right"] - w - 6, g["cap_top"] - 6, g["right"] + 6, g["cap_top"] + g["cap_h"] + 6


def cmd_build():
    F = Film()
    notes = []
    # ---- the camera: whole screen at every cut (each chapter starts there), then the moves written in cues.json
    cam = []  # {t, dur, s, x, y, cue}
    for s in F.takes:
        cam.append({"t": s["film"], "dur": 0, **FULL, "cue": "cut"})
    for c in CUES["cues"]:
        for m in c.get("cam", []):
            t = F.when(c["id"], m["at"])
            if m.get("cut"):
                t0, dur = F.segment_of(t + 0.01)["film"], 0
            else:
                t0, dur = t, MOVE
            r = None
            if m["to"] == "full":
                fr = dict(FULL)
            else:
                tf = F.when(c["id"], m["find"]) if m.get("find") else t0 + dur
                r = F.rect(m["to"], tf)
                if r is None:
                    raise SystemExit(f"{c['id']}: camera target {m['to']} not on the screen at {tf:.2f}")
                fr = framing(F.px(r))
            # a move never starts on the frame a key changes the screen
            near = [k["film"] for k in F.keys if abs(k["film"] - t0) < 0.12]
            if near and dur:
                t0 = round(max(near) + 0.15, 3)
            cam.append({"t": round(t0, 3), "dur": dur, **fr, "cue": c["id"], "to": m["to"], "cells": r,
                        "find": F.when(c["id"], m["find"]) if m.get("find") else round(t0 + dur, 3)})
    cam.sort(key=lambda x: (x["t"], x["dur"] != 0))
    # checks: one move per line; a hold on the whole screen after each cut
    for ln in F.tl["lines"]:
        n = sum(1 for m in cam if m["dur"] and ln["film"] <= m["t"] < ln["film"] + ln["dur"])
        if n > 1:
            notes.append(f"{ln['id']}: {n} camera moves while it is spoken")
    for s in F.takes:  # every chapter starts on the whole screen: how long before the first move
        first = next((m for m in cam if m["dur"] and m["t"] >= s["film"]), None)
        if first and first["t"] - s["film"] < 1.0:
            notes.append(f"{first['cue']}: moves {first['t'] - s['film']:.1f} s after the cut")

    def cam_at(t):
        cur = dict(FULL)
        for m in cam:
            if m["t"] <= t:
                if m["dur"] and t < m["t"] + m["dur"]:
                    return None  # moving
                cur = m
        return cur

    # ---- the parts the narration talks about (vorge 2026-12-10, from the explainer channel): the rest of the take is
    # dimmed to half (the text still reads), the part is lit; within a line the parts light one by one and stay lit.
    # A small part also gets a box, and a ring that spreads once ("look here"). Nothing slides or bounces.
    spots, cardboxes = [], []
    parts = json.loads((WORK / "cards/install.json").read_text())
    for c in CUES["cues"]:
        if c.get("card"):
            for lk in c.get("look", []):
                r = parts[lk["t"].split(":", 1)[1]]
                cardboxes.append({"cue": c["id"], "spec": lk["t"], "from": F.when(c["id"], lk["at"]),
                                  "to": F.when(c["id"], lk.get("until", "end+0.4")), "x": r[0], "y": r[1], "w": r[2], "h": r[3]})
            continue
        for lk in c.get("look", []):
            lk = {"t": lk} if isinstance(lk, str) else lk
            t_in = F.when(c["id"], lk.get("at", "start"))
            t_out = F.when(c["id"], lk.get("until", "end+0.4"))
            r = F.rect([lk["t"]], t_in, 1.0)
            if r is None:
                notes.append(f"{c['id']}: {lk['t']} not on the screen at {t_in:.2f}; left out")
                continue
            # a lit part ends when it goes away (a toast closing), or when a popup or toast opens that it is not in
            before = {(p["c0"], p["r0"], p["c1"], p["r1"]) for p in F.screen(t_in)["popups"]}
            t = t_in + 0.1
            while t < t_out:
                sc = F.screen(t)
                if layout.find(sc, lk["t"]) is None:
                    t_out = t
                    break
                new = [p for p in sc["popups"] if (p["c0"], p["r0"], p["c1"], p["r1"]) not in before
                       and not (p["c0"] <= r[0] and p["r0"] <= r[1] and r[2] <= p["c1"] and r[3] <= p["r1"])]
                if new:
                    t_out = t
                    break
                t += 0.1
            x0, y0, x1, y1 = F.px(r)
            v = cam_at(t_in + 0.3) or cam_at(t_in + MOVE + 0.3) or FULL
            vw, vh = FW / v["s"], VH / v["s"]
            share = (min(x1, v["x"] + vw) - max(x0, v["x"])) * (min(y1, v["y"] + vh) - max(y0, v["y"])) / (vw * vh)
            # it has to be in the view the camera holds (draft v7: a box was drawn beyond it and nobody saw it): a box or a
            # ring all of it; a part only lit (rows across a wide panel, read from the left) its first letter
            small = lk["t"].split(":")[0] in ("text", "row", "rows", "lines")
            outlined = (lk.get("box", False) and small) or lk.get("ring", False)
            ax1, ay1 = (x1, y1) if outlined else (x0 + F.grid["cw"], y0 + F.grid["ch"])
            inside = max(0, min(ax1, v["x"] + vw) - max(x0, v["x"])) * max(0, min(ay1, v["y"] + vh) - max(y0, v["y"])) / (
                (ax1 - x0) * (ay1 - y0))
            if inside < 0.98:
                raise SystemExit(f"{c['id']}: {lk['t']} ({'its outline' if outlined else 'its first letter'}) is {1 - inside:.0%} "
                                 f"beyond the view at {t_in:.2f}: found at cells {r}; is it the one meant? (layout.count gives "
                                 f"{layout.count(F.screen(t_in), lk['t'])} places)")
            n = layout.count(F.screen(t_in), lk["t"])
            if n > 1:
                notes.append(f"{c['id']}: {lk['t']} matches {n} places; the first is taken (cells {r}): look at its frame")
            if share > 0.5:
                notes.append(f"{c['id']}: {lk['t']} left out: it fills {share:.0%} of the view already")
                continue
            spots.append({"cue": c["id"], "spec": lk["t"], "from": round(t_in, 3), "to": round(t_out, 3),
                          "x": round(x0 - 5, 1), "y": round(y0 - 3, 1), "w": round(x1 - x0 + 10, 1), "h": round(y1 - y0 + 6, 1),
                          "box": lk.get("box", False) and small, "ring": lk.get("ring", False)})
    # ---- keycaps
    caps = []
    for k in F.keys:
        if k["type"]:
            caps.append({"t": k["film"], "text": k["type"], "typed": True})
        else:
            caps.append({"t": k["film"], "text": cap_label(k["k"]), "typed": False})
    # ---- cards, chapters
    segs = F.tl["segments"]
    cards = []
    for i, sg in enumerate(segs):
        if sg["kind"] != "card":
            continue
        prev_take = i > 0 and segs[i - 1]["kind"] == "take"
        next_take = i + 1 < len(segs) and segs[i + 1]["kind"] == "take"
        name = {"title": "title", "install": "install", "thumb": "thumb"}.get(sg["card"], f"chapter-{sg['chapter']}")
        layers = [f"{name}-{n}" for n in range(3)] if sg["card"] == "chapter" else [name]
        cards.append({**sg, "fin": OVER if prev_take else 0.0, "fout": OVER if next_take else 0.0, "layers": layers})
    chap = {c["id"]: c["title"] for c in CUES["chapters"]}
    numbered = [c["id"] for c in CUES["chapters"] if any(s["card"] == "chapter" and s["chapter"] == c["id"] for s in cards)]
    strip_titles = [{"film": c["film"], "n": numbered.index(c["id"]) + 1 if c["id"] in numbered else 0, "title": c["title"]}
                    for c in F.tl["chapters"]]
    card_starts = sorted(s["film"] for s in cards)

    def next_card(t):
        return next((x for x in card_starts if x > t + 0.01), F.tl["film_end"])

    # ---- the chapter's conclusion: its line (its label is not shown since 2026-12-11, the step's flight says it; the
    # text is kept to check that the narration says it); and the line of what the film shows
    conclusions, agendas = [], []
    for c in CUES["cues"]:
        if c.get("label"):
            conclusions.append({"cue": c["id"], "text": c["label"], "end": F.when(c["id"], "end")})
        if c.get("agenda"):
            a = c["agenda"]
            t0 = F.when(c["id"], "start")
            agendas.append({"cue": c["id"], "from": t0, "to": round(next_card(t0) + OVER, 3), "check": a.get("check", False),
                            "head": a.get("head", ""), "title": a.get("title", ""),
                            "items": [{"text": x, "t": F.when(c["id"], w)} for x, w in a["items"]]})
    # ---- the steps (vorge 2026-12-10, from the frames of a film the user pointed to; a description of it was not
    # enough): the preview is a page of its own, a small label, a big title and a column of capsules (a circled number
    # and its item) coming in as they are named; then the capsules go one after another to the bar's right, each
    # shrinking into its circled number. At each chapter its capsule drops out of its circle to just under the bar
    # (its place in the row left empty); at the chapter's end it flies to the middle, is ticked and turns green, and
    # flies home into its circle (2026-12-11, STEPS). The recap is the same page again: the circles in the bar fly into
    # its rows, opening into their capsules, and each is lit as it is named (2026-12-11).
    pre = next(a for a in agendas if not a["check"])
    rec = next(a for a in agendas if a["check"])
    chap_cards = [s for s in cards if s["card"] == "chapter"]
    n_st = len(pre["items"])
    if len(chap_cards) != n_st or len(rec["items"]) != n_st:
        raise SystemExit(f"{n_st} steps, {len(rec['items'])} in the recap, {len(chap_cards)} chapter cards")
    fly = STEPS["stagger"] * (n_st - 1) + STEPS["move"]
    # to the bar once the preview is said, and there before the first chapter card comes over the page
    collapse = round(max(pre["items"][-1]["t"] + 0.9, min(F.when(pre["cue"], "end"), next_card(pre["from"]) - fly - 0.4)), 3)
    if collapse + fly > next_card(pre["from"]) - 0.1:
        notes.append(f"steps: the preview reaches the bar at {collapse + fly:.2f}, under the chapter card at {next_card(pre['from']):.2f}")
    st_ch = []
    for k, sc in enumerate(chap_cards):
        go = round(sc["film"] + sc["dur"] + 0.2, 3)
        end = chap_cards[k + 1]["film"] if k + 1 < n_st else rec["from"]
        cc = next(x for x in conclusions if go < x["end"] < end)  # the chapter's conclusion line
        ids = [c["id"] for c in CUES["cues"] if c["chapter"] == sc["chapter"]]
        ids = ids[:ids.index(cc["cue"]) + 1]  # its lines up to that one
        last = max([x["film"] for x in F.keys if x["cue"] in ids] + [s["from"] for s in spots if s["cue"] in ids])
        # its flight once that line is said and the last thing it did has been seen, not while the camera moves (the
        # take holds still under it), starting on a frame so that the frames it leaves and lands on are exact
        fly = max(cc["end"] + STEPS["beat"], last + STEPS["read"])
        while True:
            m = next((m for m in sorted(cam, key=lambda m: m["t"]) if m["dur"] and m["t"] < fly + FLIGHT
                      and m["t"] + m["dur"] > fly), None)
            if not m:
                break
            fly = m["t"] + m["dur"] + 0.1
        fly = math.ceil(fly * 30 - 1e-6) / 30
        back = fly + FLIGHT
        if back > end - 0.1:
            notes.append(f"steps: chapter {k + 1} lands in its circle at {back:.2f}, the next card (or the recap) at "
                         f"{end:.2f}: lengthen the pause after its conclusion")
        st_ch.append({"hide": round(sc["film"] + sc["fin"], 3), "go": go, "fly": round(fly, 4),
                      "done": round(fly + STEPS["out"], 4), "back": round(back, 4)})
    # the recap: its page comes, the circles wait in the bar, then fly one after another into their rows (vorge
    # 2026-12-11, from the management film); all there before the first is named
    listed = round(rec["from"] + FADE + STEPS["wait"] + STEPS["stagger"] * (n_st - 1) + STEPS["arrive"], 3)
    if listed > rec["items"][0]["t"] - 0.2:
        notes.append(f"steps: the recap's list is all there at {listed:.2f}, its first is named at {rec['items'][0]['t']:.2f}")
    steps = {"items": [x["text"] for x in pre["items"]], "head": pre["head"], "title": pre["title"], "geom": STEPS,
             "pre": {"from": pre["from"], "at": [x["t"] for x in pre["items"]], "collapse": collapse, "fly": round(fly, 3)},
             "chapters": st_ch,
             "recap": {"from": rec["from"], "listed": listed, "at": [x["t"] for x in rec["items"]], "to": rec["to"],
                       "head": rec["head"],
                       "title": rec["title"]}}
    # ---- the map of the whole screen while the camera is pushed in: the panels, the part the camera went to lit
    minis = []
    moves = [m for m in cam if m["dur"]]
    # the map is always the start screen's panels (vorge: the main picture is the app's start screen); a popup on top
    # of them hides a panel from the screen's own list, so the list is taken once, from the first screen whose panels
    # make a whole layout (the reader's tiles)
    # (no such screen, e.g. without a reader: no map)
    home = next((x for x in F.S.screens if READER.tiles(list(x["panels"].values()), layout.COLS, layout.ROWS)), None)
    names = list(home["panels"]) if home else []
    pans = [(p["c0"], p["r0"], p["c1"], p["r1"]) for p in home["panels"].values()] if home else []
    # the first that covers nothing; any corner (draft v8, vorge 2026-12-10), the top right under the step's capsule.
    # Where it goes, in the frame
    CORNERS = ("tr", "tl", "br", "bl")

    def corner_xy(c):
        x = FW - MINI_M - MINI_W if c[1] == "r" else MINI_M
        if c[0] == "b":
            return x, TOP + VH - MINI_M - MINI_H
        return x, STEPS["cap_top"] + STEPS["cap_h"] + 14 if c == "tr" else TOP + MINI_M
    for i, m in enumerate(moves):
        if m["s"] < FULL_BELOW or not m.get("cells") or not home:
            continue
        nxt = next((x["t"] for x in cam if x["t"] > m["t"] + 0.01), F.tl["film_end"])
        r = m["cells"]
        area = lambda a: max(0, a[2] - a[0] + 1) * max(0, a[3] - a[1] + 1)
        inter = lambda a, b: (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))
        # each thing the camera went to, on the screen it was found on (up to 1.5 s after the find time, like F.rect: a
        # popup still opening); it lights the popup it is in, or else the start screen's panel its middle is in. A
        # cells: spec is a place kept for something still to come, not a thing, and lights nothing.
        sc, parts, pops, lit = F.screen(m["find"]), [], [], []
        for sp in m["to"]:
            if sp.startswith("cells:"):
                continue
            for dt in [x * 0.1 for x in range(16)]:
                s2 = F.screen(m["find"] + dt)
                p2 = layout.find(s2, sp)
                if p2:
                    break
            if not p2:
                continue
            parts.append(p2)
            cx, cy = (p2[0] + p2[2]) / 2, (p2[1] + p2[3]) / 2
            inside = [(p["c0"], p["r0"], p["c1"], p["r1"]) for p in s2["popups"] if p["c0"] <= cx <= p["c1"] and p["r0"] <= cy <= p["r1"]]
            if inside:
                pp = min(inside, key=area)
                if pp not in pops:
                    pops.append(pp)
                continue
            n = next((n for n, p in enumerate(pans) if p[0] <= cx <= p[2] and p[1] <= cy <= p[3]), None)
            if n is not None and n not in lit:
                lit.append(n)
        # which corner: the one that covers less of what is written on the screen in this view (top right if equal)
        g = F.grid
        best = None
        for corner in CORNERS:
            mx, my = corner_xy(corner)
            covered = 0
            for row in range(layout.ROWS):
                for col in range(layout.COLS):
                    ch = sc["grid"][row][col]
                    if not ch or ch == " " or ch in "─━│┃┌┐└┘┏┓┗┛╭╮╰╯":
                        continue
                    px = (g["x0"] + (col + 0.5) * g["cw"] - m["x"]) * m["s"]
                    py = TOP + (g["y0"] + (row + 0.5) * g["ch"] - m["y"]) * m["s"]
                    if mx - 6 <= px <= mx + MINI_W + 6 and my - 6 <= py <= my + MINI_H + 6:
                        covered += 1
            on_target = False  # the map over any one of the things the camera went to (each apart, not their union)
            for pr in parts or [r]:
                tx0, ty0, tx1, ty1 = F.px(pr)
                vx0, vy0, vx1, vy1 = ((tx0 - m["x"]) * m["s"], TOP + (ty0 - m["y"]) * m["s"], (tx1 - m["x"]) * m["s"],
                                      TOP + (ty1 - m["y"]) * m["s"])
                on_target = on_target or not (vx1 < mx - 6 or vx0 > mx + MINI_W + 6 or vy1 < my - 6 or vy0 > my + MINI_H + 6)
            key = (on_target, covered, CORNERS.index(corner))
            if best is None or key < best[0]:
                best = (key, corner)
        (on_target, covered, _), corner = best
        minis.append({"cue": m["cue"], "from": m["t"], "to": round(nxt + MOVE, 3), "corner": corner, "xy": corner_xy(corner),
                      "covered": covered,
                      "on_target": on_target, "panels": pans, "names": names, "lit": lit, "pops": pops, "target": r})
    post = {"film_end": F.tl["film_end"], "camera": cam, "spots": spots, "cardboxes": cardboxes, "caps": caps, "cards": cards,
            "chapters": strip_titles, "chapter_titles": chap, "conclusions": conclusions, "agendas": agendas, "steps": steps, "minis": minis,
            "grid": {k: F.grid[k] for k in ("cw", "ch", "x0", "y0")}, "corner": CUES.get("corner") or cfg.LOOK["page"].get("corner", ""),
            "typing": 0.05 * F.meas["rate"], "installDur": round(sum(s["dur"] for s in cards if s["card"] == "install"), 3)}
    # post.py build joined: the film with an ending segment after it (join.py) does not go out to black; the cut goes
    # straight to the ending's chapter card (vorge 2026-12-10). Its own page (work/hf-joined); post.json stays the
    # film's own
    joined = sys.argv[2:3] == ["joined"]
    if joined:
        post["fade_out"] = 0
    else:
        (WORK / "post.json").write_text(json.dumps(post, indent=1, ensure_ascii=False))
    # ---- the hyperframes project (picture only; the sound is mixed apart and put with it in tools/mix.py)
    hf = WORK / ("hf-joined" if joined else "hf-draft")
    (hf / "media").mkdir(parents=True, exist_ok=True)
    for old in (hf / "media").glob("*.png"):
        old.unlink()
    shutil.copyfile(WORK / "take/take.mp4", hf / "media/take.mp4")
    shutil.copyfile(HF_GSAP, hf / "gsap.min.js")
    clips = []
    for n, s in enumerate(F.takes):
        # a take that a card comes after goes on under the card while it fades in
        i = segs.index(s)
        more = OVER if i + 1 < len(segs) and segs[i + 1]["kind"] == "card" else 0.0
        clips.append(f'    <video id="take-{n + 1}" class="clip take" src="media/take.mp4" muted data-start="{s["film"]}" '
                     f'data-duration="{round(s["to"] - s["from"] + more, 3)}" data-media-start="{s["from"]}"></video>')
    cardimgs = []
    for n, s in enumerate(cards):
        for j, name in enumerate(s["layers"]):
            shutil.copyfile(WORK / f"cards/{name}.png", hf / f"media/{name}.png")
            cardimgs.append(f'  <img id="card-{n + 1}-{j}" class="clip card" data-card="{n}" data-layer="{j}" src="media/{name}.png" '
                            f'data-start="{s["film"]}" data-duration="{s["dur"]}">')
    D = round(F.tl["film_end"], 3)
    (hf / "index.html").write_text(page_html(post, clips, cardimgs, D))
    # ---- checks: every camera move against the start of the line it is on (vorge: within 0.3 s); keys and the moves
    starts = sorted(l["film"] for l in F.tl["lines"])
    table = []
    for m in moves:
        near = min(starts, key=lambda x: abs(x - m["t"]))
        table.append({"cue": m["cue"], "t": m["t"], "line_start": near, "off": round(m["t"] - near, 2), "s": m["s"]})
    for k in F.keys:
        mv = next((m for m in moves if m["t"] <= k["film"] < m["t"] + m["dur"]), None)
        if mv and k["film"] - mv["t"] < 0.5:
            notes.append(f"{k['cue']} {k['k'] or k['type']}: the key draws {k['film'] - mv['t']:.2f} s into a camera move "
                         f"(the camera is not there yet)")
    (WORK / "check").mkdir(exist_ok=True)
    (WORK / "check/camera-starts.json").write_text(json.dumps(table, indent=1))
    far = [x for x in table if abs(x["off"]) > 0.3]
    print(f"{'' if joined else 'work/post.json, '}{hf.relative_to(B)}/index.html: {D:.1f} s, {len(moves)} camera moves ({len(far)} more than 0.3 s from "
          f"a line's start), {len(spots)} lit parts, {len(conclusions)} conclusions, {len(minis)} maps, {len(caps)} keycaps")
    for x in far:
        print(f"  camera {x['cue']} at {x['t']:.2f}: {x['off']:+.2f} s from the line starting {x['line_start']:.2f}")
    for n in notes:
        print("  note:", n)


def cmd_check():
    """After every push-in, and in the middle of every card, one frame of the draft shrunk to 400 px wide (a phone held
    upright, the video across it)."""
    post = json.loads((WORK / "post.json").read_text())
    video = OUT / f"{cfg.NAME}-draft-{cfg.version()}-picture.mp4"
    d = WORK / "check/zoom"
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("*.png"):  # frames of an earlier draft
        old.unlink()
    rows = []
    for m in post["camera"]:
        if not m["dur"] or m["s"] == 1.0:
            continue
        t = m["t"] + m["dur"] + 0.5
        f = d / f"{m['cue']}-{t:06.2f}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(video), "-frames:v", "1", "-vf", "scale=400:-1", str(f)], check=True)
        rows.append(f"{m['cue']:5} {t:7.2f}  x{m['s']:.2f}  {m['to']}  → {f.relative_to(B)}")
    # one frame of every card, in its middle (vorge 2026-12-10: a 6-second overview can miss the chapter cards)
    for c in post["cards"]:
        t = c["film"] + c["dur"] / 2
        f = d / f"card-{c['chapter']}-{c['card']}-{t:06.2f}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(video), "-frames:v", "1", "-vf", "scale=400:-1", str(f)], check=True)
        rows.append(f"card  {t:7.2f}  {c['card']} {c['chapter']}  → {f.relative_to(B)}")
    print("\n".join(rows))


def cmd_report():
    """The checks vorge asked for with draft v5 (2026-12-10), into work/check/report.txt and work/check/report/:
    every camera move against the start of its line; every stretch of more than 1 s without narration (the chapter cards
    apart); every stretch of more than 5 s with nothing changing on the screen (measured in the picture); how long each
    conclusion stays; the map in the corner after every push-in (a frame of it); frame 0 and out/thumbnail.png."""
    import numpy as np
    post = json.loads((WORK / "post.json").read_text())
    tl = json.loads((WORK / "timeline.json").read_text())
    video = OUT / f"{cfg.NAME}-draft-{cfg.version()}-picture.mp4"
    d = WORK / "check/report"
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("*.png"):
        old.unlink()
    out = []
    # 1. camera moves and line starts
    lines = tl["lines"]
    out += ["1. Every camera move and the start of the line it is on (vorge: within 0.3 s)", ""]
    F = Film()
    for m in [x for x in post["camera"] if x["dur"]]:
        near = min(lines, key=lambda l: abs(l["film"] - m["t"]))
        off = m["t"] - near["film"]
        to = "the whole screen" if m["to"] == "full" else ", ".join(m["to"])
        # since draft v6 a move may follow a key that changes the screen beyond the view (vorge 2026-12-10: the new thing
        # lands on its word, and the camera goes with it; at most two moves a line, the same 1.2 s ease-out)
        key = next((k for k in F.keys if 0 <= m["t"] - k["film"] <= 0.3), None)
        mark = f"  follows the key {key['k'] or key['type']!r} of {key['cue']}" if key and abs(off) > 0.3 else \
            ("  OVER 0.3" if abs(off) > 0.3 else "")
        out.append(f"  {m['cue']:5} {m['t']:7.2f}  line {near['id']:5} starts {near['film']:7.2f}  {off:+.2f} s"
                   f"{mark}   x{m['s']:.2f} → {to}")
    # 2. narration gaps
    cards = [s for s in tl["segments"] if s["kind"] == "card"]
    out += ["", "2. Every gap of more than 1 s between two lines of narration", ""]
    for a, b in zip(lines, lines[1:]):
        gap = b["film"] - (a["film"] + a["dur"])
        if gap <= 1.0:
            continue
        card = next((c for c in cards if a["film"] + a["dur"] <= c["film"] + 0.01 and c["film"] < b["film"]), None)
        why = f"a {card['card']} card" if card else "no card"
        out.append(f"  {a['id']:5} → {b['id']:5} {a['film'] + a['dur']:7.2f}–{b['film']:7.2f}  {gap:4.2f} s  ({why})")
    # 3. nothing changing on the screen for more than 5 s (the picture, 480 wide, grey; a pixel moved by more than 24
    # levels, at least 4 of them). Each frame is held against the last frame that counted as a change, not the frame
    # before it: a fade or a slow push moves little from one frame to the next, and would otherwise never count.
    W, H = 480, 270
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    prev, i, ch = None, 0, []
    while True:
        buf = p.stdout.read(W * H)
        if len(buf) < W * H:
            break
        f = np.frombuffer(buf, np.uint8).astype(np.int16)
        if prev is None or int((np.abs(f - prev) > 24).sum()) >= 4:
            if prev is not None:
                ch.append(i / 30)
            prev = f
        i += 1
    p.wait()
    ch = [0.0] + ch + [i / 30]
    out += ["", "3. Every stretch of more than 5 s with nothing changing on the screen (measured in the picture)", ""]
    still = [(a, b) for a, b in zip(ch, ch[1:]) if b - a > 5]
    out += [f"  {a:7.2f}–{b:7.2f}  {b - a:4.1f} s" for a, b in still] or ["  none"]
    longest = max(b - a for a, b in zip(ch, ch[1:]))
    out.append(f"  (the longest stretch without a change: {longest:.1f} s)")
    # 4. conclusions
    out += ["", "4. The conclusion of each chapter: its line ends (its label is not shown; the step flies after it)", ""]
    for l in post["conclusions"]:
        out.append(f"  {l['cue']:5} {l['end']:7.2f}  “{l['text']}”")
    st = post["steps"]
    out.append(f"  steps, the preview page: from {st['pre']['from']:.2f}; capsules at " + ", ".join(
        f"{x:.2f} {n}" for x, n in zip(st["pre"]["at"], st["items"])) + f"; to the bar {st['pre']['collapse']:.2f}"
        f"–{st['pre']['collapse'] + st['pre']['fly']:.2f}")
    for n, c in enumerate(st["chapters"]):
        out.append(f"  steps, chapter {n + 1}: drops out {c['go']:.2f}, to the middle {c['fly']:.2f}, ticked {c['done']:.2f}, "
                   f"lands in its circle {c['back']:.2f}")
    out.append(f"  steps, the recap page: from {st['recap']['from']:.2f}; ticked at " +
               ", ".join(f"{x:.2f}" for x in st["recap"]["at"]) + f"; until {st['recap']['to']:.2f}")
    # 5. the map after every push-in
    out += ["", "5. The map in the corner after every push-in (frames in work/check/report/map-*.png)", ""]
    for n, m in enumerate(post["minis"]):
        mv = next(x for x in post["camera"] if x["t"] == m["from"] and x["cue"] == m["cue"])
        t = mv["t"] + mv["dur"] + 0.4
        x0, y0 = m["xy"]
        f = d / f"map-{n:02d}-{m['cue']}.png"
        crop = f"crop={MINI_W + 40}:{MINI_H + 40}:{x0 - 20}:{y0 - 20},scale={2 * (MINI_W + 40)}:-1"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", crop, str(f)], check=True)
        lit = ", ".join(([("panels " + " ".join(f"[{m['names'][k]}]" for k in m["lit"]))] if m["lit"] else [])
                        + ([f"{len(m['pops'])} popup or toast"] if m["pops"] else [])) or "nothing"
        out.append(f"  {m['cue']:5} {t:7.2f}  x{mv['s']:.2f}  corner {m['corner']}, {m['covered']} letters of the screen under it"
                   f"{', ON THE TARGET' if m['on_target'] else ''}; lit: {lit}")
    subprocess.run(["magick", "montage", *sorted(str(x) for x in d.glob("map-*.png")), "-tile", "4x", "-geometry", "+6+6",
                    "-background", "#222", str(d / "maps.png")], check=True)
    # 5b. the step's capsule under the bar, the only thing of the steps on the take: the letters of the take under it in
    # every view the camera holds while it is out, and the marks under it
    G = F.grid
    out += ["", "5b. The step's capsule under the bar: letters of the take under it in every view held while it is out", ""]
    for k, c in enumerate(st["chapters"]):
        t_on, t_off = c["go"] + STEPS["move"], c["fly"]
        holds = [t_on + 0.05] + [m["t"] + m["dur"] + 0.3 for m in post["camera"] if t_on < m["t"] + m["dur"] + 0.3 < t_off]
        rx0, ry0, rx1, ry1 = capsule(post, k)
        for t in holds:
            v = camera_at(post["camera"], t)
            sc, under = F.screen(t), 0
            for row in range(layout.ROWS):
                for col in range(layout.COLS):
                    ch = sc["grid"][row][col]
                    if not ch or ch == " " or ch in "─━│┃┌┐└┘┏┓┗┛╭╮╰╯":
                        continue
                    px = (G["x0"] + (col + 0.5) * G["cw"] - v["x"]) * v["s"]
                    py = TOP + (G["y0"] + (row + 0.5) * G["ch"] - v["y"]) * v["s"]
                    under += rx0 <= px <= rx1 and ry0 <= py <= ry1
            hit = [b["spec"] for b in post["spots"] if b["from"] <= t <= b["to"] and overlaps(on_frame(b, v), (rx0, ry0, rx1, ry1))]
            out.append(f"  ch{k + 1}  {t:7.2f}  x{v['s']:.2f}  {under:3} letters under it"
                       + (f"; MARKS UNDER IT: {', '.join(hit)}" if hit else ""))
    # 6. frame 0
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0", "-i", str(video), "-frames:v", "1", str(d / "frame0.png")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0", "-i", str(video), "-frames:v", "1", "-vf", "scale=400:-1",
                    str(d / "frame0-400.png")], check=True)
    out += ["", "6. Frame 0: work/check/report/frame0.png (and -400); the thumbnail: out/thumbnail.png"]
    # 7. the grid (draft v5's take had 137 columns and the replay 131: every box was off; post.py grid now stops on it)
    g = json.loads((WORK / "layout/grid.json").read_text())
    out += ["", f"7. The take's grid: {layout.COLS} x {layout.ROWS}; the letters are {g.get('pitch', 0):.3f} px apart, "
            f"the borders give {g['cw']:.3f} px; row 0 starts at {g['y0']:.1f}"]
    # 8. keys pressed while the camera is pushed in that change the screen beyond the view, with the camera not moving
    # within 0.6 s (draft v5: Enter opened the comparison and the camera stayed on [5]). Most are meant (the graph
    # follows the cursor, a popup the camera went to first): look at the ones that change much of the view and wait.
    out += ["", "8. Keys pushed in that change the screen beyond the view, the camera not following within 0.6 s", ""]
    cam = post["camera"]
    for k in F.keys:
        t = k["film"]
        v = next((m for m in reversed(cam) if m["t"] <= t), FULL)
        if v["s"] <= 1.0 or any(m["dur"] and t <= m["t"] <= t + 0.6 for m in cam):
            continue
        a, b = F.screen(t - 0.05), F.screen(t + 0.8)
        vx1, vy1 = v["x"] + FW / v["s"], v["y"] + VH / v["s"]
        inside = lambda c, r: v["x"] <= g["x0"] + (c + 0.5) * g["cw"] <= vx1 and v["y"] <= g["y0"] + (r + 0.5) * g["ch"] <= vy1
        cells = [(c, r) for r in range(layout.ROWS - 1) for c in range(layout.COLS)]
        changed = [x for x in cells if a["grid"][x[1]][x[0]] != b["grid"][x[1]][x[0]]]
        beyond = [x for x in changed if not inside(*x)]
        if len(beyond) <= 40:
            continue
        share = (len(changed) - len(beyond)) / max(sum(inside(*x) for x in cells), 1)
        nxt = next((m["t"] for m in cam if m["dur"] and m["t"] > t), None)
        out.append(f"  {k['cue']:5} {k['k'] or k['type']!r:8} {t:7.2f}  x{v['s']:.2f}  {len(beyond):4} cells change beyond the "
                   f"view, {share:4.0%} of the view; next move {('+%.2f s' % (nxt - t)) if nxt else 'none'}"
                   f"{'  LOOK' if share > 0.25 and (not nxt or nxt - t > 1.5) else ''}")
    # 9. every mark on the take and on the cards, each at the moment the camera is closest on it: one frame of the film
    # each, cropped round it (a box drawn askew and a lit row on the wrong item once went out unseen; vorge: every one
    # before each draft, not a sample). Look at every crop: is it on the thing the line names, all of it, and in the view.
    out += ["", "9. Every mark at its closest: one frame each, cropped (work/check/report/mark-*.png, sheets marks-*.png);", ""]
    for old in d.glob("mark*.png"):
        old.unlink()
    marks, inst = [], next(c for c in post["cards"] if c["card"] == "install")
    for b in post["spots"]:
        ts = [b["from"] + FADE + 0.1 * k for k in range(int(max(0.0, b["to"] - b["from"] - FADE) / 0.1) + 1)]
        # the closest view the camera holds (not one passing by in a move); a mark that is only on during a move: any
        # and no card over the take (a chapter card still fading out hides what is lit)
        held = [x for x in ts if not any(m["dur"] and m["t"] <= x < m["t"] + m["dur"] for m in post["camera"])
                and not any(cd["film"] <= x < cd["film"] + cd["dur"] for cd in post["cards"])] or ts
        t = max(held, key=lambda x: (round(camera_at(post["camera"], x)["s"], 3), -x))
        v = camera_at(post["camera"], t)
        x0, y0, x1, y1 = on_frame(b, v)
        what = " ".join(k for k in ("box", "ring") if b[k]) or "lit"
        # the step's capsule over it?
        under = any(c["go"] <= t <= c["back"] and overlaps((x0, y0, x1, y1), capsule(post, k))
                    for k, c in enumerate(post["steps"]["chapters"]))
        marks.append((b, t, v["s"], (x0, y0, x1 - x0, y1 - y0), layout.count(F.screen(t), b["spec"]), what + (
            " UNDER THE STEP" if under else ""), (TOP, TOP + VH)))
    for b in post["cardboxes"]:
        t = (b["from"] + FADE + b["to"]) / 2
        k = 1 + PUSH * (t - inst["film"]) / post["installDur"]
        rect = (960 + (b["x"] - 960) * k, 540 + (b["y"] - 540) * k, b["w"] * k, b["h"] * k)
        marks.append((b, t, 1.0, rect, 0, "card box", (0, FH)))
    files, beyond = [], 0
    # a mark on the take is in the frame only between the bar and the keycap strip
    for n, (b, t, s, (x, y, w, h), many, what, (top, bottom)) in enumerate(marks, 1):
        inside = max(0, min(x + w, FW) - max(x, 0)) * max(0, min(y + h, bottom) - max(y, top)) / (w * h)
        beyond += inside < 0.98
        pad = 70
        cx0, cy0 = max(0, int(x - pad)), max(0, int(y - pad))
        cx1, cy1 = min(FW, int(x + w + pad)), min(FH, int(y + h + pad))
        f = d / f"mark-{n:02d}.png"
        if cx1 - cx0 > 8 and cy1 - cy0 > 8:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", "-vf",
                            f"crop={cx1 - cx0}:{cy1 - cy0}:{cx0}:{cy0}", str(f)], check=True)
            files.append((f, f"{n:02d} {b['cue']} {b['spec'].split(':', 1)[1][:28]}"))
        out.append(f"  {n:02d} {b['cue']:5} {t:7.2f}  x{s:.2f}  {inside:4.0%} in the frame"
                   f"{'  BEYOND' if inside < 0.98 else ''}  {what:9}{f'  matches {many} places' if many > 1 else ''}  {b['spec']}")
    for i in range(0, len(files), 12):
        args = []
        for f, label in files[i:i + 12]:
            args += ["-label", label, str(f)]
        subprocess.run(["magick", "montage", *args, "-tile", "3x", "-geometry", "620x300>+8+8", "-background", "#222",
                        "-fill", "#ddd", "-font", MONO_FILE, "-pointsize", "18", str(d / f"marks-{i // 12 + 1}.png")], check=True)
    out.insert(len(out) - len(marks), f"  {len(marks)} marks ({len(post['spots'])} on the take, {len(post['cardboxes'])} on the "
               f"install card); {beyond} not wholly in the frame")
    (WORK / "check/report.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


def cap_label(k):
    """A key as its keycap says it: Esc, Shift G for a capital."""
    label = {"Enter": "Enter", "Escape": "Esc", "Tab": "Tab", "Space": "Space"}.get(k, k)
    return "Shift " + label if len(label) == 1 and label.isupper() else label


def page_html(post, clips, cardimgs, D):
    html = DRAFT_HTML.replace("__SH__", str(SH)).replace("__TOP__", str(TOP)).replace("__VH__", str(VH)).replace(
        "__OFF__", str(OFF)).replace("__D__", str(D)).replace("__CLIPS__", "\n".join(clips)).replace(
        "__CARDS__", "\n".join(cardimgs)).replace("__DATA__", json.dumps(post, ensure_ascii=False))
    look = {"__TERM_BG__": TERM["bg"], "__MONO__": json.dumps(f'"{PAGE["font"]}", monospace'),
            "__COLORS__": json.dumps(PAGE["colors"]), "__STEP_COLORS__": json.dumps(PAGE["step_colors"])}
    for k, v in {**look, "__MOVE__": MOVE, "__FADE__": FADE, "__MINI_W__": MINI_W, "__MINI_H__": MINI_H, "__MINI_M__": MINI_M,
                 "__PUSH__": PUSH}.items():
        html = html.replace(k, str(v))
    return html


DRAFT_HTML = """<!doctype html>
<html><head><meta charset="utf-8">
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { background: #000; }
  #root { position: relative; width: 1920px; height: 1080px; background: __TERM_BG__; overflow: hidden; }
  #stage { position: absolute; left: 0; top: __TOP__px; width: 1920px; height: __VH__px; overflow: hidden; background: __TERM_BG__; }
  #cam { position: absolute; left: 0; top: 0; width: 1920px; height: __SH__px; transform-origin: 0 0; }
  .take { position: absolute; left: 0; top: 0; width: 1920px; height: __SH__px; }
  #c { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }
  .card { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; transform-origin: 960px 540px; }
  #fx { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }
</style></head>
<body>
<div id="root" data-composition-id="root" data-width="1920" data-height="1080" data-start="0" data-duration="__D__" data-fps="30">
  <div id="stage"><div id="cam">
__CLIPS__
  </div></div>
  <canvas id="c" width="1920" height="1080"></canvas>
__CARDS__
  <canvas id="fx" width="1920" height="1080"></canvas>
  <script src="gsap.min.js"></script>
  <script>
    const P = __DATA__;
    const D = __D__;
    // the bar across the top (TOP high), the take's part of the frame under it (VH high, the take's y OFF at its top),
    // and the keycap strip under that: its height, middle, keycap height and font
    const TOP = __TOP__, VH = __VH__, OFF = __OFF__;
    const SH = __SH__, STRIP = 1080 - SH, MID = SH + STRIP / 2, CAPH = Math.min(48, STRIP - 32), CAPMID = MID - 6,
          FS = Math.min(24, Math.round(STRIP * 0.3));
    const MOVE = __MOVE__, FADE = __FADE__, MW = __MINI_W__, MH = __MINI_H__, MM = __MINI_M__;
    const camEl = document.getElementById("cam");
    const g = document.getElementById("c").getContext("2d"), fx = document.getElementById("fx").getContext("2d");
    const MONO = __MONO__;
    // one colour, one meaning (vorge 2026-12-10): gold for what matters and the conclusions; blue for everything else;
    // no red of ours (red is only for warnings and limits)
    const { bg: BG, gold: GOLD, accent: ACCENT, fg: FG, muted: MUTED } = __COLORS__;
    const easeOut = u => 1 - Math.pow(1 - u, 3);  // fast, then slow
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    const fade = (t, from, to) => clamp(Math.min((t - from) / FADE, (to + FADE - t) / FADE), 0, 1);
    function camera(t) {
      let cur = { s: 1, x: 0, y: OFF };
      for (const m of P.camera) {
        if (m.t > t) break;
        if (m.dur && t < m.t + m.dur) {
          const u = easeOut((t - m.t) / m.dur);
          return { s: cur.s + (m.s - cur.s) * u, x: cur.x + (m.x - cur.x) * u, y: cur.y + (m.y - cur.y) * u };
        }
        cur = m;
      }
      return cur;
    }
    function rr(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); }
    function view(b, c) { return { x: (b.x - c.x) * c.s, y: TOP + (b.y - c.y) * c.s, w: b.w * c.s, h: b.h * c.s }; }
    // the take dimmed to half around the parts the narration is on; each part lights in place as it is named
    // the dim, made apart: a hole cut for each part as far as the part is in, so that parts that meet are lit as one
    // (2026-12-11: an even-odd fill dimmed again where two parts overlapped, one line's fading as the next line's came)
    const DIMC = document.createElement("canvas"); DIMC.width = 1920; DIMC.height = 1080;
    const dg = DIMC.getContext("2d");
    function spots(t, c) {
      const act = P.spots.filter(b => t >= b.from && t <= b.to + FADE);
      if (!act.length) return;
      let dim = 0;
      for (const b of act) dim = Math.max(dim, fade(t, b.from, b.to));
      const vs = act.map(b => view(b, c));
      dg.clearRect(0, 0, 1920, 1080); dg.globalCompositeOperation = "source-over"; dg.globalAlpha = 1;
      dg.fillStyle = "rgba(0,0,0," + (0.5 * dim) + ")"; dg.fillRect(0, TOP, 1920, VH);
      dg.globalCompositeOperation = "destination-out";
      act.forEach((b, i) => { dg.globalAlpha = fade(t, b.from, b.to); dg.fillRect(vs[i].x, vs[i].y, vs[i].w, vs[i].h); });
      dg.globalCompositeOperation = "source-over"; dg.globalAlpha = 1;
      g.save(); g.beginPath(); g.rect(0, TOP, 1920, VH); g.clip();
      g.drawImage(DIMC, 0, 0);
      act.forEach((b, i) => {
        const a = fade(t, b.from, b.to), v = vs[i];
        if (b.box) {
          g.save(); g.globalAlpha = a; g.shadowColor = "rgba(242,183,83,0.6)"; g.shadowBlur = 12;
          g.strokeStyle = GOLD; g.lineWidth = 3; rr(g, v.x, v.y, v.w, v.h, 8); g.stroke(); g.restore();
        }
        if (b.ring && t - b.from < 1.2) {  // a ring that spreads once: look here
          const u = (t - b.from) / 1.2, r0 = Math.max(v.w, v.h) / 2 + 8;
          g.save(); g.globalAlpha = 0.9 * (1 - u); g.strokeStyle = GOLD; g.lineWidth = 3;
          g.beginPath(); g.arc(v.x + v.w / 2, v.y + v.h / 2, r0 + 90 * easeOut(u), 0, 2 * Math.PI); g.stroke(); g.restore();
        }
      });
      g.restore();
    }
    // the steps (vorge 2026-12-10, from the frames of a film the user pointed to): the preview is a page of its own, its capsules coming in as they are named and then
    // going one after another to the bar's right as small circled numbers; at each chapter its capsule drops out of its
    // circle to just under the bar (its place in the row left empty); at the chapter's end it flies to the middle, is
    // ticked, turns green and flies home into its circle (2026-12-11). The recap is the same page with its own label and
    // title, its capsules all
    // done (green) and dim, the one being named grown and lit (vorge, after draft v8).
    // an ending segment drawn by this page has no steps: its bar stays, empty
    const ST = P.steps, SG = ST ? ST.geom : null, SM = SG ? SG.move : 0, NST = ST ? ST.items.length : 0, ROWY = TOP / 2;
    // the page's capsules are darker than the card they are on, their line a step brighter (vorge, after draft v8)
    const C = __STEP_COLORS__;
    const mix = (p, q, u) => p.map((v, k) => v + (q[k] - v) * u);
    const rgba = (c, a) => `rgba(${Math.round(c[0])},${Math.round(c[1])},${Math.round(c[2])},${a})`;
    // where a step is drawn: its pill (x, y, w, h), its circled number (middle cx, cy; d wide; the number nf px), its
    // item from tx in font px. On the page; as a circle in the bar; as the capsule under the bar
    // the capsule 6.7% of the frame high, its letters about half its height, its circle about 60%
    const PG = { x: 640, w: 640, h: 72, y0: 360, pitch: 101, d: 44, font: 36, nf: 24 };
    const pageAt = i => {
      const y = PG.y0 + i * PG.pitch;
      return { x: PG.x, y, w: PG.w, h: PG.h, cx: PG.x + 14 + PG.d / 2, cy: y + PG.h / 2, d: PG.d, tx: PG.x + 14 + PG.d + 20,
               font: PG.font, nf: PG.nf, bold: false };
    };
    const slotX = i => SG.right - SG.d / 2 - (NST - 1 - i) * SG.pitch;
    const barAt = i => ({ x: slotX(i) - SG.d / 2, y: ROWY - SG.d / 2, w: SG.d, h: SG.d, cx: slotX(i), cy: ROWY, d: SG.d,
                          tx: slotX(i) + SG.d / 2 + 4, font: 14, nf: 14, bold: true });
    const capAt = i => {
      g.save(); g.font = "bold " + SG.font + "px " + MONO; const tw = g.measureText(ST.items[i]).width; g.restore();
      const w = SG.pad + SG.cd + 10 + tw + 16, x = SG.right - w;
      return { x, y: SG.cap_top, w, h: SG.cap_h, cx: x + SG.pad + SG.cd / 2, cy: SG.cap_top + SG.cap_h / 2, d: SG.cd,
               tx: x + SG.pad + SG.cd + 10, font: SG.font, nf: 15, bold: true };
    };
    function between(a, b, u) {
      const r = { bold: u < 0.5 ? a.bold : b.bold };
      for (const k of ["x", "y", "w", "h", "cx", "cy", "d", "tx", "font", "nf"]) r[k] = a[k] + (b[k] - a[k]) * u;
      return r;
    }
    function grown(a, k) {  // a step grown by k from its middle
      const mx = a.x + a.w / 2, my = a.y + a.h / 2, r = { ...a };
      for (const n of ["x", "cx", "tx"]) r[n] = mx + (a[n] - mx) * k;
      for (const n of ["y", "cy"]) r[n] = my + (a[n] - my) * k;
      for (const n of ["w", "h", "d", "font", "nf"]) r[n] = a[n] * k;
      return r;
    }
    function tick(cx, cy, s, a, p = 1) {  // a white tick s wide, its middle at cx, cy; p of its stroke drawn
      if (a <= 0 || p <= 0) return;
      const p0 = [cx - s * 0.5, cy + s * 0.02], p1 = [cx - s * 0.14, cy + s * 0.36], p2 = [cx + s * 0.5, cy - s * 0.4];
      const l1 = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]), l2 = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]), L = (l1 + l2) * p;
      g.save(); g.globalAlpha *= a; g.strokeStyle = "#ffffff"; g.lineWidth = Math.max(2, s * 0.17); g.lineCap = "round"; g.lineJoin = "round";
      g.beginPath(); g.moveTo(p0[0], p0[1]);
      if (L <= l1) g.lineTo(p0[0] + (p1[0] - p0[0]) * L / l1, p0[1] + (p1[1] - p0[1]) * L / l1);
      else { const r = Math.min(1, (L - l1) / l2); g.lineTo(p1[0], p1[1]); g.lineTo(p1[0] + (p2[0] - p1[0]) * r, p1[1] + (p2[1] - p1[1]) * r); }
      g.stroke(); g.restore();
    }
    // one step: pa the pill's alpha, ta its item's; look 0 the page's (dark, a thin light line, the number in a thin
    // ring) and 1 the chapter on (deep blue, a bright blue line, the number on solid blue); green 1 done (green, a tick
    // for the number); A all of it. tk, at a chapter's end: how much of the tick is drawn (the number goes as it
    // starts; green comes after it), and the step is drawn at its exact size (it grows and shrinks smoothly)
    function drawStep(i, s) {
      const solid = Math.max(s.look, s.green), A = s.A, ex = s.tk !== undefined;
      const px = v => (ex ? v.toFixed(2) : Math.round(v)) + "px ";
      if (A <= 0) return;
      g.save();
      if (s.pa > 0) {
        g.globalAlpha = A * s.pa; rr(g, s.x, s.y, s.w, s.h, s.h / 2);
        if (solid < 1) { g.shadowColor = "rgba(0,0,0,0.55)"; g.shadowBlur = 14; g.shadowOffsetY = 4; }
        g.fillStyle = rgba(mix(mix(C.page, C.blueD, s.look), C.greenD, s.green), 1); g.fill();
        g.shadowColor = "transparent"; g.shadowBlur = 0; g.shadowOffsetY = 0;
        g.lineWidth = ex ? 1.5 * s.h / SG.cap_h : 1.5;
        g.strokeStyle = rgba(mix(mix(C.pageLine, C.accent, s.look), C.green, s.green), 0.8 + 0.2 * solid); g.stroke();
        if (s.ta > 0) {  // the item, kept inside the pill
          g.save(); rr(g, s.x, s.y, s.w, s.h, s.h / 2); g.clip(); g.globalAlpha = A * s.pa * s.ta;
          g.font = (s.bold ? "bold " : "") + px(s.font) + MONO; g.textBaseline = "middle"; g.textAlign = "left";
          g.fillStyle = FG; g.fillText(ST.items[i], s.tx, s.cy + 1); g.restore();
        }
      }
      const disc = mix(C.blue, C.green, s.green);
      g.globalAlpha = A; g.beginPath(); g.arc(s.cx, s.cy, s.d / 2, 0, 2 * Math.PI);
      if (solid > 0) { g.globalAlpha = A * solid; g.fillStyle = rgba(disc, 1); g.fill(); g.globalAlpha = A; }
      g.lineWidth = Math.max(1.5, s.d * 0.055); g.strokeStyle = rgba(mix(C.fg, disc, solid), 0.8 + 0.2 * solid); g.stroke();
      g.font = "bold " + px(s.nf) + MONO; g.textBaseline = "middle"; g.textAlign = "center"; g.fillStyle = FG;
      g.globalAlpha = A * (1 - (ex ? Math.min(1, s.tk * 3) : s.green)); g.fillText(String(i + 1), s.cx, s.cy + 1);
      g.globalAlpha = A; if (ex) tick(s.cx, s.cy, s.d * 0.46, 1, s.tk); else tick(s.cx, s.cy, s.d * 0.46, s.green);
      g.restore();
    }
    // a chapter's end (user 2026-12-11): the step k times bigger with its middle in the middle of the frame
    const midAt = i => {
      const a = capAt(i), mx = a.x + a.w / 2, my = a.y + a.h / 2, r = { ...a };
      for (const n of ["x", "cx", "tx"]) r[n] = 960 + (a[n] - mx) * SG.k;
      for (const n of ["y", "cy"]) r[n] = 540 + (a[n] - my) * SG.k;
      for (const n of ["w", "h", "d", "font", "nf"]) r[n] = a[n] * SG.k;
      return r;
    };
    const easeInOut = u => u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
    // home: the step as small as its circle in the bar, its circle on that circle (the whole step scaled as one, so
    // its item is never squeezed; the item and the pill are gone before it lands)
    const homeAt = i => {
      const a = capAt(i), q = SG.d / SG.cd, r = { ...a };
      for (const n of ["x", "cx", "tx"]) r[n] = slotX(i) + (a[n] - a.cx) * q;
      for (const n of ["y", "cy"]) r[n] = ROWY + (a[n] - a.cy) * q;
      for (const n of ["w", "h", "d", "font", "nf"]) r[n] = a[n] * q;
      return r;
    };
    // out from under the bar to the middle, the take dimming behind it (as the app dims what is under its own popups);
    // there the tick is drawn, then it turns green; it stays; then home, shrinking, its item fading by the time it is a
    // third of the way and its pill by two thirds, so that it lands as its circle; the take lit again. On the way home
    // it is across by under of the time and the rest is straight up, so it comes into its circle from right under it,
    // not across the circles beside it (vorge 2026-12-11)
    function flight(i, c, t) {
      const o = c.fly + SG.out, h = o + SG.tick + SG.hold;
      const tk = clamp((t - o) / (SG.tick * 0.6), 0, 1), green = clamp((t - o - SG.tick * 0.5) / (SG.tick * 0.5), 0, 1);
      let s, dim;
      if (t < h) {
        const u = t < o ? easeInOut((t - c.fly) / SG.out) : 1;
        s = { ...between(capAt(i), midAt(i), u), pa: 1, ta: 1 }; dim = u;
      } else {
        const v = easeInOut(clamp((t - h) / SG.back, 0, 1)), vx = easeInOut(clamp((t - h) / (SG.back * SG.under), 0, 1));
        const m = midAt(i), dx = m.cx + (homeAt(i).cx - m.cx) * vx;
        s = { ...between(m, homeAt(i), v), ta: 1 - clamp((v - 0.1) / 0.25, 0, 1), pa: 1 - clamp((v - 0.35) / 0.3, 0, 1) };
        const sh = dx - s.cx; s.x += sh; s.cx += sh; s.tx += sh;
        dim = 1 - v;
      }
      if (dim > 0) { g.fillStyle = "rgba(0,0,0," + (SG.dim * dim) + ")"; g.fillRect(0, TOP, 1920, VH); }
      drawStep(i, { ...s, bold: true, look: 1, green, tk, A: 1 });
    }
    // the bar across the top, like the keycap strip under the take; the steps at its right once the preview went there
    function bar(t) {
      g.fillStyle = BG; g.fillRect(0, 0, 1920, TOP);
      g.fillStyle = "rgba(122,168,255,0.28)"; g.fillRect(0, TOP - 1, 1920, 1);
      if (!ST || t < ST.pre.collapse) return;
      ST.chapters.forEach((c, i) => {  // the circles: a step's place is empty while it is out as a capsule
        if (t >= c.go && t < c.back) return;
        drawStep(i, { ...barAt(i), pa: 0, ta: 0, look: 0, green: t >= c.back ? 1 : 0, A: 1 });
      });
      ST.chapters.forEach((c, i) => {  // the chapter on now: its capsule under the bar, on the right
        if (t < c.go || t >= c.back) return;
        if (t < c.go + SM) {  // drops out of its circle
          const u = easeOut((t - c.go) / SM);
          drawStep(i, { ...between(barAt(i), capAt(i), u), pa: u, ta: clamp((u - 0.6) / 0.4, 0, 1), look: u, green: 0, A: 1 });
        } else if (t < c.fly) {  // under the bar while its chapter is on
          drawStep(i, { ...capAt(i), pa: 1, ta: 1, look: 1, green: 0, A: 1 });
        } else {  // the chapter's end: to the middle, ticked and green, and home into its circle (user 2026-12-11)
          flight(i, c, t);
        }
      });
    }
    // a capsule of the recap: done (green) and dim; hl 1 the one being named, grown by 1.3 from its middle and lit.
    // k, as the recap comes: 0 its green circle in the bar, 1 in its row; on the way it opens into its capsule, its tick
    // kept, so one thing goes from the bar to the list (user 2026-12-11). Sizes exact (not whole pixels), the item's
    // weight crossfaded, so that growing is smooth
    function recapStep(i, hl, A, k = 1) {
      // on its way it goes down first and across after, so it leaves the bar without passing the circles beside it
      const e = easeInOut(k);
      let p = grown(pageAt(i), 1 + 0.3 * hl);
      if (k < 1) {
        const a = barAt(i), b = pageAt(i);
        const ey = easeInOut(clamp(k / 0.8, 0, 1)), ex = easeInOut(clamp((k - 0.1) / 0.9, 0, 1));
        p = between(a, b, e);
        const sx = a.cx + (b.cx - a.cx) * ex - p.cx, sy = a.cy + (b.cy - a.cy) * ey - p.cy;
        p.x += sx; p.cx += sx; p.tx += sx; p.y += sy; p.cy += sy;
      }
      const pa = clamp((e - 0.25) / 0.45, 0, 1), ta = clamp((e - 0.5) / 0.4, 0, 1), AA = k < 1 ? 1 : A;
      g.save();
      if (pa > 0) {
        g.globalAlpha = AA * pa; rr(g, p.x, p.y, p.w, p.h, p.h / 2);
        if (hl > 0) { g.shadowColor = rgba(C.green, 0.4 * hl); g.shadowBlur = 18 * hl; }
        g.fillStyle = rgba(mix(C.greenDim, C.greenLit, hl), 1); g.fill(); g.shadowColor = "transparent"; g.shadowBlur = 0;
        g.lineWidth = 1.5; g.strokeStyle = rgba(mix(C.green, C.greenLine, hl), 0.4 + 0.6 * hl); g.stroke();
      }
      g.globalAlpha = AA; g.beginPath(); g.arc(p.cx, p.cy, p.d / 2, 0, 2 * Math.PI);
      g.fillStyle = rgba(C.green, 1 - 0.7 * e + 0.7 * hl); g.fill();
      tick(p.cx, p.cy, p.d * 0.46, 0.75 + 0.25 * Math.max(hl, 1 - e));
      if (ta > 0) {
        const font = p.font.toFixed(2) + "px " + MONO;
        g.textBaseline = "middle"; g.textAlign = "left"; g.fillStyle = rgba(mix(C.muted, C.fg, hl), 0.8 + 0.2 * hl);
        g.globalAlpha = AA * ta * (1 - hl); g.font = font; g.fillText(ST.items[i], p.tx, p.cy + 1);
        g.globalAlpha = AA * ta * hl; g.font = "bold " + font; g.fillText(ST.items[i], p.tx, p.cy + 1);
      }
      g.restore();
    }
    // the page of the steps (the preview, the recap): over the bar and the take, not the keycap strip. A card a step
    // lighter than the ground, a thin line round it, room all round; everything on it (vorge, after draft v8)
    function page(t) {
      if (!ST) return;
      const pre = ST.pre, rec = ST.recap;
      let A, recap = false;
      if (t >= pre.from && t < ST.chapters[0].hide) A = clamp((t - pre.from) / FADE, 0, 1);
      else if (t >= rec.from && t <= rec.to + FADE) { A = fade(t, rec.from, rec.to); recap = true; }
      else return;
      g.save(); g.globalAlpha = A;
      g.fillStyle = BG; g.fillRect(0, 0, 1920, SH);
      rr(g, 40, 28, 1840, SH - 56, 20); g.fillStyle = "#0f141f"; g.fill();
      g.lineWidth = 1.5; g.strokeStyle = "rgba(154,161,173,0.3)"; g.stroke();
      g.textBaseline = "middle"; g.textAlign = "left";
      g.font = "26px " + MONO; g.letterSpacing = "6px"; g.fillStyle = ACCENT; g.fillText(recap ? rec.head : ST.head, 106, 150);
      g.letterSpacing = "0px"; g.font = "bold 68px " + MONO; g.fillStyle = FG; g.fillText(recap ? rec.title : ST.title, 106, 236);
      g.restore();
      ST.items.forEach((_, i) => {
        if (recap) {  // from the bar into its row once the page is there, the last first (each lands below the ones
          // still to come, so none flies over one already in its row); lit as it is named, until the next is named (the
          // last until just before the page goes), eased both ways
          const k = clamp((t - rec.from - FADE - SG.wait - (NST - 1 - i) * SG.stagger) / SG.arrive, 0, 1);
          const off = i + 1 < NST ? rec.at[i + 1] : rec.to - 0.6;
          const hl = easeInOut(clamp((t - rec.at[i]) / SG.grow, 0, 1)) * (1 - easeInOut(clamp((t - off) / SG.grow, 0, 1)));
          recapStep(i, k < 1 ? 0 : hl, A, k);
          return;
        }
        const on = clamp((t - pre.at[i]) / 0.35, 0, 1), u = clamp((t - pre.collapse - i * SG.stagger) / SM, 0, 1);
        if (on <= 0) return;
        if (u <= 0) {  // comes in as it is named, growing a little from its middle
          drawStep(i, { ...grown(pageAt(i), 0.94 + 0.06 * easeOut(on)), pa: 1, ta: 1, look: 0, green: 0, A: A * on });
        } else {  // to the bar, shrinking into its circled number
          const k = easeOut(u);
          drawStep(i, { ...between(pageAt(i), barAt(i), k), pa: 1 - k, ta: 1 - clamp((k - 0.45) / 0.35, 0, 1), look: 0, green: 0, A });
        }
      });
    }
    // the whole screen in a corner while the camera is pushed in; the part it is on lit
    function minimap(t, c) {
      const m = P.minis.filter(x => t >= x.from && t < x.to).pop();
      const a = m ? clamp((c.s - 1.08) / 0.3, 0, 1) : 0;
      if (!a) return;
      const k = MW / 1920, G = P.grid, [x0, y0] = m.xy;
      const cell = (r) => [x0 + (G.x0 + r[0] * G.cw) * k, y0 + (G.y0 + r[1] * G.ch - OFF) * k,
                           (r[2] - r[0] + 1) * G.cw * k, (r[3] - r[1] + 1) * G.ch * k];
      g.save(); g.globalAlpha = a;
      rr(g, x0 - 6, y0 - 6, MW + 12, MH + 12, 8); g.fillStyle = "rgba(5,6,10,0.88)"; g.fill();
      g.lineWidth = 1.5; g.strokeStyle = "rgba(255,255,255,0.18)"; g.stroke();
      m.panels.forEach((p, i) => {
        const [x, y, w, h] = cell(p), on = m.lit.includes(i);
        g.fillStyle = on ? "rgba(122,168,255,0.42)" : "rgba(255,255,255,0.05)"; g.fillRect(x + 1, y + 1, w - 2, h - 2);
        g.lineWidth = on ? 2 : 1; g.strokeStyle = on ? ACCENT : "rgba(154,161,173,0.55)"; g.strokeRect(x + 1, y + 1, w - 2, h - 2);
      });
      for (const pp of m.pops) {
        const [x, y, w, h] = cell(pp);
        g.fillStyle = "rgba(122,168,255,0.5)"; g.fillRect(x, y, w, h); g.lineWidth = 2; g.strokeStyle = ACCENT; g.strokeRect(x, y, w, h);
      }
      // where the camera is
      g.lineWidth = 1.5; g.strokeStyle = FG;
      g.strokeRect(x0 + c.x * k, y0 + (c.y - OFF) * k, 1920 / c.s * k, VH / c.s * k);
      g.restore();
    }
    function strip(t, onTake) {
      g.fillStyle = BG; g.fillRect(0, SH, 1920, STRIP);
      g.fillStyle = "rgba(122,168,255,0.28)"; g.fillRect(0, SH, 1920, 1);
      // where the viewer is: the steps in the top right since draft v7 (vorge 2026-12-10: the bar, n/4 and the title
      // here said the same thing twice); the strip keeps the keycaps
      const lx = 44;
      g.textBaseline = "middle";
      // what this is, small, in the corner (vorge 2026-12-10)
      if (onTake && P.corner) {
        g.font = "15px " + MONO; g.textAlign = "right"; g.textBaseline = "alphabetic"; g.fillStyle = "rgba(154,161,173,0.85)";
        g.fillText(P.corner, 1896, 1074); g.textBaseline = "middle";
      }
      // keycaps: the newest on the right, lit for a moment; older ones fade after a few seconds. One that would reach
      // the left edge is left out (it is an older one).
      const shown = P.caps.filter(k => k.t <= t && t - k.t < 7).slice(-7);
      let x = 1876;
      g.font = "bold " + FS + "px " + MONO;
      for (let i = shown.length - 1; i >= 0; i--) {
        const k = shown[i], age = t - k.t;
        let text = k.text;
        if (k.typed) text = k.text.slice(0, Math.max(1, Math.min(k.text.length, Math.floor(age / P.typing) + 1)));
        const w = Math.max(54, g.measureText(text).width + 34);
        if (x - w < lx + 40) break;
        x -= w;
        const lit = age < 0.9 && i === shown.length - 1;
        g.globalAlpha = age > 6 ? Math.max(0, 7 - age) : 1;
        rr(g, x, CAPMID - CAPH / 2, w, CAPH, 10);
        g.fillStyle = lit ? "rgba(122,168,255,0.18)" : "rgba(255,255,255,0.04)"; g.fill();
        g.lineWidth = 2; g.strokeStyle = lit ? ACCENT : "rgba(255,255,255,0.22)"; g.stroke();
        g.fillStyle = lit ? "#cfe0ff" : FG; g.textAlign = "center";
        if (lit) { g.shadowColor = "rgba(122,168,255,0.7)"; g.shadowBlur = 12; }
        g.fillText(text, x + w / 2, CAPMID + 1); g.shadowBlur = 0; g.globalAlpha = 1;
        x -= 12;
      }
    }
    const PUSH = __PUSH__;  // the title and install cards grow by this much while they are on, so they are never quite still
    const cardEls = [...document.querySelectorAll(".card")];
    // a card fades in over the take (fin) and out to it (fout); a chapter card in three steps, each in place: its number,
    // then its title 0.25 s later, then its line 0.25 s after that (the explainer channel's chapter cards)
    function cards(t) {
      let on = false;
      cardEls.forEach(el => {
        const s = P.cards[+el.dataset.card], j = +el.dataset.layer;
        if (t < s.film || t >= s.film + s.dur) { el.style.opacity = 0; return; }
        const u = t - s.film, delay = s.card === "chapter" ? 0.25 * j : 0;
        let a = s.fin || delay ? clamp((u - delay) / Math.max(s.fin || FADE, 0.01), 0, 1) : 1;
        if (s.fout) a = Math.min(a, clamp((s.dur - u) / s.fout, 0, 1));
        el.style.opacity = a;
        let k = 1;
        if (s.card === "install") k = 1 + PUSH * (t - P.cards.find(x => x.card === "install").film) / P.installDur;
        else if (s.card === "title") k = 1 + PUSH * u / s.dur;
        el.style.transform = k === 1 ? "" : `scale(${k})`;
        if (t >= s.film + s.fin && t < s.film + s.dur - s.fout) on = true;
      });
      return on;
    }
    function draw(t) {
      const covered = cards(t);
      const c = camera(t);
      camEl.style.transform = `translate(${-c.x * c.s}px, ${-c.y * c.s}px) scale(${c.s})`;
      g.clearRect(0, 0, 1920, 1080);
      spots(t, c);
      minimap(t, c);
      bar(t);
      page(t);
      strip(t, !covered);
      fx.clearRect(0, 0, 1920, 1080);
      const cp = P.cards.find(s => s.card === "install" && t >= s.film && t < s.film + s.dur);
      if (cp) {
        const k = 1 + PUSH * (t - P.cards.find(x => x.card === "install").film) / P.installDur;
        for (const b of P.cardboxes) {
          if (t < b.from || t > b.to + FADE) continue;
          const a = fade(t, b.from, b.to), x = 960 + (b.x - 960) * k, y = 540 + (b.y - 540) * k;
          fx.save(); fx.globalAlpha = a; fx.shadowColor = "rgba(242,183,83,0.6)"; fx.shadowBlur = 14;
          fx.strokeStyle = GOLD; fx.lineWidth = 3.5; fx.beginPath(); fx.roundRect(x, y, b.w * k, b.h * k, 8); fx.stroke(); fx.restore();
        }
      }
      // out to black at the end (frame 0 is the thumbnail, so no fade in); not when the family's ending follows
      // (P.fade_out 0, post.py build joined)
      const FO = P.fade_out === undefined ? 0.8 : P.fade_out;
      const a = FO && t > D - FO ? (t - (D - FO)) / FO : 0;
      if (a > 0) { fx.fillStyle = "rgba(0,0,0," + Math.min(1, a) + ")"; fx.fillRect(0, 0, 1920, 1080); }
    }
    const clock = { t: 0 };
    const tl = gsap.timeline({ paused: true });
    tl.to(clock, { t: D, duration: D, ease: "none", onUpdate: () => draw(clock.t) }, 0);
    window.__timelines = window.__timelines || {};
    window.__timelines["root"] = tl;
    draw(0);
  </script>
</div>
</body></html>
"""

if __name__ == "__main__":
    {"grid": cmd_grid, "build": cmd_build, "check": cmd_check, "report": cmd_report}[sys.argv[1]]()
