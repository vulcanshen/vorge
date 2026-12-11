"""Where a film's settings come from. Every tool runs from the film's folder (or VORGE_FILM names it) and reads:

  film.json      the film's own: name (used in file names), cues, upload, sandbox, guard, people
  handoff.json   from a series, if there is one: spec (look, fonts, cards, music, reader, narrate, segments), product,
                 local (private_words). Without a series the user or Vorge fills the same structure.
  look           spec.look laid over look_default.json (beside this file): the neutral look, when nothing is given
  this machine   VORGE_* in the environment (paths to the tools) and VORGE_LOCAL, a json of what was measured here

Nothing in this folder names a product, a series, a person or a machine; all of that comes from the files above."""
import importlib.util
import json
import os
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILM = Path(os.environ.get("VORGE_FILM") or Path.cwd()).resolve()
WORK, OUT = FILM / "work", FILM / "out"


def read(p):
    return json.loads(Path(p).read_text())


def merged(a, b):
    """b laid over a, key by key (dicts inside dicts too)."""
    out = dict(a)
    for k, v in b.items():
        out[k] = merged(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return out


F = read(FILM / "film.json")
NAME = F["name"]
CUES_PATH = FILM / F.get("cues", "cues.json")
CUES = read(CUES_PATH)
UPLOAD = read(FILM / F["upload"]) if F.get("upload") else {}
H = read(FILM / "handoff.json") if (FILM / "handoff.json").exists() else {}
SPEC, PRODUCT, LOCAL_H = H.get("spec", {}), H.get("product", {}), H.get("local", {})
LOOK = merged(read(HERE / "look_default.json"), read(SPEC["look"]) if SPEC.get("look") else {})
FONTS = Path(SPEC["fonts"]) if SPEC.get("fonts") else None
OUTRO = Path(SPEC["segments"]["outro"]) if SPEC.get("segments", {}).get("outro") else None
PRIVATE = Path(LOCAL_H["private_words"]) if LOCAL_H.get("private_words") else None

# this machine
ENV = {k: os.environ.get(k, "") for k in ("VORGE_PY", "VORGE_TTS_PY", "VORGE_HYPERFRAMES", "VORGE_GSAP", "VORGE_NARRATE")}
ENV["VORGE_HYPERFRAMES"] = ENV["VORGE_HYPERFRAMES"] or str(Path.home() / ".vorge/bin/hyperframes")
LOCAL = read(os.environ["VORGE_LOCAL"]) if os.environ.get("VORGE_LOCAL") else {}


def module(path, default):
    """A tool given as a file (the series' reader, its cards), or this folder's default."""
    p = Path(path) if path else HERE / default
    spec = importlib.util.spec_from_file_location(p.stem + "_" + str(abs(hash(str(p)))), p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def reader():
    return module(SPEC.get("reader"), "reader_default.py")


def cards():
    return module(str(Path(SPEC["cards"]) / "cards.py") if SPEC.get("cards") else None, "cards_default.py")


def version():
    """The draft's version (VERSION=vN): every step that names a draft needs it; there is no default (a check once
    measured an older draft because none was given)."""
    v = os.environ.get("VERSION")
    if not v:
        sys.exit("VERSION is not set: run with VERSION=vN")
    return v


SCALE = LOCAL.get("scale", 1)


def grid():
    """The take's columns and rows at this machine's scale, as measured from a take (post.py grid checks them)."""
    g = LOCAL.get("grid", {}).get(str(SCALE))
    if g is None:
        sys.exit(f"no grid measured for scale {SCALE} on this machine (VORGE_LOCAL): run post.py grid on a take and write "
                 "the columns and rows it finds there")
    return tuple(g)


def font(role):
    """The file of a font the look names for a role (mono, mono_bold, pixel), in the series' fonts folder; None when
    there is none (then a tool uses a neutral font the system has, and says which)."""
    name = LOOK.get("fonts", {}).get(role)
    if FONTS and name and (FONTS / name).exists():
        return str(FONTS / name)
    return None


def stretch(scale):
    """How much faster this machine's VHS runs than its tape at this scale (measured here, kept in VORGE_LOCAL)."""
    s = LOCAL.get("stretch", {}).get(str(scale))
    if s is None:
        sys.exit(f"no stretch measured for scale {scale} on this machine (VORGE_LOCAL): record a take, compare its length "
                 "with the tape's, and write it there")
    return s


def installed_families():
    """The font families installed here: fontconfig's list, or on macOS the system's own list. None if neither is
    there (then nothing can be checked)."""
    import shutil
    import subprocess
    if shutil.which("fc-list"):
        out = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout
        return {n.strip().lower() for line in out.splitlines() for n in line.split(",") if n.strip()}
    if sys.platform == "darwin":
        out = subprocess.run(["system_profiler", "SPFontsDataType"], capture_output=True, text=True).stdout
        return {line.split(":", 1)[1].strip().lower() for line in out.splitlines() if line.strip().startswith("Family:")}
    return None


def missing_fonts(picture_only=False):
    """The recording (VHS) and the page (the browser that renders it) find their fonts by name among the installed
    ones, and quietly put another in when the name is not there: every line of the film would move. So the names the
    look gives are checked before anything runs, and a missing one stops it (vorge 2026-12-11). Returns the message to
    stop with, or None."""
    names = {"page.font": LOOK["page"]["font"]}
    if not picture_only:
        names["terminal.font"] = LOOK["terminal"]["font"]
    have = installed_families()
    if have is None:
        return ("cannot check the fonts: neither fc-list nor the system's font list is here; the look wants "
                + ", ".join(f"{k} {v!r}" for k, v in names.items()))
    gone = [f"{k} {v!r}" for k, v in names.items() if v.lower() not in have]
    if gone:
        return "not installed on this machine: " + ", ".join(gone) + " (the look asks for it; nothing was run)"
    print("fonts installed: " + ", ".join(f"{k} {v!r}" for k, v in names.items()))
    return None


if __name__ == "__main__":  # for run.sh
    what = sys.argv[1] if len(sys.argv) > 1 else "env"
    if what == "env":  # eval "$(python3 -I cfg.py)"
        for k, v in {**ENV, "VORGE_FILM_NAME": NAME}.items():
            print(f"{k}={shlex.quote(v)}; export {k}")
    elif what == "guard":  # the user's own files that must not change (film.json guard), hashed
        import hashlib
        for f in F.get("guard", []):
            p = Path(f).expanduser()
            print(f, hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "absent")
    elif what == "narrate":  # the narrator: the series' (spec.narrate), or this machine's
        print(SPEC.get("narrate") or ENV["VORGE_NARRATE"])
    elif what == "fonts":  # cfg.py fonts [--picture]: the fonts the look names, installed on this machine?
        sys.exit(missing_fonts(picture_only="--picture" in sys.argv))
