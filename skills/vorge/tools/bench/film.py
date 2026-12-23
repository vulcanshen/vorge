"""測試片的頁面:段名卡、瀏覽器錄影(照時間表推近、框、調暗)、終端機、機制動畫、回顧卡、字幕,排成一支片。

usage: python3 -I film.py <工作資料夾> <旁白資料夾> [--theme theme.json]

工作資料夾要先有(bench.py 前面幾步做的):
  timetable.json         ../schedule/schedule.py 排的瀏覽器那一串
  track.json、hf/media/b.mp4   ../screen-film/resample.py 照時間表做的
  rec-term/              ../record/tape.py 與 VHS 錄的終端機(take.mp4、log.json)
旁白資料夾:narration.json、picks.json、takes/、spoken.json(../spoken/spoken.py 寫的)。

寫:hf/index.html(加上 gsap.min.js、mechanism.js、終端機每場一段 media/t*.mp4)、
    voice-plan.json(給 ../screen-film/mix.py)、chapters.txt、subs.srt、scenes.json(每場起訖格,分場算畫面用)。
旁白一句一場;場長 = 旁白開口前 LEAD 秒 + 一句 + TAIL 秒,錄影比它長就照錄影。
"""
import glob
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "schedule"))
sys.path.insert(0, str(HERE.parent / "screen-film"))
sys.path.insert(0, str(HERE.parent / "mechanism"))
import mechanism  # noqa: E402
import overlay  # noqa: E402
from schedule import FPS, LEAD, TAIL, Line  # noqa: E402

W, H, BAR, SUB = 1920, 1080, 92, 92
STAGE = H - BAR - SUB
CARD_LEAD = 0.6


def fr(sec):
    return int(round(sec * FPS))


def gsap_path():
    p = os.environ.get("VORGE_GSAP")
    if p:
        return p
    found = sorted(glob.glob(os.path.expanduser("~/.vorge/tools/hyperframes/node_modules/hyperframes/dist/vendor/npm/gsap@*/dist/gsap.min.js")))
    if not found:
        sys.exit("找不到 gsap.min.js:設 VORGE_GSAP,或先裝好 hyperframes")
    return found[-1]


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    work, narr = Path(argv[1]).resolve(), Path(argv[2]).resolve()
    theme_p = Path(argv[argv.index("--theme") + 1]) if "--theme" in argv else HERE.parent.parent / "themes" / "neutral.json"
    theme = json.loads(theme_p.read_text())
    C = theme["colors"]
    q = lambda fs: ", ".join(f'"{f}"' if " " in f else f for f in fs)
    sans, mono = q(theme["fonts"]), q(theme["mono"])
    hf = work / "hf"
    (hf / "media").mkdir(parents=True, exist_ok=True)

    content = json.loads((HERE / "content.json").read_text())
    texts = {s["id"]: s for s in json.loads((narr / "narration.json").read_text())["scenes"]}
    spoken = json.loads((narr / "spoken.json").read_text())
    lines = {}
    for sid, s in texts.items():
        sp = spoken[sid]
        lines[sid] = Line(sid, s["text"], sp["dur"], sp["at"] if sp.get("matched", 1) >= 0.6 else None)
    shots = [dict(sh, chapter=k) for k, ch in enumerate(content["chapters"]) for sh in ch["shots"]]
    names = [ch["name"] for ch in content["chapters"]]

    tt = json.loads((work / "timetable.json").read_text())
    run = tt["runs"][0]
    rows = {r["id"]: r for r in run["scenes"]}
    tlog = json.loads((work / "rec-term" / "log.json").read_text())
    tsteps = {s["key"]: s for s in tlog["steps"]}

    # 每一場的起訖與旁白開口的時間(秒是整支片的秒)
    F, scenes, b_off = 0, [], None
    for sh in shots:
        sid, kind, ln = sh["id"], sh["kind"], lines[sh["id"]]
        if kind == "browser":
            if b_off is None:
                b_off = F
                F = b_off + run["to"]
            r = rows[sid]
            scenes.append(dict(sh, start=b_off + r["from"], end=b_off + r["to"], voice=round(b_off / FPS + r["voice_at"], 3)))
            continue
        lead = CARD_LEAD if kind in ("card", "recap") else LEAD
        voice = F / FPS + lead
        end = F + fr(lead + ln.dur + TAIL)
        sc = dict(sh, start=F, voice=round(voice, 3))
        if kind == "terminal":
            st = tsteps[sid]
            seg = st["until"] - st["typeFrom"]
            end = max(end, F + fr(seg))
            sc.update(seg_from=st["typeFrom"], seg=seg)
        sc["end"] = end
        scenes.append(sc)
        F = end
    total = F
    by_id = {s["id"]: s for s in scenes}

    # 機制動畫:對詞放好每一步,動畫演不完就把最後一場拉長
    spec = json.loads((HERE / "mech.json").read_text())
    mech = [s for s in scenes if s["kind"] == "mechanism"]
    m0 = mech[0]["start"]
    mechanism.place(spec, lambda shot, word: by_id[shot]["voice"] + lines[shot].word_at(word), m0)
    rows_m, errs, _ = mechanism.check(spec)
    if errs:
        sys.exit("機制動畫的規格有錯:\n  " + "\n  ".join(errs))
    last = max(r["to"] for r in rows_m)
    if m0 + last + 8 > mech[-1]["end"]:
        grow = m0 + last + 8 - mech[-1]["end"]
        k = scenes.index(mech[-1])
        for s in scenes[k:]:
            if s is not mech[-1]:
                s["start"] += grow
                s["voice"] = round(s["voice"] + grow / FPS, 3)
            s["end"] += grow
        total += grow

    # 終端機:每場剪一段,不夠長就停在最後一格
    for s in scenes:
        if s["kind"] != "terminal":
            continue
        n = s["end"] - s["start"]
        pad = max(0, n / FPS - s["seg"])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s['seg_from']:.3f}", "-i", str(work / "rec-term" / "take.mp4"),
                        "-t", f"{s['seg']:.3f}", "-vf", f"fps={FPS},tpad=stop_mode=clone:stop_duration={pad:.3f}",
                        "-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(hf / "media" / f"{s['id']}.mp4")], check=True)

    # 瀏覽器:鏡頭與框照時間表
    track = json.loads((work / "track.json").read_text())
    shot = overlay.Shot("b", track, video="media/b.mp4", width=W, start=b_off,
                        attrs=f'class="clip" data-start="{b_off / FPS:.4f}" data-duration="{run["to"] / FPS:.4f}" data-media-start="0"')
    groups = run["groups"]
    if groups:
        first = b_off + groups[0]["at"]
        shot.look(b_off, 1.0)
        shot.look(max(b_off + overlay.CAM_LEAD, first - 2), 1.3, 620, 230)
    for g in groups:
        box = shot.box(g["names"][0])
        shot.outline(b_off + g["at"], b_off + g["to"], box, spot=g["spot"],
                     spot_to=(b_off + g["spot_to"]) if g.get("spot_to") else None)

    # 字幕、章節、旁白的位置
    subs, plan, chapters, seen = [], [], [], set()
    picks = json.loads((narr / "picks.json").read_text())
    for s in scenes:
        ln = lines[s["id"]]
        a, b = s["voice"], min(s["voice"] + ln.dur + 0.3, s["end"] / FPS)
        subs.append([fr(a), fr(b), texts[s["id"]].get("display", ln.text)])
        plan.append([s["voice"], str(narr / "takes" / spoken[s["id"]]["wav"]) if spoken[s["id"]].get("wav") else str(narr / "takes" / f"{s['id']}-{picks[s['id']]}.wav")])
        if s["chapter"] not in seen:
            seen.add(s["chapter"])
            chapters.append(f"{s['start'] / FPS:.3f} {names[s['chapter']]}")
    (work / "voice-plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    (work / "chapters.txt").write_text("\n".join(chapters) + "\n")
    srt = []
    for n, (a, b, t) in enumerate(subs, 1):
        ts = lambda f: f"{f // FPS // 3600:02d}:{f // FPS // 60 % 60:02d}:{f // FPS % 60:02d},{round(f % FPS * 1000 / FPS):03d}"
        srt.append(f"{n}\n{ts(a)} --> {ts(b)}\n{t}\n")
    (work / "subs.srt").write_text("\n".join(srt))
    (work / "scenes.json").write_text(json.dumps([{"id": s["id"], "kind": s["kind"], "from": s["start"], "to": s["end"]} for s in scenes], indent=1))

    recap = next(s for s in scenes if s["kind"] == "recap")
    recap_at = [fr(recap["voice"] + lines[recap["id"]].word_at(w)) - 9 for w in recap["items"]]
    card = next(s for s in scenes if s["kind"] == "card")
    look = {"card": C["card"], "border": C["border"], "ink": C["ink"], "dim": C["dim"], "accent": C["accent"],
            "warn": C["warn"], "done": C["done_border"], "sans": sans, "mono": mono}
    term_html = "".join(f'<video id="v-{s["id"]}" class="clip term" muted playsinline src="media/{s["id"]}.mp4" '
                        f'data-start="{s["start"] / FPS:.4f}" data-duration="{(s["end"] - s["start"]) / FPS:.4f}" data-media-start="0"></video>'
                        for s in scenes if s["kind"] == "terminal")
    items_html = "".join(f'<div class="item" id="it{k}"><span>{k + 1}</span>{w}</div>' for k, w in enumerate(recap["items"]))
    ranges = [[s["kind"], s["start"], s["end"], s["chapter"], s["id"]] for s in scenes]
    page = f"""<!doctype html><html><head><meta charset="utf-8"><style>
body {{ margin: 0; background: {C['bg']}; }}
#root {{ position: relative; width: {W}px; height: {H}px; overflow: hidden; background: {C['bg']}; font-family: {sans}; color: {C['ink']}; --accent: {C['accent']}; }}
.top {{ position: absolute; left: 0; top: 0; width: {W}px; height: {BAR}px; display: flex; align-items: center; padding-left: 40px; box-sizing: border-box; gap: 18px; }}
.pill {{ background: {C['now_bg']}; color: {C['now_text']}; font-size: 28px; font-weight: 600; padding: 8px 22px; border-radius: 999px; }}
.step {{ color: {C['dim']}; font-size: 26px; }}
.stage {{ position: absolute; left: 0; top: {BAR}px; width: {W}px; height: {STAGE}px; overflow: hidden; }}
.layer {{ position: absolute; left: 0; top: 0; width: {W}px; height: {STAGE}px; display: none; }}
.term {{ position: absolute; left: 0; top: 0; width: {W}px; height: {STAGE}px; display: none; }}
.sub {{ position: absolute; left: 0; bottom: 0; width: {W}px; height: {SUB}px; display: flex; align-items: center; justify-content: center;
        color: {C['title']}; font-size: {theme['sizes']['subtitle']}px; }}
.full {{ position: absolute; inset: 0; display: none; flex-direction: column; align-items: center; justify-content: center; }}
.cap {{ font-size: {theme['sizes']['capsule']}px; color: {C['before_text']}; background: {C['before_bg']}; padding: 8px 24px; border-radius: 999px; }}
.big {{ font-size: {theme['sizes']['section_name']}px; font-weight: 600; color: {C['title']}; margin-top: 28px; }}
.items {{ margin-top: 48px; display: flex; flex-direction: column; gap: 26px; }}
.item {{ font-size: {theme['sizes']['item']}px; color: {C['ink']}; display: flex; align-items: center; gap: 22px; opacity: 0; }}
.item span {{ width: 52px; height: 52px; border-radius: 50%; background: {C['accent']}; color: {C['now_text']}; display: flex; align-items: center; justify-content: center; font-weight: 600; }}
{overlay.CSS}</style></head><body>
<div id="root" data-composition-id="root" data-width="{W}" data-height="{H}" data-start="0" data-duration="{total / FPS:.4f}" data-fps="{FPS}">
<div class="top" id="top"><span class="pill" id="pill"></span><span class="step" id="step"></span></div>
<div class="stage">
  <div class="layer" id="L-browser">{shot.html()}</div>
  {term_html}
  <canvas class="layer" id="L-mechanism" width="{W}" height="{STAGE}"></canvas>
</div>
<div class="full" id="L-card"><div class="cap">第一段</div><div class="big">{names[card['chapter']]}</div></div>
<div class="full" id="L-recap"><div class="big">{names[recap['chapter']]}</div><div class="items">{items_html}</div></div>
<div class="sub" id="sub"></div>
</div>
<script src="gsap.min.js"></script><script src="mechanism.js"></script><script>{overlay.JS}
const draw = VorgeOverlay({overlay.data([shot])});
const RANGES = {json.dumps(ranges)}, SUBS = {json.dumps(subs, ensure_ascii=False)}, NAMES = {json.dumps(names, ensure_ascii=False)};
const SPEC = {json.dumps(spec, ensure_ascii=False)}, LOOK = {json.dumps(look)}, M0 = {m0}, REC = {json.dumps(recap_at)};
const RECT = {{ x: 48, y: 40, w: {W - 96}, h: {STAGE - 80} }}, D = {total};
const g = document.getElementById("L-mechanism").getContext("2d");
const $ = (id) => document.getElementById(id);
function frame(F) {{
  const r = RANGES.find((x) => F >= x[1] && F < x[2]) || RANGES[RANGES.length - 1];
  const kind = r[0];
  for (const k of ["browser", "mechanism"]) $("L-" + k).style.display = kind === k ? "block" : "none";
  for (const k of ["card", "recap"]) $("L-" + k).style.display = kind === k ? "flex" : "none";
  for (const x of RANGES) if (x[0] === "terminal") $("v-" + x[4]).style.display = x === r ? "block" : "none";
  $("top").style.visibility = kind === "card" || kind === "recap" ? "hidden" : "visible";
  $("pill").textContent = NAMES[r[3]];
  $("step").textContent = (r[3] + 1) + " / " + (NAMES.length - 1);
  if (kind === "browser") draw(F);
  if (kind === "mechanism") {{ g.clearRect(0, 0, {W}, {STAGE}); Mech.draw(g, SPEC, F - M0, RECT, LOOK); }}
  if (kind === "card") $("L-card").style.opacity = Math.min(1, (F - r[1]) / 10);
  REC.forEach((a, k) => {{ $("it" + k).style.opacity = Math.max(0, Math.min(1, (F - a) / 8)); }});
  const s = SUBS.find((x) => F >= x[0] && F < x[1]);
  $("sub").textContent = s ? s[2] : "";
}}
const clockT = {{ t: 0 }};
const tl = gsap.timeline({{ paused: true }});
tl.to(clockT, {{ t: D / {FPS}, duration: D / {FPS}, ease: "none", onUpdate: () => frame(Math.min(D - 1, Math.round(clockT.t * {FPS}))) }}, 0);
window.__timelines = {{ root: tl }}; frame(0);
</script></body></html>"""
    (hf / "index.html").write_text(page)
    for src, dst in ((gsap_path(), "gsap.min.js"), (HERE.parent / "mechanism" / "mechanism.js", "mechanism.js")):
        (hf / dst).write_bytes(Path(src).read_bytes())
    print(f"頁面:{len(scenes)} 場,{total} 格({total / FPS:.1f} 秒,原速)")
    for s in scenes:
        print(f"  {s['id']:4} {s['kind']:10} {s['start'] / FPS:6.2f}～{s['end'] / FPS:6.2f}  旁白 {s['voice']:6.2f} 起 {lines[s['id']].dur:5.2f} 秒")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
