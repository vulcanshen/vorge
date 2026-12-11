"""Where everything is on the screen, read from the app itself (nothing measured by hand).

  replay   play work/plan.json's keys into the app in a private tmux (its own socket, closed at the end), at the take's
           times, and keep the screen's text every 0.1 s → work/layout/screens.json
  dump     print the panels and popups at the middle of every line (to write the camera in the cues)

Run from the film's folder with $VORGE_PY -I layout.py <step>.
The text grid is COLS x ROWS cells (this machine's grid, cfg.grid()), the same as the take; every character is one
cell (tmux's view, which matches it). Which boxes are panels, popups or toasts is the series' reader's to say
(handoff.json spec.reader); without one, reader_default.py only finds the boxes.
"""
import json
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402

B = cfg.FILM
WORK = cfg.WORK
LAY = WORK / "layout"
SOCK = f"vorge-{cfg.NAME}-layout"
COLS, ROWS = cfg.grid()
TL, TR, BL, BR, VERT = "┌┏╭", "┐┓╮", "└┗╰", "┘┛╯", "│┃"
READER = cfg.reader()
DEFAULT_READER = not cfg.SPEC.get("reader")


def tmux(*a, check=True):
    return subprocess.run(["tmux", "-L", SOCK, *a], capture_output=True, text=True, check=check)


def cmd_replay():
    plan = json.loads((WORK / "plan.json").read_text())
    keys = [(item["id"], k) for item in plan["cues"] for k in item.get("keys", [])]
    LAY.mkdir(parents=True, exist_ok=True)
    tmux("kill-server", check=False)
    screens, sent = [], []
    try:
        tmux("-f", "/dev/null", "new-session", "-d", "-s", "L", "-x", str(COLS), "-y", str(ROWS), cfg.F["sandbox"]["replay_shell"])
        tmux("send-keys", "-t", "L", "-l", f"cd '{B}' && {cfg.F['sandbox']['enter']}")
        tmux("send-keys", "-t", "L", "Enter")
        time.sleep(3.0)
        t0 = time.monotonic()
        last, i = None, 0

        def grab():
            nonlocal last
            rows = tmux("capture-pane", "-p", "-t", "L").stdout.split("\n")[:ROWS]
            if rows != last:
                screens.append({"t": round(time.monotonic() - t0, 3), "rows": rows})
                last = rows

        while True:
            now = time.monotonic() - t0
            if i < len(keys) and now >= keys[i][1]["t"]:
                cid, k = keys[i]
                if "type" in k:
                    tmux("send-keys", "-t", "L", "-l", k["type"])
                elif len(k["k"]) == 1:
                    tmux("send-keys", "-t", "L", "-l", k["k"])
                else:
                    tmux("send-keys", "-t", "L", k["k"])
                sent.append({"cue": cid, "key": k.get("k") or k["type"], "plan": k["t"], "sent": round(now, 3)})
                i += 1
                continue
            if i >= len(keys) and now > plan["take_end"]:
                break
            grab()
            time.sleep(0.1)
    finally:
        tmux("kill-server", check=False)
    (LAY / "screens.json").write_text(json.dumps({"keys": sent, "screens": screens}, ensure_ascii=False))
    print(f"{len(sent)} keys, {len(screens)} screens → work/layout/screens.json; tmux server '{SOCK}' closed")


def grid(rows):
    g = []
    for r in range(ROWS):
        line = rows[r] if r < len(rows) else ""
        cells = []
        for ch in line:
            cells.append(ch)
            if unicodedata.east_asian_width(ch) in "WF":
                cells.append("")
        g.append((cells + [" "] * COLS)[:COLS])
    return g


def boxes(g):
    """Every box whose four corners are on the screen: {c0, r0, c1, r1, title}."""
    out = []
    for r in range(ROWS):
        for c in range(COLS):
            if g[r][c] not in TL:
                continue
            c1 = next((x for x in range(c + 1, COLS) if g[r][x] in TR), None)
            if c1 is None:
                continue
            r1 = None
            for y in range(r + 1, ROWS):
                if g[y][c] in BL:
                    r1 = y
                    break
                if g[y][c] not in VERT:
                    break
            if r1 is None or g[r1][c1] not in BR:
                continue
            title = "".join(ch for ch in g[r][c + 1:c1] if ch not in "─━" and not 0xE000 <= ord(ch or " ") <= 0xF8FF)
            out.append({"c0": c, "r0": r, "c1": c1, "r1": r1, "title": re.sub(r"\s+", " ", title).strip()})
    return out


class Screens:
    """The replay's screens, looked up by replay time; panels hidden under a popup keep their last known place."""

    def __init__(self):
        d = json.loads((LAY / "screens.json").read_text())
        self.keys, self.screens = d["keys"], d["screens"]
        known = {}
        for s in self.screens:
            s["grid"] = grid(s["rows"])
            panels, pops = READER.classify(boxes(s["grid"]), s["grid"])
            if READER.tiles(panels, COLS, ROWS):
                known = {p["n"]: p for p in panels}
            else:
                known = {**known, **{p["n"]: p for p in panels}}
            s["panels"], s["popups"] = dict(known), pops

    def at(self, t):
        cur = self.screens[0]
        for s in self.screens:
            if s["t"] <= t + 1e-6:
                cur = s
            else:
                break
        return cur


def needs_reader(spec, kind, inside=""):
    """Panels, popups and toasts are the series' reader's to tell apart; the default one only finds boxes."""
    if DEFAULT_READER and (kind in ("panel", "popup", "toast") or inside):
        raise SystemExit(f"spec {spec}: panel:N, popup, toast and @N need a reader that knows the app's panels and popups "
                         "(handoff.json spec.reader); the default reader only finds boxes")


def find(s, spec):
    """A spec → a cell rectangle (c0, r0, c1, r1), or None.
    panel:N | popup | toast | text:X[@N] | row:X[@N] | rows:A..B[@N] | lines:A..B[@N]   (@N: only inside panel N)
    (lines: the rows A..B, only as wide as the letters in them: a box round rows of a wide panel runs off a close view)
    | cells:c0,r0,c1,r1 (a place on the screen, for something that is not there yet: a toast still to come)"""
    kind, _, arg = spec.partition(":")
    if kind == "cells":
        return tuple(int(x) for x in arg.split(","))
    needs_reader(spec, kind)
    if kind == "panel":
        p = s["panels"].get(arg)
        return (p["c0"], p["r0"], p["c1"], p["r1"]) if p else None
    if kind in ("popup", "toast"):
        ps = [p for p in s["popups"] if p["toast"] == (kind == "toast")]
        if not ps:
            return None
        p = max(ps, key=lambda p: (p["c1"] - p["c0"]) * (p["r1"] - p["r0"]))
        return (p["c0"], p["r0"], p["c1"], p["r1"])
    arg, _, inside = arg.partition("@")
    needs_reader(spec, kind, inside)
    area = s["panels"].get(inside) if inside else None

    def where(text, after_row=-1):
        for r in range(ROWS):
            if r <= after_row:
                continue
            line = "".join(ch if ch else "\0" for ch in s["grid"][r])
            for m in re.finditer(re.escape(text), line):
                c = m.start()
                if area and not (area["c0"] < c < area["c1"] and area["r0"] < r < area["r1"]):
                    continue
                return r, c
        return None

    def box_of(r, c):
        cands = [p for p in s["popups"] if p["c0"] < c < p["c1"] and p["r0"] < r < p["r1"]]
        cands = cands or [p for p in s["panels"].values() if p["c0"] < c < p["c1"] and p["r0"] < r < p["r1"]]
        return min(cands, key=lambda p: (p["c1"] - p["c0"]) * (p["r1"] - p["r0"])) if cands else None

    if kind == "text":
        hit = where(arg)
        return (hit[1], hit[0], hit[1] + len(arg) - 1, hit[0]) if hit else None
    if kind == "row":
        hit = where(arg)
        if not hit:
            return None
        b = box_of(*hit)
        return (b["c0"] + 1, hit[0], b["c1"] - 1, hit[0]) if b else (0, hit[0], COLS - 1, hit[0])
    if kind in ("rows", "lines"):
        a, _, z = arg.partition("..")
        ha = where(a)
        hz = where(z, ha[0] - 1) if ha else None
        if not (ha and hz):
            return None
        b = box_of(*ha)
        c0, c1 = (b["c0"] + 1, b["c1"] - 1) if b else (0, COLS - 1)
        if kind == "lines":
            cols = [c for r in range(ha[0], hz[0] + 1) for c in range(c0, c1 + 1) if (s["grid"][r][c] or " ") != " "]
            c0, c1 = min(cols), max(cols)
        return (c0, ha[0], c1, hz[0])
    raise SystemExit(f"unknown spec {spec}")


def count(s, spec):
    """How many places a text: or row: spec matches (rows: its first line); 0 for the other kinds. find takes the first,
    so more than one means the spec may be on the wrong one (a version number once matched a commit message that named
    it before the tag it was meant for, and the box was drawn beyond the view)."""
    kind, _, arg = spec.partition(":")
    if kind not in ("text", "row", "rows", "lines"):
        return 0
    arg, _, inside = arg.partition("@")
    needs_reader(spec, kind, inside)
    arg = arg.split("..")[0] if kind in ("rows", "lines") else arg
    area = s["panels"].get(inside) if inside else None
    n = 0
    for r in range(ROWS):
        line = "".join(ch if ch else "\0" for ch in s["grid"][r])
        for m in re.finditer(re.escape(arg), line):
            if not (area and not (area["c0"] < m.start() < area["c1"] and area["r0"] < r < area["r1"])):
                n += 1
    return n


def cmd_dump():
    plan = json.loads((WORK / "plan.json").read_text())
    S = Screens()
    off = {k["plan"]: k["sent"] - k["plan"] for k in S.keys}
    for item in plan["cues"]:
        if item.get("card"):
            continue
        t = item["take"] + item.get("lead", 0) + item["dur"] / 2
        d = 0.0
        for p, o in sorted(off.items()):
            if p <= t:
                d = o
        s = S.at(t + d)
        pan = " ".join(f"[{n}]{p['c0']},{p['r0']}-{p['c1']},{p['r1']}" for n, p in sorted(s["panels"].items()))
        pop = " ".join(f"{'toast' if p['toast'] else 'box' if DEFAULT_READER else 'popup'} '{p['title'][:24]}' "
                       f"{p['c0']},{p['r0']}-{p['c1']},{p['r1']}" for p in s["popups"])
        print(f"{item['id']:5} t={t:6.1f}  {pan}  {pop}")


if __name__ == "__main__":
    {"replay": cmd_replay, "dump": cmd_dump}[sys.argv[1]]()
