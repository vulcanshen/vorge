"""Pachelbel's Canon in D (public domain) on a piano alone, laid under a film:
the ground of eight chords goes round in whole rounds across each long
stretch of the film, and only what the right hand plays over it changes
with the picture. The notes are written here; render.swift plays them on
the piano GarageBand installs.

  python3 -I canon.py <canon.json> <out.wav>            the whole film
  python3 -I canon.py <canon.json> <out.wav> <from> <to>  those seconds only, to listen to a part

canon.json (times in seconds of the finished film; see README.md):
  {"seconds": 297.87,
   "intro":     {"from": 0, "to": 14.5},                  the end of the ground, held (optional)
   "stretches": [{"from": 14.5, "to": 160.5, "parts": [
                   {"at": 14.5, "right": ["one"], "left": "broken", "loud": 5}, ...]}, ...],
   "climb":     {"from": 163.5, "to": 166.5},             A climbs from the bass into the D after it (optional)
   "beats":     {"from": 279.0, "to": 290.9, "at": [279.0, 279.5, ...],
                 "right": ["eight"], "octave": true, "left": "full", "loud": 13},   (optional)
   "end": 290.9}
"""
import json
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = "/Library/Application Support/Logic/Sampler Instruments/01 Acoustic Pianos/"
PIANO = LIB + "%s.exs" % os.environ.get("PIANO", "Grand Piano")   # or Yamaha Grand Piano
CHORD = 2.0                                                         # seconds a chord, as written

N = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def m(name):
    """'F#5' -> 78"""
    return 12 * (int(name[-1]) + 1) + N[name[0]] + (1 if "#" in name else 0)


def line(text):
    return [m(x) for x in text.split()]


# The ground: root, and whether the third over it is minor.
GROUND = [("D2", 0), ("A2", 0), ("B1", 1), ("F#2", 1), ("G2", 0), ("D2", 0), ("G2", 0), ("A2", 0)]

even = lambda each, notes: [(each, n) for n in notes]
LONG_SHORT = [0.5, 0.25, 0.25, 0.5, 0.25, 0.25]
RUN = [0.25] * 8
# What the right hand can play over one round: (seconds a note in a two-second chord, note).
RIGHT = {
    "one": even(2, line("F#5 E5 D5 C#5 B4 A4 B4 C#5")),
    "under": even(2, line("D5 C#5 B4 A4 G4 F#4 G4 E4")),
    "two": even(1, line("D5 F#5 A5 G5 F#5 D5 F#5 E5 D5 B4 D5 A4 G4 B4 A4 G4")),
    "two_b": even(1, line("F#4 D4 E4 C#5 D5 F#5 A5 A4 B4 G4 A4 F#4 D4 D5 D5 C#5")),
    "four": even(0.5, line("D5 C#5 D5 D4 C#4 A4 E4 F#4 D4 D5 C#5 B4 C#5 F#5 A5 B5 "
                           "G5 F#5 E5 G5 F#5 E5 D5 C#5 B4 A4 G4 F#4 E4 G4 F#4 E4")),
    "four_b": even(0.5, line("D4 E4 F#4 G4 A4 E4 A4 G4 F#4 B4 A4 G4 A4 G4 F#4 E4 "
                             "D4 B3 B4 C#5 D5 C#5 B4 A4 G4 F#4 E4 B4 A4 B4 A4 G4")),
    "eight": list(zip((LONG_SHORT + RUN) * 4, line(
        "A5 F#5 G5 A5 F#5 G5 A5 A4 B4 C#5 D5 E5 F#5 G5 "
        "F#5 D5 E5 F#5 F#4 G4 A4 B4 A4 G4 A4 F#4 G4 A4 "
        "G4 B4 A4 G4 F#4 E4 F#4 E4 D4 E4 F#4 G4 A4 B4 "
        "G4 B4 A4 B4 C#5 D5 A4 B4 C#5 D5 E5 F#5 G5 A5"))),
}


def by_chord(notes):
    """A line of a round, cut into what falls in each of its eight chords:
    (where in the chord, how long, note), both as parts of a chord."""
    out, t = [[] for _ in range(8)], 0.0
    for each, n in notes:
        out[int(t / CHORD + 1e-6)].append(((t % CHORD) / CHORD, each / CHORD, n))
        t += each
    return out


def order(n):
    """The chords a short closing run of n chords goes through: ends on G then A."""
    if n <= 2:
        return [6, 7][-n:]
    return [i % 8 for i in range(n - 2)] + [6, 7]


def left(out, t, d, i, how, loud, rnd):
    name, minor = GROUND[i]
    root = m(name)
    third = root + (15 if minor else 16)
    v = lambda base: max(20, min(112, base + loud + rnd.randint(-3, 3)))
    if how == "held":
        out.append([t, d, root, v(52)])
        out.append([t, d, root + 12, v(44)])
        out.append([t + d / 2, d / 2, root + 7, v(38)])
        return
    out.append([t, d, root, v(58)])                    # the bass rings under the rest
    for k, n in enumerate((root + 7, root + 12, third)):
        out.append([t + d / 4 * (k + 1), d - d / 4 * (k + 1), n, v(44)])
    if how == "full":
        out.append([t, d, root - 12, v(46)])


def score(plan):
    total = plan["seconds"]
    rnd = random.Random(7)
    right, low, last = [], [], []

    def melody(part, k, i, a, d):
        for li, name in enumerate(part["right"]):
            for at, long, note in by_chord(RIGHT[name])[i]:
                vel = 74 + part["loud"] + (6 if at == 0 else 0) - (14 if li else 0) + rnd.randint(-4, 4)
                vel = max(30, min(120, vel))
                t = a + (k + at) * d + rnd.uniform(0, 0.012)
                right.append([t, long * d * 1.08 + 0.05, note, vel])
                if part.get("octave") and li == 0:
                    right.append([t, long * d * 1.08 + 0.05, note + 12, vel - 16])

    if "intro" in plan:
        a, b = plan["intro"]["from"], plan["intro"]["to"]
        n = max(2, round((b - a) / CHORD))
        for k, i in enumerate(([4, 5, 6, 7] * n)[-n:]):
            left(low, a + k * (b - a) / n, (b - a) / n, i, "held", plan["intro"].get("loud", 14), rnd)

    for s in plan["stretches"]:
        # Whole rounds, never begun again and never cut: a chord as near two
        # seconds as that lets it be. What is played over it changes with the
        # picture, at the chord that begins once the picture has.
        a, b, parts = s["from"], s["to"], s["parts"]
        n = max(8, round((b - a) / CHORD / 8) * 8)
        d = (b - a) / n
        for k in range(n):
            t = a + k * d
            part = [p for p in parts if p["at"] <= t + 0.05][-1]
            left(low, t, d, k % 8, part["left"], part["loud"], rnd)
            melody(part, k, k % 8, a, d)
        print("%.1f-%.1f: %d rounds, %.3f s a chord" % (a, b, n / 8, d))

    if "beats" in plan:
        # Each change comes on a beat: a chord is two seconds, four changes to
        # a chord, and each change is marked by a high note and a low one.
        bt = plan["beats"]
        a, b, d = bt["from"], bt["to"], CHORD
        n = round((b - a) / CHORD)
        if abs((b - a) - n * CHORD) >= 0.05:
            sys.exit("beats: %.2f to %.2f is not a whole number of two-second chords" % (a, b))
        chords = order(n)
        for t in bt["at"]:
            root = m(GROUND[chords[min(n - 1, int((t - a) / d + 1e-6))]][0])
            right.append([t, 0.45, root + 36, 96])
            low.append([t, 0.45, root + 12, 84])
        for k, i in enumerate(chords):
            left(low, a + k * d, d, i, bt["left"], bt["loud"], rnd)
            melody(bt, k, i, a, d)

    if "climb" in plan:
        # After a stop: A climbs from the bottom, louder as it goes, into the D
        # the next stretch begins on.
        a, b = plan["climb"]["from"], plan["climb"]["to"]
        climb = line("A2 E3 A3 C#4 E4 A4 C#5 E5 A5")
        step = min(0.22, (b - a) / (len(climb) + 2))
        for k, note in enumerate(climb):
            t = b - step * (len(climb) - k)
            last.append([t, b - t + 0.3, note, 46 + 7 * k])

    # The end: D, rolled from the bottom, answered by a few notes climbing out
    # of it, each softer (this piano dies away within two seconds).
    end = plan["end"]
    for i, note in enumerate(line("D2 A2 D3 F#3 A3 D4 F#4 A4 D5")):
        last.append([end + 0.07 * i, total - end - 0.4, note, 84 - 2 * i])
    for at, name, v in ((1.5, "F#5", 62), (2.5, "A5", 56), (3.5, "D6", 50), (2.5, "D3", 50), (3.5, "A3", 44)):
        last.append([end + at, total - end - at - 0.4, m(name), v])
    return {"seconds": total, "tracks": [
        {"instrument": PIANO, "gain": 3, "pan": 0.12, "reverb": 26, "notes": right},
        {"instrument": PIANO, "gain": 0, "pan": -0.12, "reverb": 26, "notes": low},
        {"instrument": PIANO, "gain": 3, "pan": 0, "reverb": 60, "notes": last},
    ]}


def main():
    if len(sys.argv) not in (3, 5):
        sys.exit(__doc__)
    plan = json.load(open(sys.argv[1], encoding="utf-8"))
    out = os.path.abspath(sys.argv[2])
    if not os.path.exists(PIANO):
        sys.exit("找不到鋼琴取樣:%s\n要先裝 GarageBand 並下載它的聲音資料庫(在 GarageBand 裡由使用者自己下載)。" % PIANO)
    sc = score(plan)
    if len(sys.argv) == 5:
        a, b = float(sys.argv[3]), float(sys.argv[4])
        for t in sc["tracks"]:
            t["notes"] = [[n[0] - a] + n[1:] for n in t["notes"] if a <= n[0] < b]
        sc["seconds"] = b - a
    work = os.path.dirname(out)
    path = os.path.join(work, "score.json")
    json.dump(sc, open(path, "w"))
    tool = os.path.join(work, "score-render")
    src = os.path.join(HERE, "render.swift")
    if not os.path.exists(tool) or os.path.getmtime(tool) < os.path.getmtime(src):
        subprocess.run(["swiftc", "-O", src, "-o", tool], check=True)
    raw = os.path.join(work, "score-raw.wav")
    subprocess.run([tool, path, raw], check=True)
    d = sc["seconds"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
                    "afade=t=in:d=0.3,afade=t=out:st=%.2f:d=1.5,alimiter=limit=0.7" % (d - 1.5), out], check=True)
    print(out)


main()
