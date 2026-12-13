"""The text for the YouTube upload, in English and Traditional Chinese: title, then the description (what the film
answers, the things you will know, the chapters, how to install, the honest notes). Not uploaded from here.

The film's own words come from its upload text (film.json upload: title, intro, know, points, install_note, repo_line,
honest); how to install from handoff.json product (install, in groups, and url); the series' line from the look
(upload.family_line, left out when the look has none); the honest notes, when the film has none, from the look too
(upload.honest; with neither, there are none and the step says so). The chapters come from work/timeline.json and their titles from
the cues (title, title_zh), so they are the same as the film's own chapters.

Run from the film's folder: $VORGE_PY -I upload.py    → out/youtube-en.txt, out/youtube-zh-TW.txt
join.py writes them again with the ending as the last chapter (the film that is uploaded has it after); the last of
the two to run is what the files say.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402

CUES = cfg.CUES
TL = json.loads((cfg.WORK / "timeline.json").read_text())
PRODUCT = cfg.PRODUCT
REPO = PRODUCT.get("url", "")

# the words that are this tool's, not the film's
WORDS = {"en": {"chapters": "Chapters", "install": "Install"}, "zh": {"chapters": "章節", "install": "安裝"}}
HEAD = {"en": ("TITLE", "DESCRIPTION"), "zh": ("標題", "說明欄")}  # what to paste where; not part of the text
# the honest notes (what is real, what is made up, that the voice is synthetic) are content, not this tool's: the
# film's own (upload text honest), else the series' (look upload.honest); with neither, none, and a line says so
HONEST = cfg.LOOK["upload"].get("honest", {})

OUTRO = cfg.LOOK["upload"]["outro_chapter"]  # the ending's own chapter (join.py)
FAMILY = cfg.LOOK["upload"].get("family_line", {})


def install(lang):
    """Each install group: its name and platforms, then its lines; a blank line between groups."""
    out = []
    for g in PRODUCT.get("install", []):
        if out:
            out.append("")
        if lang == "zh":
            where = f"（{'、'.join(g['platforms'])}）" if g["platforms"] else ""
            out.append(f"{g.get('name_zh', g['name'])}{where}：")
        else:
            where = f" ({', '.join(g['platforms'])})" if g["platforms"] else ""
            out.append(f"{g['name']}{where}:")
        out += g["lines"]
    return out


def chapters(lang, outro_at=None):
    """outro_at: where the ending starts in the film with it after (join.py); its chapter last."""
    titles = {c["id"]: c["title_zh" if lang == "zh" else "title"] for c in CUES["chapters"]}
    marks = [(0 if n == 0 else int(c["film"]), titles[c["id"]]) for n, c in enumerate(TL["chapters"])]
    if outro_at is not None:
        marks.append((int(outro_at), OUTRO[lang]))
    return [f"{t // 60}:{t % 60:02d} {title}" for t, title in marks]


def main(outro_at=None):
    for lang, name in (("en", "youtube-en.txt"), ("zh", "youtube-zh-TW.txt")):
        T, K = cfg.UPLOAD[lang], WORDS[lang]
        bullet = "• "
        family = [FAMILY[lang].replace("{name}", PRODUCT["name"]), ""] if FAMILY.get(lang) else []
        # the series' lines may name the app ({name}); the film's own are taken as written
        honest = T.get("honest") or [s.replace("{name}", PRODUCT["name"]) for s in HONEST.get(lang, [])]
        lines = [HEAD[lang][0], T["title"], "", HEAD[lang][1], *sum(([p, ""] for p in T["intro"]), []), T["know"],
                 *(bullet + p for p in T["points"]), "", K["chapters"], *chapters(lang, outro_at), "", K["install"],
                 T["install_note"], "", *install(lang), "", T["repo_line"].replace("{url}", REPO), "", *family,
                 *honest]
        while lines and lines[-1] == "":
            lines.pop()
        (cfg.OUT / name).write_text("\n".join(lines) + "\n")
        print(f"out/{name}: title {len(T['title'])} characters"
              + ("" if honest else "; NO HONEST NOTES (neither the upload text nor the look has them)"))


if __name__ == "__main__":
    main()
