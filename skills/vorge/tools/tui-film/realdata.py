"""Nothing real on screen: every screen of the tmux replay, both subtitle files, the page and the cards' text (the svg
they are drawn from), searched for a home path, the user's login name, this machine's name, e-mail addresses and any
private word in the private-words file (handoff.json local.private_words: one per line, e.g. a work domain; kept on
this machine only, never in the tools; without it that search is skipped, and the report says so).
    python -I realdata.py <hostname> <login>          (run from the film's folder)
The public addresses the look allows (realdata.allowed, e.g. the repo the install card shows) and made-up e-mail
domains are allowed. The demo's people (film.json people) are listed as they show on screen."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402

host, user = sys.argv[1], sys.argv[2]
private = cfg.PRIVATE
words = [w.strip() for w in private.read_text().splitlines() if w.strip()] if private and private.exists() else None
S = json.loads((cfg.WORK / "layout/screens.json").read_text())
screens = ["\n".join(sc["rows"]) for sc in S["screens"]]
cards = [p.read_text() for p in sorted((cfg.WORK / "cards/layers").glob("*.svg"))]
texts = screens + [(cfg.OUT / f"{cfg.NAME}.en.srt").read_text(), (cfg.OUT / f"{cfg.NAME}.zh-TW.srt").read_text(),
                   (cfg.WORK / "hf-draft/index.html").read_text(), *cards]
pats = {"home path": r"/(?:Users|home)/", "login name": re.escape(user), "machine name": re.escape(host),
        "e-mail": r"[\w.+-]+@[\w-]+\.[\w.]+"}
pats.update({f"private word {i + 1}": re.escape(w) for i, w in enumerate(words or [])})
allowed = [*cfg.LOOK["realdata"]["allowed"], r"@example\.(com|org)", r"noreply@"]
bad = 0
for name, p in pats.items():
    hits = set()
    for t in texts:
        for m in re.finditer(p, t):
            ctx = t[max(0, m.start() - 40): m.end() + 40].replace("\n", " ")
            if not any(re.search(a, ctx) for a in allowed):
                hits.add(ctx)
    bad += len(hits)
    print(f"{name}: {len(hits)}", *sorted(hits)[:5], sep="\n  ")
if words is None:
    print(f"private words: skipped (handoff.json local.private_words {'names a file that is not there' if private else 'is not set'})")


def person(name):
    """A name as it may show: whole, or its last word cut short at the edge of a column (down to its first letter)."""
    first, _, last = name.rpartition(" ")
    if not first:
        return re.escape(name)
    return "|".join(re.escape(f"{first} {last[:k]}") for k in range(len(last), 0, -1))


joined = "\n".join(screens)
people = "|".join(person(p) for p in cfg.F.get("people", []))
print("authors on screen:", sorted(set(re.findall(people, joined))) if people else [])
print("dates on screen:", sorted(set(re.findall(r"20\d\d-\d\d-\d\d", joined))))
print("versions anywhere:", sorted(set(re.findall(r"v\d+\.\d+\.\d+", "\n".join(texts)))))
sys.exit(1 if bad else 0)
