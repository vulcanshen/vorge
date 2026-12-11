"""The last check before upload: what goes up, not only what is on screen.
1. realdata.py's patterns over the joined film's mp4 tags, its two subtitle files, the title and description in
   both languages, the chapters and the thumbnail's metadata (realdata.py reads the screens and the standalone film's
   subtitles only).
2. The two subtitle files: the same count and times, no overlap, line lengths, reading speed, and the English of the
   film's part word for word the cues' sub.
    python3 -I uploadcheck.py <hostname> <login> v<joined>        (run from the film's folder)"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402

# the film's own part of the joined film ends here; the ending starts on the next frame (join.py)
FILM_END = json.loads((cfg.WORK / "timeline.json").read_text())["film_end"]
host, user, ver = sys.argv[1:4]
V = f"out/{cfg.NAME}-draft-{ver}"  # paths from the film's folder, as they are printed (and in the tools' output)

# ---- 1. nothing real in what goes up
private = cfg.PRIVATE
words = [w.strip() for w in private.read_text().splitlines() if w.strip()] if private and private.exists() else None
texts = {f: (cfg.FILM / f).read_text() for f in (f"{V}.en.srt", f"{V}.zh-TW.srt", "out/youtube-en.txt", "out/youtube-zh-TW.txt",
                                                  "out/youtube-chapters.txt")}
texts[f"{V}.mp4 tags"] = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags:stream_tags:chapter_tags", "-of",
                                         "default", f"{V}.mp4"], capture_output=True, text=True, check=True, cwd=cfg.FILM).stdout
texts["thumbnail.png metadata"] = subprocess.run(["magick", "identify", "-verbose", "out/thumbnail.png"], capture_output=True,
                                                 text=True, check=True, cwd=cfg.FILM).stdout
pats = {"home path": r"/(?:Users|home)/", "login name": re.escape(user), "machine name": re.escape(host),
        "e-mail": r"[\w.+-]+@[\w-]+\.[\w.]+"}
pats.update({f"private word {i + 1}": re.escape(w) for i, w in enumerate(words or [])})
allowed = cfg.LOOK["realdata"]["allowed"]
bad = 0
for name, p in pats.items():
    hits = set()
    for f, t in texts.items():
        for m in re.finditer(p, t, re.I if name in ("login name", "machine name") else 0):
            ctx = t[max(0, m.start() - 40): m.end() + 40].replace("\n", " ")
            if not any(re.search(a, ctx) for a in allowed):
                hits.add(f"{f}: {ctx}")
    bad += len(hits)
    print(f"{name}: {len(hits)}" + "".join(f"\n    {h}" for h in sorted(hits) if not name.startswith("private")))
if words is None:
    print(f"private words: skipped (handoff.json local.private_words {'names a file that is not there' if private else 'is not set'})")
print("searched:", ", ".join(texts))
print("versions:", sorted(set(re.findall(r"v\d+\.\d+\.\d+", "\n".join(texts.values())))))
print("addresses:", sorted(set(re.findall(r"https?://\S+", "\n".join(texts.values())))))


# ---- 2. the subtitles
def parse(f):
    out = []
    for blk in (cfg.FILM / f).read_text().strip().split("\n\n"):
        ls = blk.split("\n")
        a, b = [sum(float(x) * m for x, m in zip(re.split("[:,]", t)[:3], (3600, 60, 1))) + int(t[-3:]) / 1000
                for t in ls[1].split(" --> ")]
        out.append((a, b, ls[2:]))
    return out


en, zh = parse(f"{V}.en.srt"), parse(f"{V}.zh-TW.srt")
differ = sum(1 for x, y in zip(en, zh) if abs(x[0] - y[0]) > 1e-3 or abs(x[1] - y[1]) > 1e-3)
overlaps = [i + 1 for i in range(len(en) - 1) if en[i][1] > en[i + 1][0] + 1e-6]
print("pieces: en", len(en), "zh", len(zh), "| times differ:", differ, "| overlaps:", overlaps)
print("lines a piece at most: en", max(len(x[2]) for x in en), "zh", max(len(x[2]) for x in zh),
      "| longest line: en", max(len(l) for x in en for l in x[2]), "zh", max(len(l) for x in zh for l in x[2]))
cps = sorted(((len("".join(x[2])) / (x[1] - x[0]), i + 1) for i, x in enumerate(zh)), reverse=True)[:3]
wps = sorted(((len(" ".join(x[2]).split()) / (x[1] - x[0]), i + 1) for i, x in enumerate(en)), reverse=True)[:3]
print("fastest: zh characters a second", [(round(c, 1), n) for c, n in cps], "| en words a second", [(round(c, 1), n) for c, n in wps])
cues = cfg.CUES["cues"]
norm = lambda s: re.sub(r"\s+", " ", s).strip()
same = norm(" ".join(" ".join(x[2]) for x in en if x[1] <= FILM_END)) == norm(" ".join(c["sub"] for c in cues if c.get("sub")))
print("the film's English subtitles are cues.json's sub word for word:", same)
bad += len(en) != len(zh) or differ or len(overlaps) or not same
sys.exit(1 if bad else 0)
