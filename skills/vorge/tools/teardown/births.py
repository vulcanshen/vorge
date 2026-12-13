"""Every thing that appears on a flat-background film: when, where, how it comes in, how it leaves, when it dims.

usage: <python with numpy> -I births.py <video.mp4> <out_dir> [work_width=480]

elements.py follows blobs, so a diagram whose parts are joined by lines becomes one blob. This one works per pixel:
every frame is kept (difference from the background colour, one byte a pixel, in a scratch file), then
  1. a pixel is "on" when it differs from the background. Frames where many pixels turn on form a burst.
  2. inside one burst, the pixels that turned on and stay on, joined when they touch, are one appearance.
  3. for each appearance the frame each pixel turned on gives HOW it came in:
       pop     all pixels within 2 frames, already at full strength
       fade    all pixels within 2 frames, strength ramps up afterwards (ramp frames given)
       wipe    turn-on time runs along x or y (typed, drawn, grown in a direction): direction given
       grow    turn-on time runs outward from the centre (scales up)
       draw    spread over several frames with no single direction (line drawing, scattered parts, many small
               things scaling up at once). This one is a mixed bag: look at the strip.
  4. the same pixels are followed until they turn off: how long it stayed, how it left (same kinds, reversed),
     whether it left together with most of the screen (`cleared`), and its dim / lit steps while it stayed.

Writes:
  births.tsv   one row an appearance: id, t_in (first pixel), in_frames, kind, dir, fade_frames, box (source px), area,
               t_out, out_frames, out_kind, cleared, stayed_s, dims (list of t:ratio),
               moved (dx,dy in source px: a shape of the same size left from that far away in the same burst,
               so this row is probably that thing MOVING here, not a new thing; look at the strip to be sure)
  bursts.tsv   one row a burst: start, end, pixels, appearances
  (frames.u8.npy is a scratch file of about 1 GB written while it runs and removed at the end)
What an appearance IS cannot be measured: strips.py crops its life from the video for you to look at.
Limits: a moving thing is seen as pixels turning on ahead and off behind; the `moved` column catches the plain
cases (same size, one hop), not a thing that moves while it changes. The kind is right for about a third of the
rows when checked by eye on three films (typed text is often called wipe with the wrong direction, drawn icons
draw or wipe): use it to sort rows, not as the answer. Screen recordings inside the film give many meaningless rows. Photo / gradient backgrounds are skipped (`busy` in bursts.tsv).
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from elements import probe, dilate, label  # noqa: E402

TH = 24           # on: differs from background by more than this (0-255)
MIN_ON = 12       # a frame belongs to a burst when at least this many pixels turn on
GAP = 2           # bursts closer than this many frames are one
MIN_AREA = 30     # appearances smaller than this many pixels (working size) are ignored
BUSY = 0.45
SPLIT = 8         # inside one joined shape, turn-on times this many frames apart are separate appearances
CLEAR = 0.5       # an exit is `cleared` when at least this share of all on-pixels turns off in the same 6 frames


def corr(a, b):
    a, b = a - a.mean(), b - b.mean()
    d = (a * a).sum() ** 0.5 * (b * b).sum() ** 0.5
    return float((a * b).sum() / d) if d > 0 else 0.0


def kind_of(T, ys, xs, span):
    """T: per-pixel time; returns (kind, dir)."""
    if span <= 2:
        return "pop", ""
    cx, cy, d = corr(T, xs), corr(T, ys), ""
    if max(abs(cx), abs(cy)) >= 0.45:
        if abs(cx) >= 0.45:
            d += "→" if cx > 0 else "←"
        if abs(cy) >= 0.45:
            d += "↓" if cy > 0 else "↑"
        return "wipe", d
    r = ((xs - xs.mean()) ** 2 + (ys - ys.mean()) ** 2) ** 0.5
    if corr(T, r) >= 0.4:
        return "grow", ""
    return "draw", ""


def main():
    v, out = sys.argv[1], Path(sys.argv[2])
    W = int(sys.argv[3]) if len(sys.argv) > 3 else 480
    out.mkdir(parents=True, exist_ok=True)
    sw, sh, fps = probe(v)
    H = int(round(W * sh / sw / 2)) * 2
    n = int(float(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                                  "stream=nb_read_packets", "-of", "csv=p=0", v], capture_output=True, text=True).stdout.strip().split(",")[0]))
    D = np.lib.format.open_memmap(out / "frames.u8.npy", mode="w+", dtype=np.uint8, shape=(n, H, W))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", v, "-vf", f"scale={W}:{H}:flags=area", "-pix_fmt", "rgb24",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    busy = np.zeros(n, bool)
    n_on, n_off, n_fg = np.zeros(n, np.int32), np.zeros(n, np.int32), np.zeros(n, np.int32)
    prev, f = None, 0
    while f < n:
        raw = p.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            break
        img = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.int16)
        q = (img[::4, ::4] >> 3).reshape(-1, 3).astype(np.int32)
        vals, cnt = np.unique((q[:, 0] << 10) | (q[:, 1] << 5) | q[:, 2], return_counts=True)
        k = int(vals[cnt.argmax()])
        bg = np.array([(k >> 10) << 3, ((k >> 5) & 31) << 3, (k & 31) << 3]) + 4
        d = np.abs(img - bg).max(axis=2).astype(np.uint8)
        fg = d > TH
        if fg.mean() > BUSY:
            busy[f] = True
            d[:] = 0
            fg = d > TH
        D[f] = d
        if prev is not None:
            n_on[f], n_off[f] = int((fg & ~prev).sum()), int((prev & ~fg).sum())
        n_fg[f] = int(fg.sum())
        prev, f = fg, f + 1
    n = f
    # bursts of turning on
    bursts, a = [], None
    for i in range(n):
        if n_on[i] >= MIN_ON and not busy[i]:
            if a is None:
                a = i
            b = i
        elif a is not None and i - b > GAP:
            bursts.append((a, b))
            a = None
    if a is not None:
        bursts.append((a, b))
    yy, xx = np.mgrid[0:H, 0:W]
    k = sw / W
    rows, brow, eid = [], [], 0
    for a, b in bursts:
        if b + 4 >= n:
            continue
        seg = D[max(a - 1, 0):b + 1] > TH                      # frames a-1 .. b
        turned = seg[1:] & ~seg[:-1] if a > 0 else seg[1:]
        if turned.shape[0] == 0:
            continue
        T = np.where(turned.any(axis=0), turned.argmax(axis=0), -1)   # first turn-on frame offset
        stay = (D[b + 1] > TH) & (D[min(b + 3, n - 1)] > TH)
        M = (T >= 0) & stay
        cnt_here = 0
        offs = label(dilate((D[a - 1] > TH) & ~(D[b + 1] > TH), 2)) if a > 0 else []     # what left during this burst
        parts = []
        for X0, Y0, X1, Y1, _ in label(dilate(M, 2)):
            mm, tt = M[Y0:Y1, X0:X1], T[Y0:Y1, X0:X1]
            when = np.flatnonzero(np.bincount(tt[mm], minlength=b - a + 2) >= 3)
            cuts = [int(when[i + 1]) for i in range(len(when) - 1) if when[i + 1] - when[i] >= SPLIT]
            if not cuts:
                parts.append((X0, Y0, X1, Y1, mm))
                continue
            edges = [0] + cuts + [b - a + 2]              # one joined shape, drawn in separate goes: one appearance a go
            for lo, hi in zip(edges, edges[1:]):
                g = mm & (tt >= lo) & (tt < hi)
                for u0, v0, u1, v1, _ in label(dilate(g, 2)):
                    parts.append((X0 + u0, Y0 + v0, X0 + u1, Y0 + v1, g[v0:v1, u0:u1]))
        for x0, y0, x1, y1, m in parts:
            area = int(m.sum())
            if area < MIN_AREA:
                continue
            t = T[y0:y1, x0:x1][m].astype(float)
            ys, xs = yy[y0:y1, x0:x1][m].astype(float), xx[y0:y1, x0:x1][m].astype(float)
            t_lo, t_hi = np.percentile(t, 5), np.percentile(t, 95)
            span = int(round(t_hi - t_lo)) + 1
            kind, dr = kind_of(t, ys, xs, span)
            final = D[min(b + 3, n - 1), y0:y1, x0:x1][m].astype(float)
            if kind == "draw" and corr(t, final) <= -0.35:
                kind = "fade"                 # the brightest pixels pass the threshold first: the whole thing is fading in
            # strength after it is all there: frames until 90% of the plateau
            e = min(b + 40, n - 1)
            lum = np.array([float(D[i, y0:y1, x0:x1][m].mean()) for i in range(a + int(t_hi), e + 1)])
            plateau = np.median(lum[len(lum) // 2:]) if len(lum) > 4 else (lum.max() if len(lum) else 0)
            ramp = int(np.argmax(lum >= 0.9 * plateau)) if len(lum) and plateau > 0 else 0
            if kind == "pop" and ramp >= 3:
                kind = "fade"
            # follow until it is gone: share of its pixels still on
            t_out, out_frames, out_kind, cleared, dims = "", "", "", "", []
            i, step, last_on, base = b + 1, 5, None, None
            series = []
            while i < n:
                on = (D[i, y0:y1, x0:x1][m] > TH).mean()
                series.append((i, float(D[i, y0:y1, x0:x1][m].mean())))
                if on < 0.15:
                    break
                last_on = i
                i += step
            if i < n and last_on is not None:
                lo = last_on
                segd = D[lo:min(i + 1, n), y0:y1, x0:x1][:, m] > TH       # fine scan of the last step
                off_t = np.where(segd.all(axis=0), segd.shape[0], (~segd).argmax(axis=0)).astype(float)
                o_lo, o_hi = np.percentile(off_t, 5), np.percentile(off_t, 95)
                ospan = int(round(o_hi - o_lo)) + 1
                out_kind, _ = kind_of(-off_t, ys, xs, ospan)
                f_out = lo + int(o_lo)
                t_out, out_frames = f"{f_out / fps:.2f}", ospan
                tot = n_fg[max(f_out - 1, 0)]
                cleared = "cleared" if tot and n_off[f_out:f_out + 6].sum() >= CLEAR * tot else ""
            # dim / lit steps while it stayed (sampled every `step` frames)
            if len(series) > 6:
                ref = series[1][1]
                for (fa, la), (fb, lb) in zip(series[1:], series[2:-1]):
                    if ref > 0 and (lb / ref < 0.7 or lb / ref > 1.4):
                        dims.append(f"{fb / fps:.1f}:{lb / ref:.2f}")
                        ref = lb
            f_in = a + int(t_lo)
            moved, bw, bh, near = "", x1 - x0, y1 - y0, None
            for o in offs:                               # something of the same size left in the same burst: likely this one moving
                if abs(o[2] - o[0] - bw) <= 0.05 * bw + 2 and abs(o[3] - o[1] - bh) <= 0.05 * bh + 2:
                    dx, dy = (x0 + x1 - o[0] - o[2]) / 2, (y0 + y1 - o[1] - o[3]) / 2
                    if abs(dx) + abs(dy) >= 4 and (near is None or abs(dx) + abs(dy) < near[0]):
                        near = (abs(dx) + abs(dy), dx, dy)
            if near:
                moved = f"{near[1] * k:.0f},{near[2] * k:.0f}"
            stayed = (float(t_out) - f_in / fps) if t_out else (n / fps - f_in / fps)
            rows.append([eid, f"{f_in / fps:.2f}", span, kind, dr, (max(ramp, span) if kind == "fade" else ramp) if kind in ("fade", "pop") else "",
                         f"{int(x0 * k)},{int(y0 * k)},{int(x1 * k)},{int(y1 * k)}", int(area * k * k),
                         t_out, out_frames, out_kind, cleared, f"{stayed:.2f}", " ".join(dims[:6]), moved])
            eid += 1
            cnt_here += 1
        brow.append((a, b, int(n_on[a:b + 1].sum()), cnt_here))
    head = "id\tt_in\tin_frames\tkind\tdir\tfade_frames\tbox\tarea\tt_out\tout_frames\tout_kind\tcleared\tstayed_s\tdims\tmoved"
    (out / "births.tsv").write_text(head + "\n" + "\n".join("\t".join(map(str, r)) for r in rows) + "\n")
    (out / "bursts.tsv").write_text("start\tend\tt\tpixels\tappearances\n" + "\n".join(f"{a}\t{b}\t{a / fps:.2f}\t{c}\t{d}" for a, b, c, d in brow)
                                    + "\n" + "\n".join(f"{i}\t{i}\t{i / fps:.2f}\tbusy\t0" for i in np.flatnonzero(busy[:n])[:1]) + "\n")
    del D
    (out / "frames.u8.npy").unlink()          # the scratch file is about 1 GB a film; nothing else reads it
    print(f"{n} frames at {fps:g} fps, {len(bursts)} bursts, {len(rows)} appearances, {int(busy[:n].sum())} busy frames -> {out}")


if __name__ == "__main__":
    main()
