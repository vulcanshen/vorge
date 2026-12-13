"""Track every on-screen element of a flat-background film through every frame.

usage: <python with numpy> -I elements.py <video.mp4> <out_dir> [scale_width=640]

Every frame is decoded (colour, scaled to scale_width). The background is the most common colour of the frame.
Pixels that differ from it are foreground; touching foreground pixels (after a small dilation, so the strokes
and the label of one icon join) are one blob. Blobs are matched frame to frame by overlap, which gives a track:
the life of one element.

Writes:
  tracks.tsv   one row a track: id, first/last frame and second, box at birth / at full size / at death,
               how it entered (kind + frames), how it left, moves (count, longest distance, frames), dim/lit changes
  tracks.json  the same plus, for every track, the per-frame series (box, area, mean brightness)
  scenes.tsv   frames where most tracks die at once (the stage is cleared)
Kinds of entrance / exit (measured from the series, not judged by eye):
  fade     box is full size from the first frame, brightness ramps
  grow     box grows about its centre (scale up) while brightness is steady
  wipe     box grows from one edge (drawn or typed in a direction); direction is given
  slide    box keeps its size and its centre travels
  pop      full size and full brightness within 2 frames
What an element IS (a box, an arrow, a label) is not measured: look at the strips made by strips.py.
Limits: works when the background is one flat colour; a photo or a gradient background gives one huge blob
(those frames are listed in scenes.tsv as `busy`). Elements that touch or overlap become one track.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

TH = 22          # a pixel is foreground when any channel differs from the background by more than this
DIL = 3          # dilation radius in pixels at the working size
MIN_AREA = 40    # blobs smaller than this many pixels are ignored
BUSY = 0.45      # foreground share above this: not a flat-background frame


def probe(v):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=r_frame_rate,width,height", "-of", "csv=p=0", v], capture_output=True, text=True).stdout.strip()
    w, h, fr = r.split(",")[:3]
    a, b = fr.split("/")
    return int(w), int(h), float(a) / float(b)


def dilate(m, r):
    out = m.copy()
    for d in range(1, r + 1):
        out[d:, :] |= m[:-d, :]
        out[:-d, :] |= m[d:, :]
        out[:, d:] |= m[:, :-d]
        out[:, :-d] |= m[:, d:]
    return out


def label(mask):
    """Connected components (4-neighbour) by row runs + union-find. Returns list of (x0, y0, x1, y1, area)."""
    h, w = mask.shape
    parent = []
    boxes = []

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    prev = []
    for y in range(h):
        row = mask[y]
        if not row.any():
            prev = []
            continue
        d = np.diff(np.concatenate(([0], row.view(np.int8), [0])))
        starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
        cur = []
        j = 0
        for s, e in zip(starts, ends):
            lab = None
            while j < len(prev) and prev[j][1] <= s:
                j += 1
            k = j
            while k < len(prev) and prev[k][0] < e:
                r = find(prev[k][2])
                if lab is None:
                    lab = r
                elif r != lab:
                    parent[r] = lab
                    b, c = boxes[lab], boxes[r]
                    boxes[lab] = [min(b[0], c[0]), min(b[1], c[1]), max(b[2], c[2]), max(b[3], c[3]), b[4] + c[4]]
                k += 1
            if lab is None:
                lab = len(parent)
                parent.append(lab)
                boxes.append([s, y, e, y + 1, 0])
            b = boxes[lab]
            b[0], b[2], b[3], b[4] = min(b[0], s), max(b[2], e), y + 1, b[4] + (e - s)
            cur.append((s, e, lab))
        prev = cur
    return [tuple(int(x) for x in boxes[i]) for i in range(len(parent)) if parent[i] == i and boxes[i][4] >= MIN_AREA]


def iou(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    if x1 <= x0 or y1 <= y0:
        return 0.0
    i = (x1 - x0) * (y1 - y0)
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


def classify(series, at_start):
    """series: list of (frame, x0, y0, x1, y1, area, lum). Look at the first (or last) frames of the life."""
    s = series if at_start else series[::-1]
    full = max(series, key=lambda r: (r[3] - r[1]) * (r[4] - r[2]))
    fw, fh = full[3] - full[1], full[4] - full[2]
    flum = np.median([r[6] for r in series])
    n = 0
    for r in s:                                  # frames until it is near full size and full brightness
        if (r[3] - r[1]) >= 0.92 * fw and (r[4] - r[2]) >= 0.92 * fh and r[6] >= 0.85 * flum:
            break
        n += 1
    if n <= 2:
        return "pop", n, ""
    first = s[0]
    w0, h0 = first[3] - first[1], first[4] - first[2]
    c0 = ((first[1] + first[3]) / 2, (first[2] + first[4]) / 2)
    ref = s[min(n, len(s) - 1)]
    c1 = ((ref[1] + ref[3]) / 2, (ref[2] + ref[4]) / 2)
    if w0 >= 0.9 * fw and h0 >= 0.9 * fh:
        if abs(c0[0] - c1[0]) + abs(c0[1] - c1[1]) > 0.25 * max(fw, fh):
            return "slide", n, ""
        return "fade", n, ""
    gx, gy = w0 < 0.9 * fw, h0 < 0.9 * fh
    if gx and gy and abs(c0[0] - c1[0]) < 0.15 * fw and abs(c0[1] - c1[1]) < 0.15 * fh:
        return "grow", n, ""
    d = ""
    if gx:
        d += "→" if abs(first[1] - ref[1]) < abs(first[3] - ref[3]) else "←"
    if gy:
        d += "↓" if abs(first[2] - ref[2]) < abs(first[4] - ref[4]) else "↑"
    return "wipe", n, d


def moves(series):
    """Runs of frames where the box keeps its size (±8%) and its centre travels more than 6 px."""
    out, run = [], None
    for a, b in zip(series, series[1:]):
        wa, ha, wb, hb = a[3] - a[1], a[4] - a[2], b[3] - b[1], b[4] - b[2]
        dx, dy = (b[1] + b[3] - a[1] - a[3]) / 2, (b[2] + b[4] - a[2] - a[4]) / 2
        same = abs(wb - wa) <= 0.08 * max(wa, 1) + 2 and abs(hb - ha) <= 0.08 * max(ha, 1) + 2
        if same and abs(dx) + abs(dy) >= 1.0:
            run = run or {"from": a[0], "dx": 0.0, "dy": 0.0, "steps": []}
            run["dx"] += dx; run["dy"] += dy; run["to"] = b[0]; run["steps"].append(round((dx * dx + dy * dy) ** 0.5, 2))
        else:
            if run and (run["dx"] ** 2 + run["dy"] ** 2) ** 0.5 >= 6:
                out.append(run)
            run = None
    if run and (run["dx"] ** 2 + run["dy"] ** 2) ** 0.5 >= 6:
        out.append(run)
    return out


def lum_steps(series):
    """Brightness changes of a full-size element: dim / lit. Returns list of (frame_from, frame_to, ratio)."""
    lum = np.array([r[6] for r in series], dtype=float)
    if len(lum) < 20:
        return []
    out, i = [], 8
    while i < len(lum) - 8:
        before, after = np.median(lum[max(0, i - 8):i]), np.median(lum[i + 4:i + 12])
        if before > 0 and (after / before < 0.7 or after / before > 1.4):
            j = i
            while j < len(lum) - 1 and abs(lum[j + 1] - lum[j]) > 0.01 * before:
                j += 1
            out.append((series[i][0], series[min(j, len(series) - 1)][0], round(float(after / before), 2)))
            i = j + 12
        else:
            i += 1
    return out


def main():
    v, out = sys.argv[1], Path(sys.argv[2])
    W = int(sys.argv[3]) if len(sys.argv) > 3 else 640
    out.mkdir(parents=True, exist_ok=True)
    sw, sh, fps = probe(v)
    H = int(round(W * sh / sw / 2)) * 2
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", v, "-vf", f"scale={W}:{H}:flags=area", "-pix_fmt", "rgb24",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    live, done, scenes = {}, [], []
    nid, f = 0, 0
    while True:
        raw = p.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            break
        img = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.int16)
        q = (img[::4, ::4] >> 3).reshape(-1, 3)
        keys = (q[:, 0].astype(np.int32) << 10) | (q[:, 1].astype(np.int32) << 5) | q[:, 2]
        vals, cnt = np.unique(keys, return_counts=True)
        k = int(vals[cnt.argmax()])
        bg = np.array([(k >> 10) << 3, ((k >> 5) & 31) << 3, (k & 31) << 3]) + 4
        diff = np.abs(img - bg).max(axis=2)
        fg = diff > TH
        share = float(fg.mean())
        if share > BUSY:
            scenes.append((f, "busy", len(live)))
            for t in live.values():
                done.append(t)
            live = {}
            f += 1
            continue
        blobs = label(dilate(fg, DIL))
        lum = diff.astype(np.float32)
        used, nxt = set(), {}
        died = 0
        for tid, t in live.items():
            last = t["s"][-1][1:5]
            best, bi = 0.0, -1
            for i, b in enumerate(blobs):
                if i in used:
                    continue
                o = iou(last, b[:4])
                if o > best:
                    best, bi = o, i
            if bi >= 0 and best >= 0.2:
                b = blobs[bi]
                used.add(bi)
                m = fg[b[1]:b[3], b[0]:b[2]]
                t["s"].append((f, b[0], b[1], b[2], b[3], int(m.sum()), float(lum[b[1]:b[3], b[0]:b[2]][m].mean()) if m.any() else 0.0))
                nxt[tid] = t
            else:
                done.append(t)
                died += 1
        if len(live) >= 3 and died >= 0.7 * len(live):
            scenes.append((f, "clear", died))
        for i, b in enumerate(blobs):
            if i in used:
                continue
            m = fg[b[1]:b[3], b[0]:b[2]]
            nxt[nid] = {"id": nid, "s": [(f, b[0], b[1], b[2], b[3], int(m.sum()), float(lum[b[1]:b[3], b[0]:b[2]][m].mean()) if m.any() else 0.0)]}
            nid += 1
        live = nxt
        f += 1
    done += list(live.values())
    done = [t for t in done if len(t["s"]) >= 4]          # shorter than 4 frames: noise or a flash
    done.sort(key=lambda t: t["s"][0][0])
    k = sw / W                                            # back to source pixels
    rows, js = [], []
    for t in done:
        s = t["s"]
        full = max(s, key=lambda r: (r[3] - r[1]) * (r[4] - r[2]))
        ein, nin, din = classify(s, True)
        eout, nout, dout = classify(s, False)
        mv = moves(s)
        ls = lum_steps(s)
        far = max(mv, key=lambda m: m["dx"] ** 2 + m["dy"] ** 2) if mv else None
        box = lambda r: f"{int(r[1] * k)},{int(r[2] * k)},{int(r[3] * k)},{int(r[4] * k)}"
        rows.append([t["id"], s[0][0], s[-1][0], f"{s[0][0] / fps:.2f}", f"{s[-1][0] / fps:.2f}", box(s[0]), box(full), box(s[-1]),
                     ein, nin, din, eout, nout, dout, len(mv),
                     f"{(far['dx'] ** 2 + far['dy'] ** 2) ** 0.5 * k:.0f}" if far else "", (far["to"] - far["from"] + 1) if far else "",
                     len(ls)])
        js.append({"id": t["id"], "fps": fps, "scale": k, "enter": [ein, nin, din], "exit": [eout, nout, dout], "moves": mv, "lum": ls,
                   "series": [[r[0], r[1], r[2], r[3], r[4], r[5], round(r[6], 1)] for r in s]})
    head = "id\tf0\tf1\tt0\tt1\tbox_birth\tbox_full\tbox_death\tenter\tenter_frames\tenter_dir\texit\texit_frames\texit_dir\tmoves\tfar_px\tfar_frames\tlum_changes"
    (out / "tracks.tsv").write_text(head + "\n" + "\n".join("\t".join(map(str, r)) for r in rows) + "\n")
    (out / "tracks.json").write_text(json.dumps({"video": str(v), "fps": fps, "frames": f, "work": [W, H], "tracks": js}, default=float))
    (out / "scenes.tsv").write_text("frame\tt\tkind\tn\n" + "\n".join(f"{a}\t{a / fps:.2f}\t{b}\t{c}" for a, b, c in scenes) + "\n")
    print(f"{f} frames, {len(rows)} tracks, {sum(1 for s in scenes if s[1] == 'clear')} clears, {sum(1 for s in scenes if s[1] == 'busy')} busy frames -> {out}")


if __name__ == "__main__":
    main()
