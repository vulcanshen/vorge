"""The film with the series' ending after it, as one file.

  picture    the film without its fade to black (post.py build joined, rendered to work/join/film-picture.mp4), cut
             straight to the ending's picture; both are hyperframes' H.264 (High, 30 fps, the same time base), so they
             are put one after the other without encoding again
  sound      the film's master (work/mix/work/master.wav) as it is; its end accent left to ring TAIL s more under the
             ending's first card (the film's last accent sounds just before the film's end and would be cut there;
             the ending's music comes in after the film's has finished); then the ending's own sound. Put together from
             the wav files, AAC once
  subtitles  the film's, then the ending's moved by the film's length
  chapters   the film's, then the ending's (the look's upload.outro_chapter) where the ending starts: in the mp4, and in
             the YouTube text (upload.py, written again)
Then the checks: the delivered file's loudness and true peak; 3 s either side of the joint; 5 frames either side
of it (how bright each is) and the sound's waveform across it; three subtitles either side of it in both languages.
The film on its own (out/<name>-draft-vN.mp4 from run.sh) still goes out to black and is not changed.

The ending (handoff.json spec.segments): outro, the folder of its drafts (<its name>-draft-<version>-picture.mp4 and
<its name>-draft-<version>.en.srt / .zh-TW.srt); outro_sound, its sound (a 48 kHz wav, from the joint on).

    $VORGE_TTS_PY -I join.py <the ending's version> <this version>
      e.g. v1 v10 → out/<name>-draft-v10.mp4, .en.srt, .zh-TW.srt, .join.txt
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402
import mix  # noqa: E402  (loudness, run)
import upload  # noqa: E402

WORK, OUT = cfg.WORK, cfg.OUT
J = WORK / "join"
SR, TAIL, TAIL_FADE = 48000, 2.0, 0.5
SEG = cfg.SPEC.get("segments", {})
if not (SEG.get("outro") and SEG.get("outro_sound")):
    sys.exit("no ending to join: handoff.json spec.segments needs outro (its drafts' folder) and outro_sound")
ending, ever, ver = Path(SEG["outro"]).resolve(), sys.argv[1], sys.argv[2]
EPICS = sorted(ending.glob(f"*-draft-{ever}-picture.mp4"))
if len(EPICS) != 1:
    sys.exit(f"{ending}: {len(EPICS)} pictures named *-draft-{ever}-picture.mp4, not one")
EPIC = EPICS[0]
EDRAFT = EPIC.name[: -len("-picture.mp4")]  # the ending's draft, its subtitles named after it
ESOUND = Path(SEG["outro_sound"])
FINAL = OUT / f"{cfg.NAME}-draft-{ver}.mp4"
MONO_FILE = cfg.font("mono") or "Courier"  # the labels of the check sheet


def frames(video):
    return int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                               "stream=nb_read_packets", "-of", "csv=p=0", str(video)], capture_output=True, text=True,
                              check=True).stdout.strip())


def read_srt(p):
    out = []
    for block in p.read_text().strip().split("\n\n"):
        ln = block.strip().split("\n")
        a, b = (x.strip() for x in ln[1].split("-->"))
        out.append([secs(a), secs(b), "\n".join(ln[2:])])
    return out


def secs(s):
    h, m, rest = s.split(":")
    sec, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def main():
    J.mkdir(parents=True, exist_ok=True)
    tl = json.loads((WORK / "timeline.json").read_text())
    film_pic = J / "film-picture.mp4"
    n1 = frames(film_pic)
    V1 = n1 / 30  # the joint: the ending's first frame
    n2 = frames(EPIC)
    total = (n1 + n2) / 30

    master, sr = sf.read(WORK / "mix/work/master.wav", always_2d=True)
    assert sr == SR
    if mix.MUSIC:
        # ---- the sound: the film's end accent rung out. The score again on the film's own plan, TAIL longer: the
        # accents are the same sample for sample (checked), and go on after the film's end
        plan = json.loads((WORK / "mix/plan.json").read_text())
        (J / "mix").mkdir(exist_ok=True)
        (J / "mix/plan.json").write_text(json.dumps({**plan, "duration": plan["duration"] + TAIL + 0.5}, indent=1))
        mix.run([sys.executable, "-I", mix.MUSIC, J / "mix/plan.json", J / "mix/work"])
        acc, _ = sf.read(WORK / "mix/work/accents.wav", always_2d=True)
        acc2, _ = sf.read(J / "mix/work/accents.wav", always_2d=True)
        same = float(np.abs(acc2[: len(acc)] - acc).max())
        if same > 1e-6:
            sys.exit(f"the score's accents are not the same with a longer plan (max difference {same})")
        # the master over its last 0.4 s is nothing but the end accent (no voice; the pad faded out), at mix.py's gain
        # (its .sound.txt) and later by the delay of mix.py's two limiters (alimiter looks ahead; about 10 ms): both
        # found by matching the two, and the accent goes on from there
        film_ver = sorted(OUT.glob(f"{cfg.NAME}-draft-v*.sound.txt"), key=lambda p: int(re.search(r"-v(\d+)\.", p.name).group(1)))[-1]
        gain_db = float(re.search(r"gain ([-+][\d.]+) dB", film_ver.read_text()).group(1))
        g, k, N = 10 ** (gain_db / 20), int(0.4 * SR), len(master)
        fits = []
        for lag in range(0, 2000):
            a, m = acc[N - k - lag:N - lag], master[-k:]
            fits.append(((a * m).sum() / np.sqrt((a * a).sum() * (m * m).sum()), lag, (a * m).sum() / (a * a).sum()))
        corr, lag, g_fit = max(fits)
        if corr < 0.99 or abs(20 * np.log10(g_fit / g)) > 0.1:
            sys.exit(f"the master's end is not the accent at {gain_db} dB ({film_ver.name}): best match {corr:.4f} at {lag} samples, "
                     f"{20 * np.log10(abs(g_fit)):.2f} dB")
        tail = acc2[N - lag:N - lag + int(TAIL * SR)] * g
        f = int(TAIL_FADE * SR)
        tail[-f:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, f)))[:, None]
    else:  # no score: nothing to ring on, the film's sound stops where the film does
        tail = np.zeros((0, 2))
    es, sr2 = sf.read(ESOUND, always_2d=True)
    assert sr2 == SR
    n = int(round(total * SR))
    snd = np.zeros((n, 2))
    snd[:len(master)] += master
    snd[len(master):len(master) + len(tail)] += tail
    j = int(round(V1 * SR))
    snd[j:j + len(es)] += es[: n - j]
    peak = float(np.abs(snd).max())
    sf.write(J / "sound.wav", snd.astype(np.float32), SR, subtype="FLOAT")

    # ---- the picture, the chapters, the file
    (J / "pictures.txt").write_text(f"file '{film_pic}'\nfile '{EPIC}'\n")
    pic = J / "picture.mp4"
    mix.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", J / "pictures.txt", "-c", "copy", pic])
    marks = [(0 if i == 0 else c["film"], c["title"]) for i, c in enumerate(tl["chapters"])] + [(V1, upload.OUTRO["en"])]
    meta = [";FFMETADATA1", f"title={cfg.UPLOAD.get('en', {}).get('title', cfg.NAME)}"]
    for i, (t, title) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else total
        meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(round(t * 1000))}", f"END={int(round(end * 1000))}", f"title={title}"]
    (J / "chapters.txt").write_text("\n".join(meta) + "\n")
    mix.run(["ffmpeg", "-y", "-v", "error", "-i", pic, "-i", J / "sound.wav", "-i", J / "chapters.txt", "-map", "0:v:0", "-map", "1:a:0",
             "-map_metadata", "2", "-map_chapters", "2", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", FINAL])
    upload.main(outro_at=V1)

    # ---- subtitles
    subs = {}
    for lang in ("en", "zh-TW"):
        a = read_srt(OUT / f"{cfg.NAME}.{lang}.srt")
        b = [[s + V1, e + V1, t] for s, e, t in read_srt(ending / f"{EDRAFT}.{lang}.srt")]
        both = a + b
        bad = [i for i in range(len(both) - 1) if both[i][1] > both[i + 1][0]]
        if bad:
            sys.exit(f"{lang}: subtitles overlap at {bad}")
        (OUT / f"{cfg.NAME}-draft-{ver}.{lang}.srt").write_text(
            "\n".join(f"{i}\n{upload_ts(s)} --> {upload_ts(e)}\n{t}\n" for i, (s, e, t) in enumerate(both, 1)))
        subs[lang] = (a[-3:], b[:3])

    # ---- the checks
    rows = []
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate,sample_rate,channels,duration",
                            "-of", "compact", str(FINAL)], capture_output=True, text=True).stdout.strip()
    rows += [f"{FINAL.name}: {n1} + {n2} frames = {total:.3f} s; the ending from {V1:.3f} s "
             f"({int(V1) // 60}:{V1 % 60:06.3f})", *("  " + x for x in probe.splitlines()), ""]
    fi, fp = mix.loudness(FINAL)
    rows += [f"loudness (the delivered file, AAC): {fi:.1f} LUFS, true peak {fp:.1f} dBTP{'' if fp <= -1 else '  OVER -1'}",
             f"  before AAC: highest sample {20 * np.log10(peak):.1f} dBFS"]
    for name, (s, e) in (("3 s before the joint", (V1 - 3, V1)), ("3 s after the joint ", (V1, V1 + 3))):
        li, lp = mix.loudness(FINAL, s, e)
        rows.append(f"  {name} ({s:.2f}–{e:.2f}): {li:.1f} LUFS, true peak {lp:.1f} dBTP")
    ti, tp = mix.loudness(J / "sound.wav", V1, V1 + 3)
    rows.append(f"  (the same 3 s before AAC: {ti:.1f} LUFS, peak {tp:.1f})")
    # a jump in the sound at the joint: the largest step between two samples within 50 ms of it, against the 2 s before
    d = np.abs(np.diff(snd, axis=0)).max(axis=1)
    near, before = d[j - SR // 20:j + SR // 20].max(), d[j - 2 * SR:j - SR // 20].max()
    rows.append(f"  the largest step between two samples within 50 ms of the joint {near:.4f}; in the 2 s before {before:.4f}")
    if mix.MUSIC:
        rows.append(f"  the film's end accent rung on {TAIL} s (the last {TAIL_FADE} s faded), from where the master stops: the master "
                    f"is the accent {lag} samples later at {20 * np.log10(g_fit):.2f} dB (match {corr:.4f}; mix.py's gain {gain_db} dB)")
    rows.append("")
    # five frames either side, taken by their number (a seek by time can land on the next frame): how bright each is
    # (0–255), out to a sheet
    for old in J.glob("joint-*.png"):
        old.unlink()
    mix.run(["ffmpeg", "-y", "-v", "error", "-i", FINAL, "-vf", f"select='between(n\\,{n1 - 5}\\,{n1 + 4})',scale=480:-1",
             "-fps_mode", "passthrough", J / "joint-%02d.png"])
    shots = []
    for k, i in enumerate(range(n1 - 5, n1 + 5), start=1):
        p = J / f"joint-{k:02d}.png"
        g8 = subprocess.run(["magick", str(p), "-colorspace", "Gray", "-format", "%[fx:mean*255]", "info:"], capture_output=True,
                            text=True, check=True).stdout
        shots.append((i, p, float(g8)))
    rows.append("frames either side of the joint (frame, time, mean brightness 0–255):")
    rows += [f"  {i} {i / 30:8.3f}  {y:5.1f}{'  (the ending)' if i >= n1 else ''}" for i, _, y in shots]
    mix.run(["magick", "montage", "-font", MONO_FILE, "-pointsize", "16",
             "-fill", "#ddd", *sum((["-label", f"{i} ({i / 30:.3f})", str(p)] for i, p, _ in shots), []), "-tile", "5x",
             "-geometry", "+4+4", "-background", "#333", J / "joint-frames.png"])
    mix.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{V1 - 1.5:.3f}", "-t", "3", "-i", FINAL, "-filter_complex",
             "showwavespic=s=1600x400:split_channels=1", "-frames:v", "1", J / "joint-wave.png"])
    rows += ["", "subtitles either side of the joint:"]
    for lang, (a, b) in subs.items():
        rows.append(f"  {lang}:")
        rows += [f"    {upload_ts(s)} --> {upload_ts(e)}  {t.replace(chr(10), ' / ')}" for s, e, t in a + b]
    rows += ["", "chapters (YouTube, en):", *("  " + x for x in upload.chapters("en", V1)),
             "chapters (YouTube, zh):", *("  " + x for x in upload.chapters("zh", V1))]
    (OUT / f"{cfg.NAME}-draft-{ver}.join.txt").write_text("\n".join(rows) + "\n")
    print("\n".join(rows))
    print(f"\nwork/join/joint-frames.png, work/join/joint-wave.png; out/youtube-en.txt and out/youtube-zh-TW.txt written again")


def upload_ts(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


if __name__ == "__main__":
    main()
