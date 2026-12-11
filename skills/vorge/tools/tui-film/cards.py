"""The film's cards: the series' (handoff.json spec.cards, a folder with cards.py) or, without one, the neutral ones
beside this file (cards_default.py). Either has main(take, at) and writes work/cards/: title.png, thumb.png,
chapter-<n>-0/1/2.png for each chapter with a chapter card in the cues, install.png and install.json (the box of each
part, for the cues' card:<part>); and out/thumbnail.png.

Run from the film's folder: $VORGE_PY -I cards.py <take.mp4> <time of a full screen in the take>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402

if __name__ == "__main__":
    cfg.cards().main(sys.argv[1], float(sys.argv[2]))
