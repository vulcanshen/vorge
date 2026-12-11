"""The neutral cards, used when handoff.json gives no spec.cards: plain text on the look's page colours, in the look's
page font, nothing else. They name only what the product (handoff.json product) and the cues give.

main(take, at) writes, as a series' cards do (post.py reads them from work/cards):
  title.png                 the product's name, its tagline, its address and version
  thumb.png                 frame 0 of the film: the take at `at`, dimmed, with the cues' two thumbnail lines; also
                            out/thumbnail.png (1280x720), for the upload
  chapter-<n>-0/1/2.png     for each chapter with a chapter card in the cues: CHAPTER n on the page colour; its title;
                            its sub line (the last two on a clear ground, so the film can bring them in one by one)
  install.png, install.json the install card: the product's install groups that are marked card, each its name, its
                            platforms and its lines; the cues' install_card note above them (if any); the requirements
                            and the address under them. install.json: each part's box (x, y, w, h in the 1920 x 1080
                            frame), named by the group's name in lower case and the note's part, for the cues' card:<part>
Layers (svg and png) go to work/cards/layers. Needs rsvg-convert, magick and ffmpeg.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402

OUT = cfg.WORK / "cards"
LAYERS = OUT / "layers"
CUES = cfg.CUES
P = cfg.PRODUCT
W, H = 1920, 1080
X = 120  # the left margin
C = cfg.LOOK["page"]["colors"]
FONT = cfg.LOOK["page"]["font"]
NAME = P.get("name") or cfg.NAME
ADDRESS = " ".join(x for x in (P.get("url", "").split("://")[-1], P.get("version", "")) if x)


def run(*a):
    subprocess.run([str(x) for x in a], check=True, capture_output=True)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def fit(texts, size, width=W - 2 * X):
    """The biggest size up to size at which the longest of texts fits in width (a mono font: 0.6 em a letter)."""
    longest = max((len(t) for t in texts), default=0)
    return min(size, int(width / (0.6 * longest))) if longest else size


def text(x, y, s, size, fill, bold=False, anchor="start"):
    weight = ' font-weight="bold"' if bold else ""
    return (f'<text xml:space="preserve" x="{x}" y="{y}" font-family="{esc(FONT)}" font-size="{size}"{weight} '
            f'text-anchor="{anchor}" fill="{fill}">{esc(s)}</text>')


def page(body, ground=True):
    bg = f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>' if ground else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{bg}{body}</svg>'


def render(name, svg):
    """svg → work/cards/layers/<name>.svg and .png, and work/cards/<name>.png."""
    f = LAYERS / f"{name}.svg"
    f.write_text(svg, encoding="utf-8")
    run("rsvg-convert", "-w", W, "-h", H, f, "-o", f.with_suffix(".png"))
    shutil.copyfile(f.with_suffix(".png"), OUT / f"{name}.png")
    print(f"work/cards/{name}.png")


def title_card():
    size = fit([NAME], 140)
    body = text(X, 470, NAME, size, C["fg"], bold=True)
    if P.get("tagline"):
        body += text(X, 470 + 90, P["tagline"], fit([P["tagline"]], 48), C["muted"])
    if ADDRESS:
        body += text(X, 470 + 170, ADDRESS, fit([ADDRESS], 34), C["accent"])
    render("title", page(body))


def thumb_card(take, at):
    lines = CUES.get("thumbnail") or [NAME, P.get("tagline", "")]
    shot = LAYERS / "thumb-shot.png"
    run("ffmpeg", "-v", "error", "-y", "-ss", str(at), "-i", take, "-frames:v", "1", "-vf",
        f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", shot)
    size = fit(lines, 110, W - 200)
    y = H / 2 - 10
    body = (f'<rect width="{W}" height="{H}" fill="{C["bg"]}" fill-opacity="0.75"/>'
            + text(W / 2, round(y), lines[0], size, C["fg"], bold=True, anchor="middle")
            + (text(W / 2, round(y + size * 1.2), lines[1], size, C["gold"], bold=True, anchor="middle") if len(lines) > 1 else ""))
    front = LAYERS / "thumb-front.svg"
    front.write_text(page(body, ground=False), encoding="utf-8")
    run("rsvg-convert", "-w", W, "-h", H, front, "-o", front.with_suffix(".png"))
    run("magick", shot, front.with_suffix(".png"), "-composite", OUT / "thumb.png")
    cfg.OUT.mkdir(exist_ok=True)
    run("magick", OUT / "thumb.png", "-resize", "1280x720!", cfg.OUT / "thumbnail.png")
    print("work/cards/thumb.png out/thumbnail.png")


def chapter_card(ch):
    n, title, sub = ch["id"], ch["title"], ch.get("sub", "")
    render(f"chapter-{n}-0", page(text(X, 420, f"CHAPTER {n}", 34, C["accent"])))
    size = fit([title], 80)
    render(f"chapter-{n}-1", page(text(X, 420 + 30 + size, title, size, C["fg"], bold=True), ground=False))
    body = text(X, 420 + 30 + size + 40 + 40, sub, fit([sub], 40), C["muted"]) if sub else ""
    render(f"chapter-{n}-2", page(body, ground=False))


def install_card():
    groups = [g for g in P.get("install", []) if g.get("card")]
    ic = CUES.get("install_card")
    cmd = fit(["$ " + line for g in groups for line in g["lines"]], 34)
    body, parts, y = [text(X, 150, NAME, 72, C["fg"], bold=True)], {}, 150
    if ic:
        y += 70
        body.append(text(X, y, ic["note"], 32, C["muted"]))
        parts[ic["part"]] = [X - 12, y - 32 - 8, len(ic["note"]) * 32 * 0.6 + 24, 32 + 20]
    y += 40
    for g in groups:
        top = y
        y += 40
        body.append(text(X, y, g["name"].upper() + ("   " + ", ".join(g["platforms"]) if g["platforms"] else ""), 30, C["accent"]))
        y += 16
        panel = len(g["lines"]) * (cmd + 16) + 20
        wide = max(len("$ " + line) for line in g["lines"]) * cmd * 0.6 + 40
        body.append(f'<rect x="{X - 20}" y="{y}" width="{wide:.1f}" height="{panel}" rx="8" fill="{C["bg"]}" '
                    f'stroke="{C["accent"]}" stroke-opacity="0.3"/>')
        for line in g["lines"]:
            y += cmd + 16
            body.append(text(X, y - 4, "$ " + line, cmd, C["fg"]))
        y += 20
        parts[g["name"].lower()] = [X - 28, top, wide + 16, y - top + 8]
        y += 16
    if P.get("requirements"):
        y += 50
        body.append(text(X, y, P["requirements"], fit([P["requirements"]], 30), C["muted"]))
    if ADDRESS:
        body.append(text(X, H - 70, ADDRESS, fit([ADDRESS], 30), C["accent"]))
    render("install", page("".join(body)))
    (OUT / "install.json").write_text(json.dumps({k: [round(v, 1) for v in r] for k, r in parts.items()}, indent=1))


def main(take, at):
    """take: the take's mp4; at: a time in it with a full screen (a float)."""
    LAYERS.mkdir(parents=True, exist_ok=True)
    print(f"neutral cards (no spec.cards), in the look's page font {FONT!r}")
    title_card()
    thumb_card(take, at)
    carded = {c["chapter"] for c in CUES["cues"] if c.get("card") == "chapter"}  # the chapters with a chapter card
    for ch in CUES["chapters"]:
        if ch["id"] in carded:
            chapter_card(ch)
    install_card()
