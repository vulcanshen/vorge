"""The film's sound and the final file.

The narration placed by work/timeline.json, each line at the look's voice loudness (mix.voice_lufs); the series' score
(handoff.json spec.music) under it: the pad ducked while the narration speaks, the accents not; the whole at
mix.master_lufs, peaks under -1 dBFS. Every gain is a fixed number worked out from a measurement, then a limiter;
nothing is normalised on the fly. Accents come from the cues ("accent": kind, and at: a time in the line, or
"toast after key:N": when a toast first shows after that key). Without a score: no pad and no accents, the narration
alone. Then the picture, the sound and the chapters go into one mp4, and the chapter list for YouTube is written.

The score is a program: <python> -I <spec.music> <plan.json> <out dir>; it reads plan.json (duration, sfx: [{kind,
at, cue}]) and writes <out dir>/bed.wav and accents.wav.

Run from the film's folder with a python that has numpy and soundfile:
  $VORGE_TTS_PY -I mix.py <picture.mp4> <final.mp4>
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402
import layout  # noqa: E402
import post  # noqa: E402

WORK, OUT = cfg.WORK, cfg.OUT
MIX = WORK / "mix"
W = MIX / "work"
CUES = cfg.CUES
LOUD = cfg.LOOK["mix"]
TERM = cfg.LOOK["terminal"]
FILM_W = 1920
MUSIC = cfg.SPEC.get("music")


def run(args):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"failed: {' '.join(map(str, args[:6]))}...\n{r.stderr[-2000:]}")
    return r


def loudness(path, start=None, end=None):
    af = "ebur128=peak=true" if start is None else f"atrim={start:.3f}:{end:.3f},ebur128=peak=true"
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", af, "-f", "null", "-"])
    i = re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", r.stderr)
    p = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", r.stderr)
    f = lambda v: float(v) if v != "-inf" else float("-inf")
    return f(i[-1]), (f(p[-1]) if p else 0.0)


def toast_after(t0, within=2.5):
    """The take time of the first big change at or after take time t0 (grey, 480 wide; 2000 pixels moved by 24 levels)."""
    import numpy as np
    W, H = 480, round(480 * TERM["take_h"] / FILM_W)
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t0 - 0.1):.3f}", "-i", str(WORK / "take/take.mp4"), "-t", f"{within:.2f}",
                        "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True)
    fr = [np.frombuffer(p.stdout[i:i + W * H], np.uint8).astype(np.int16) for i in range(0, len(p.stdout) - W * H + 1, W * H)]
    for i in range(1, len(fr)):
        if int((np.abs(fr[i] - fr[i - 1]) > 24).sum()) >= 2000:
            return max(0, t0 - 0.1) + i / 25
    raise SystemExit(f"no toast within {within} s of take {t0:.2f}")


def accents(F):
    out = []
    for c in CUES["cues"]:
        a = c.get("accent")
        if not a:
            continue
        if isinstance(a, str):  # a card: at its start (the title a moment in)
            seg = next(s for s in F.tl["segments"] if s["kind"] == "card" and s["chapter"] == c["chapter"] and s["card"] == c["card"])
            out.append({"kind": a, "at": round(seg["film"] + (0.25 if a == "title" else 0.05), 3), "cue": c["id"]})
            continue
        m = re.match(r"toast after (key:\d+)", a["at"])
        if m:
            # when the toast shows in the take itself, not in the tmux replay: after a git command the take runs on
            # its own clock (a toast once came 0.5 s later in the replay than in the take). The first frame after the
            # key where a toast's worth of the screen changed (2000 pixels at 480 wide).
            k = [x for x in F.keys if x["cue"] == c["id"]][int(m.group(1)[4:])]
            out.append({"kind": a["kind"], "at": round(F.film_of_take(toast_after(k["take"])), 3), "cue": c["id"]})
        else:
            out.append({"kind": a["kind"], "at": F.when(c["id"], a["at"]), "cue": c["id"]})
    return sorted(out, key=lambda x: x["at"])


def main():
    picture, final = sys.argv[1], sys.argv[2]
    F = post.Film()
    W.mkdir(parents=True, exist_ok=True)
    dur = F.tl["film_end"]
    sfx = accents(F) if MUSIC else []
    narration = [{"id": l["id"], "file": str(WORK / f"tts/final/takes/{l['id']}-1.wav"), "at": l["film"], "dur": l["dur"]}
                 for l in F.tl["lines"]]
    (MIX / "plan.json").write_text(json.dumps({"duration": dur, "sfx": sfx, "narration": narration}, indent=1))

    # 1. the narration: each line measured, then a fixed gain to the voice loudness
    inputs = ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=mono"]
    filters, labels = [], ["[0:a]"]
    for k, n in enumerate(narration, start=1):
        i, _ = loudness(n["file"])
        n["gain"] = round(LOUD["voice_lufs"] - i, 2)
        ms = int(round(n["at"] * 1000))
        inputs += ["-i", n["file"]]
        filters.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=mono,volume={n['gain']:.2f}dB,adelay={ms}|{ms}[a{k}]")
        labels.append(f"[a{k}]")
    filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:dropout_transition=0,apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[v]")
    (W / "voice-filter.txt").write_text(";\n".join(filters))
    voice = W / "voice.wav"
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-/filter_complex", W / "voice-filter.txt", "-map", "[v]", "-ar", "48000", voice])

    mixed = W / "mix.wav"
    if MUSIC:
        # 2. the score (the series' own program, as it is)
        run([sys.executable, "-I", MUSIC, MIX / "plan.json", W])
        bed, acc = W / "bed.wav", W / "accents.wav"
        bi, _ = loudness(bed)
        bg = -30 - bi

        # 3. voice + ducked pad + accents; then one fixed gain to the master loudness and the limiter at -1 dBFS
        run(["ffmpeg", "-y", "-v", "error", "-i", voice, "-i", bed, "-i", acc, "-filter_complex",
             "[0:a]pan=stereo|c0=c0|c1=c0,asplit=2[v1][v2];"
             f"[1:a]volume={bg:.2f}dB[b];[b][v2]sidechaincompress=threshold=0.05:ratio=6:attack=30:release=600[bd];"
             f"[v1][bd][2:a]amix=inputs=3:normalize=0,atrim=0:{dur:.3f},alimiter=limit={LOUD['limit']}:level=false[m]",
             "-map", "[m]", "-ar", "48000", mixed])
    else:
        # 2-3. no score: the voice alone, then the same gain and limiter
        run(["ffmpeg", "-y", "-v", "error", "-i", voice, "-filter_complex",
             f"[0:a]pan=stereo|c0=c0|c1=c0,atrim=0:{dur:.3f},alimiter=limit={LOUD['limit']}:level=false[m]",
             "-map", "[m]", "-ar", "48000", mixed])
    i, p = loudness(mixed)
    master = W / "master.wav"
    gain = LOUD["master_lufs"] - i
    run(["ffmpeg", "-y", "-v", "error", "-i", mixed, "-af", f"volume={gain:.2f}dB,alimiter=limit={LOUD['limit']}:level=false", master])
    i2, p2 = loudness(master)

    # 4. the table: every line, every chapter, every accent; and whether an accent lands on speech
    pad = f"; pad {bg:+.1f} dB" if MUSIC else "; no score"
    rows = [f"master.wav (before AAC): {i2:.1f} LUFS, true peak {p2:.1f} dBTP (mix {i:.1f} LUFS, gain {gain:+.2f} dB{pad})", "",
            "lines (in the master):", f"{'line':6}{'film':>8}{'LUFS':>8}{'peak':>8}"]
    for n in narration:
        li, lp = loudness(master, n["at"], n["at"] + n["dur"])
        n["master_lufs"], n["master_peak"] = li, lp
        rows.append(f"{n['id']:6}{n['at']:8.2f}{li:8.1f}{lp:8.1f}")
    rows += ["", "chapters:"]
    chs = F.tl["chapters"] + [{"film": dur, "title": "(end)"}]
    for a, b in zip(chs, chs[1:]):
        ci, cp = loudness(master, a["film"], b["film"])
        rows.append(f"  {a['film']:7.2f}–{b['film']:7.2f}  {ci:6.1f} LUFS  peak {cp:5.1f}  {a['title']}")
    if MUSIC:
        # where each accent sounds, measured in accents.wav (20 ms frames): the body is within 12 dB of the accent's
        # own peak and must stay off the speech; the tail (within 20 dB) is listed. A window runs from the accent
        # (the big one: 2.5 s before, for its rise) to the next accent (or the next one's rise).
        import numpy as np
        import soundfile as sf
        a, sr = sf.read(acc, always_2d=True)
        h = sr // 50
        a = a[: len(a) // h * h].reshape(-1, h, a.shape[1])
        env = 20 * np.log10(np.sqrt(np.mean(a ** 2, axis=(1, 2))) + 1e-9)
        order = sorted(sfx, key=lambda s: s["at"])
        for i, s in enumerate(order):
            start = s["at"] - 2.5 if s["kind"] == "big" else s["at"] - 0.05
            if i and s["kind"] != "big":
                start = max(start, order[i - 1]["at"] + 0.05)
            nxt = order[i + 1] if i + 1 < len(order) else None
            end = (nxt["at"] - (2.5 if nxt["kind"] == "big" else 0.05)) if nxt else s["at"] + 6
            f0, f1 = int(start * 50), int(end * 50)
            seg = env[f0:f1]
            for name, db in (("body", 12), ("tail", 20)):
                on = np.nonzero(seg > seg.max() - db)[0]
                s[name] = (round((f0 + on[0]) / 50, 2), round((f0 + on[-1] + 1) / 50, 2))
        rows += ["", "accents (measured in accents.wav: body = within 12 dB of the accent's peak, tail = within 20 dB;",
                 "gaps are from the speech before to the body, and from the body to the next line):",
                 f"{'cue':6}{'kind':9}{'at':>8}{'body':>16}{'tail ends':>10}{'LUFS(1.2s)':>12}{'peak':>8}  {'gap before/after':>17}  body on speech"]
        for s in sfx:
            lo, hi = s["body"]
            over = [n["id"] for n in narration if n["at"] < hi and n["at"] + n["dur"] > lo]
            before = min((lo - (n["at"] + n["dur"]) for n in narration if n["at"] + n["dur"] <= lo + 0.01), default=None)
            after = min((n["at"] - hi for n in narration if n["at"] >= s["at"]), default=None)
            gaps = f"{before:.2f}/{after:.2f}" if before is not None and after is not None else "-"
            ai, ap = loudness(master, max(0, s["at"] - 0.1), s["at"] + 1.1)
            s["on_speech"] = over
            body = f"{lo:.2f}–{hi:.2f}"
            rows.append(f"{s['cue']:6}{s['kind']:9}{s['at']:8.2f}{body:>16}{s['tail'][1]:10.2f}{ai:12.1f}{ap:8.1f}  {gaps:>17}  "
                        f"{', '.join(over) if over else 'no'}")
    Path(final).with_suffix(".sound.txt").write_text("\n".join(rows) + "\n")
    print("\n".join(rows))

    # 5. chapters and the final file; the chapter list for the YouTube description
    total_ms = int(round(dur * 1000))
    meta = [";FFMETADATA1", f"title={cfg.UPLOAD.get('en', {}).get('title', cfg.NAME)}"]
    for n, c in enumerate(F.tl["chapters"]):
        start = int(round(c["film"] * 1000)) if n else 0
        end = int(round(F.tl["chapters"][n + 1]["film"] * 1000)) if n + 1 < len(F.tl["chapters"]) else total_ms
        meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={start}", f"END={end}", f"title={c['title']}"]
    (W / "chapters.txt").write_text("\n".join(meta) + "\n")
    run(["ffmpeg", "-y", "-v", "error", "-i", picture, "-i", master, "-i", W / "chapters.txt", "-map", "0:v:0", "-map", "1:a:0",
         "-map_metadata", "2", "-map_chapters", "2", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
         "-shortest", final])
    yt = []
    for n, c in enumerate(F.tl["chapters"]):
        t = 0 if n == 0 else int(c["film"])
        yt.append(f"{t // 60}:{t % 60:02d} {c['title']}")
    (OUT / "youtube-chapters.txt").write_text("\n".join(yt) + "\n")
    print("wrote", final, "and out/youtube-chapters.txt")
    # the file that is handed over, measured again: the AAC encoding raises the peaks (a draft once had a true peak of
    # -2.3 dBTP in master.wav and -1.5 dBTP in the mp4). ebur128 with peak=true gives the true peak.
    fi, fp = loudness(final)
    print(f"handed over ({Path(final).name}, AAC 192k): {fi:.1f} LUFS, true peak {fp:.1f} dBTP"
          f"{'' if fp <= -1.0 else '  OVER -1 dBTP'}")


if __name__ == "__main__":
    main()
