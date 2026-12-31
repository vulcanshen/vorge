"""錄影上面疊的東西:鏡頭、游標、點擊圈、框與打燈。全部由一個格數算出來(draw(F)),沒有各自的動畫時鐘。

用在產生頁面的程式裡:
    import overlay
    s = overlay.Shot("s1", track, video="assets/s1.mp4", width=1840, start=0)   # track 是 resample.py 寫的那份
    s.look(frame, zoom, x, y)                 # 鏡頭在這一格要到位(x、y 是頁面的像素;不給就是正中間)
    s.outline(a, b, s.box("saved"))           # 從第 a 格到第 b 格框住一塊並把周圍調暗;spot=False 只框不暗
    s.together(a, b, [box1, box2], [line])    # 幾樣屬於同一件事的東西一起框、一起亮(共用一層調暗),線沿著頁面上的圖描
    s.cover(a, b, box, "已輸入")              # 從第 a 格到第 b 格用一塊不透明的牌子蓋住一塊(打密碼的欄位):不淡入淡出,整段蓋著
    html = s.html()                           # 放進你的版面裡一個 overflow:hidden、寬 width 的容器
    頁面上:<style>overlay.CSS</style>,<script>overlay.JS</script>,
           然後 const draw = VorgeOverlay(overlay.data([s, ...]));每一格呼叫 draw(F)。
格數都是整支片的格數(start 是這一段從第幾格開始)。顏色用 CSS 變數 --accent。
時間(格,30 fps):鏡頭到位前 22 格開始移;框 16 格畫完、最後 6 格淡出;打燈 8 格淡入淡出;
點擊圈 18 格內從 0.3 倍放大到 1.6 倍並淡出;游標在點擊前 3 格到後 7 格縮小 22%,並抵銷鏡頭的放大。
"""
import json
import math

CSS = """
.vo-cam { position: absolute; left: 0; top: 0; transform-origin: 0 0; }
.vo-cam video { position: absolute; left: 0; top: 0; display: block; }
.vo-over { position: absolute; left: 0; top: 0; width: 100%; height: 100%; }
.vo-ol { position: absolute; opacity: 0; overflow: visible; }
.vo-ol rect { fill: none; stroke: var(--accent, #2f5fe0); stroke-width: 5; stroke-dasharray: 1; stroke-dashoffset: 1; stroke-linecap: round; }
.vo-spot { position: absolute; border-radius: 12px; box-shadow: 0 0 0 4000px rgba(12, 17, 30, 0.55); opacity: 0; }
.vo-hl { position: absolute; left: 0; top: 0; opacity: 0; overflow: visible; }
.vo-hl .vo-draw { stroke: var(--accent, #2f5fe0); fill: none; stroke-dasharray: 1; stroke-dashoffset: 1; stroke-linecap: round; }
.vo-cover { position: absolute; display: none; align-items: center; padding-left: 14px; box-sizing: border-box; border-radius: 6px; background: #2a2f3a; color: #9aa3b2; font: 500 20px sans-serif; }
.vo-rp { position: absolute; width: 80px; height: 80px; border-radius: 50%; border: 5px solid var(--accent, #2f5fe0); opacity: 0; }
.vo-cur { position: absolute; left: 0; top: 0; transform-origin: 0 0; }
.vo-cur svg { position: absolute; left: -6px; top: -3px; filter: drop-shadow(0 3px 5px rgba(0, 0, 0, 0.35)); }
"""

JS = """
function VorgeOverlay(DATA) {
  const $ = (id) => document.getElementById(id);
  const clamp = (v, a, b) => Math.max(a === undefined ? 0 : a, Math.min(b === undefined ? 1 : b, v));
  const ease = (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);   // power3.inOut
  const out = (u) => 1 - (1 - u) * (1 - u);                                           // power2.out
  function camAt(keys, f) {
    let i = -1;
    for (let k = 0; k < keys.length; k++) { if (keys[k][0] <= f) i = k; else break; }
    if (i < 0) return keys[0];
    const a = keys[i], b = keys[i + 1];
    if (!b) return a;
    const u = ease(clamp((f - (b[0] - 22)) / 22));
    return [0, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u, a[3] + (b[3] - a[3]) * u];
  }
  // 回傳這一格的倍速(0 = 原速),給版面顯示「快轉」用
  return function draw(F) {
    let speed = 0;
    for (const d of DATA) {
      const f = F - d.from;
      if (f < 0 || f >= d.dur) continue;
      const c = camAt(d.cam, F), z = c[1];
      const tx = clamp(d.w / 2 - c[2] * z, d.w - d.w * z, 0), ty = clamp(d.h / 2 - c[3] * z, d.h - d.h * z, 0);
      $(d.id + "-cam").style.transform = "translate(" + tx.toFixed(2) + "px," + ty.toFixed(2) + "px) scale(" + z.toFixed(4) + ")";
      speed = d.speed[f] || 0;
      const p = d.cursor[f];
      let press = 0;
      for (const r of d.rp) { const q = F - r[1]; if (q >= -3 && q <= 7) press = Math.max(press, 1 - Math.abs(q - 1) / 6); }
      $(d.id + "-cur").style.transform = "translate(" + p[0] + "px," + p[1] + "px) scale(" + ((1.15 / z) * (1 - 0.22 * press)).toFixed(4) + ")";
      for (const [id, a, b, s, sb] of d.ol) {
        const el = $(id);
        // 舊格式一項只有 4 個值(沒有調暗結束的格),當作調暗跟框一起在 b 結束;不補的話透明度變成 NaN,調暗整個不見
        if (s) $(id + "s").style.opacity = clamp((F - a) / 8) * clamp(((sb === undefined ? b : sb) - F) / 8);
        if (F < a || F > b) { el.style.opacity = 0; continue; }
        el.style.opacity = clamp((b - F) / 6);
        el.firstChild.style.strokeDashoffset = 1 - ease(clamp((F - a) / 16));
      }
      for (const [id, a, b] of d.cv) $(id).style.display = F >= a && F <= b ? "flex" : "none";
      for (const [id, a] of d.rp) {
        const el = $(id), u = (F - a) / 18;
        if (u < 0 || u > 1) { el.style.opacity = 0; continue; }
        el.style.opacity = 0.9 * (1 - u);
        el.style.transform = "scale(" + (0.3 + 1.3 * out(u)) + ")";
      }
    }
    return speed;
  };
}
"""

CURSOR = ('<svg width="34" height="44" viewBox="0 0 20 26"><path d="M2 1 L2 21 L7 16.5 L10.5 24.5 L13.5 23.2 L10 15.3 L17 15.3 Z" '
          'fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>')


CAM_LEAD = 22   # 鏡頭在關鍵格之前幾格開始移(跟 JS 裡的一樣)
EDGE = 4        # 框離畫面邊緣至少幾點


class Shot:
    def __init__(self, sid, track, video, width, start=0, attrs=""):
        """track:resample.py 寫的那份(dict);width:這段錄影在版面上的寬;attrs:加在 <video> 上的屬性(合成工具要的)。"""
        self.id, self.t, self.video, self.start, self.attrs = sid, track, video, start, attrs
        self.k = width / track["view"]["width"]
        self.w, self.h = width, track["view"]["height"] * self.k
        self.cam, self.ol, self.cv, self.ov_back, self.ov = [], [], [], [], []
        self.rp = [[f"{sid}-rp{n}", start + f] for n, (f, _, _) in enumerate(track["clicks"])]
        for (rid, _), (_, x, y) in zip(self.rp, track["clicks"]):
            self.ov.append(f'<div id="{rid}" class="vo-rp" style="left:{x * self.k - 40:.1f}px;top:{y * self.k - 40:.1f}px"></div>')

    def mark(self, name, nth=0):
        """這個標記在整支片的第幾格。"""
        return self.start + [m for m in self.t["marks"] if m["name"] == name][nth]["frame"]

    def box(self, name, nth=0):
        """這個標記記下的那一塊,頁面的像素 (x, y, w, h)。"""
        b = [m for m in self.t["marks"] if m["name"] == name and "box" in m][nth]["box"]
        return b["x"], b["y"], b["w"], b["h"]

    def look(self, frame, zoom=1.0, x=None, y=None):
        v = self.t["view"]
        self.cam.append([frame, zoom, (v["width"] / 2 if x is None else x) * self.k, (v["height"] / 2 if y is None else y) * self.k])

    def outline(self, a, b, box, pad=8, spot=True, spot_to=None):
        """spot_to:調暗在第幾格結束(預設跟框一樣是 b)。兩個框會同時在畫面上時,前一個的 spot_to 設成後一個開始畫後 8 格:
        每個框的調暗是各自一層,同時亮著會互相壓暗對方框裡的東西。"""
        oid = f"{self.id}-ol{len(self.ol)}"
        x, y, w, h = (v * self.k for v in box)
        x, y, w, h = x - pad, y - pad, w + pad * 2, h + pad * 2
        # 框不能超出這段錄影的畫面:超出的那一邊收進來(線壓在元素的邊上),不然合成出來缺一邊
        x0, y0, x1, y1 = max(EDGE, x), max(EDGE, y), min(self.w - EDGE, x + w), min(self.h - EDGE, y + h)
        x, y, w, h = x0, y0, x1 - x0, y1 - y0
        self.ol_box = getattr(self, "ol_box", []) + [(a, b, x, y, w, h)]
        if spot:
            self.ov_back.append(f'<div id="{oid}s" class="vo-spot" style="left:{x:.1f}px;top:{y:.1f}px;width:{w:.1f}px;height:{h:.1f}px"></div>')
        self.ov.append(f'<svg id="{oid}" class="vo-ol" style="left:{x:.1f}px;top:{y:.1f}px" width="{w:.1f}" height="{h:.1f}">'
                       f'<rect x="3" y="3" width="{w - 6:.1f}" height="{h - 6:.1f}" rx="10" pathLength="1"/></svg>')
        self.ol.append([oid, a, b, 1 if spot else 0, b if spot_to is None else spot_to])

    def together(self, a, b, boxes=(), lines=(), pad=8):
        """幾樣屬於同一件事的東西從第 a 格到第 b 格一起標(設定檔的一段、圖上它設定的那一塊、整條線):
        共用一層調暗、每樣各挖一個洞,框和線同時畫出來。outline() 每個框各一層調暗,兩個同時亮會互相壓暗。
        boxes:頁面像素 (x, y, w, h),例如 s.box("route")。
        lines:頁面上一張 SVG 圖裡的線,每條一個 dict,座標用那張 SVG 自己的單位(錄的時候在頁面上讀,記進紀錄):
            "d":這條線的每一段 path 的 d;"matrix":那張 SVG 的 getScreenCTM() [a, b, c, d, e, f];
            "arrow":箭頭的 d(可省);"gaps":[[cx, cy, r], …] 線上蓋著的小圖示,畫出來的線在那裡斷開(可省)。
        鏡頭的檢查(problems)只算 boxes 的範圍,線有沒有在鏡頭裡要看抽格。見 elements/several-things-lit-together-one-dim.md。"""
        oid, k = f"{self.id}-ol{len(self.ol)}", self.k
        holes, marks, gaps, xs, ys = [], [], [], [], []
        for box in boxes:
            x, y, w, h = (v * k for v in box)
            x, y, w, h = x - pad, y - pad, w + pad * 2, h + pad * 2
            x0, y0, x1, y1 = max(EDGE, x), max(EDGE, y), min(self.w - EDGE, x + w), min(self.h - EDGE, y + h)
            x, y, w, h = x0, y0, x1 - x0, y1 - y0
            xs += [x, x + w]
            ys += [y, y + h]
            holes.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="10"/>')
            marks.append(f'<rect x="{x + 2.5:.1f}" y="{y + 2.5:.1f}" width="{w - 5:.1f}" height="{h - 5:.1f}" rx="9" '
                         f'stroke-width="5" pathLength="1"/>')
        for ln in lines:
            m = ln["matrix"]
            z = k * math.hypot(m[0], m[1])   # 這張 SVG 的一個單位,在版面上是幾點
            move = f'transform="scale({k:g}) matrix({" ".join(f"{v:g}" for v in m)})"'

            def path(width):
                return "".join(f'<path d="{d}" stroke-width="{width / z:.2f}" pathLength="1"/>' for d in ln["d"])
            rings = "".join(f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}"/>' for cx, cy, r in ln.get("gaps", ()))
            arrow = ln.get("arrow")
            holes.append(f'<g {move}><g fill="none" stroke="#000">{path(16)}</g>{rings}'
                         + (f'<path d="{arrow}" fill="#000" stroke="#000" stroke-width="{6 / z:.2f}"/>' if arrow else "")
                         + "</g>")
            marks.append(f'<g {move}>{path(6)}'
                         + (f'<path d="{arrow}" style="fill: var(--accent, #2f5fe0); stroke: none"/>' if arrow else "")
                         + "</g>")
            if rings:
                gaps.append(f"<g {move}>{rings}</g>")
        size = f'width="{self.w:.1f}" height="{self.h:.1f}"'
        area = f'maskUnits="userSpaceOnUse" x="0" y="0" {size}'
        full = f'<rect {size} fill='
        self.ov_back.append(f'<svg id="{oid}s" class="vo-hl" {size}><mask id="{oid}m" {area}>{full}"#fff"/>{"".join(holes)}</mask>'
                            f'{full}"rgba(12, 17, 30, 0.55)" mask="url(#{oid}m)"/></svg>')
        # 第一個子元素是要描的那一組:JS 對它設 strokeDashoffset(跟 outline 的框一樣 16 格畫完)
        self.ov.append(f'<svg id="{oid}" class="vo-hl" {size}><g class="vo-draw" mask="url(#{oid}g)">{"".join(marks)}</g>'
                       f'<mask id="{oid}g" {area}>{full}"#fff"/>{"".join(gaps)}</mask></svg>')
        self.ol.append([oid, a, b, 1, b])
        if xs:
            self.ol_box = getattr(self, "ol_box", []) + [(a, b, min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))]

    def secrets(self):
        """錄的時候用 type(字, {secret: true}) 打的每一段:(開始的格, 下一個標記的格)。蓋哪一塊要自己給(那個欄位的框)。"""
        ms = sorted(self.t["marks"], key=lambda m: m["frame"])
        return [(self.start + m["frame"], self.start + next((n["frame"] for n in ms if n["frame"] > m["frame"]), self.t["frames"]))
                for m in ms if m["name"] == "typing-secret"]

    def cover(self, a, b, box, label=""):
        cid = f"{self.id}-cv{len(self.cv)}"
        x, y, w, h = (v * self.k for v in box)
        self.ov.append(f'<div id="{cid}" class="vo-cover" style="left:{x:.1f}px;top:{y:.1f}px;width:{w:.1f}px;height:{h:.1f}px">{label}</div>')
        self.cv.append([cid, a, b])

    def html(self):
        return (f'<div id="{self.id}-cam" class="vo-cam" style="width:{self.w:.1f}px;height:{self.h:.1f}px">'
                f'<video id="{self.id}-v" muted playsinline src="{self.video}" style="width:{self.w:.1f}px;height:{self.h:.1f}px" {self.attrs}></video>'
                f'<div class="vo-over">{"".join(self.ov_back)}{"".join(self.ov)}<div id="{self.id}-cur" class="vo-cur">{CURSOR}</div></div></div>')

    def problems(self):
        """框與鏡頭的硬規則(見 elements/box-around-the-words.md 的定義)。回傳違反的清單;空的才算過。"""
        cam, out = sorted(self.cam) or [[self.start, 1.0, self.w / 2, self.h / 2]], []
        moves = [(k[0] - CAM_LEAD, k[0]) for j, k in zip(cam, cam[1:]) if j[1:] != k[1:]]
        for a, b, x, y, w, h in getattr(self, "ol_box", []):
            for m0, m1 in moves:
                if a < m1 and b > m0:
                    out.append(f"{self.id}:第 {a}–{b} 格的框跟鏡頭移動(第 {m0}–{m1} 格)重疊。框要在鏡頭到位後才出現、鏡頭開始移之前收完")
            c = [k for k in cam if k[0] <= a] or cam[:1]
            z, cx, cy = c[-1][1:]
            tx = min(0, max(self.w - self.w * z, self.w / 2 - cx * z)); ty = min(0, max(self.h - self.h * z, self.h / 2 - cy * z))
            vx0, vy0, vx1, vy1 = -tx / z, -ty / z, (self.w - tx) / z, (self.h - ty) / z   # 鏡頭這時看得到的範圍
            if x < vx0 or y < vy0 or x + w > vx1 or y + h > vy1:
                out.append(f"{self.id}:第 {a}–{b} 格的框有一部分在鏡頭外(推近 {z} 倍)。鏡頭拉遠一點或移到框的中間")
            if b - a < 30:
                out.append(f"{self.id}:第 {a}–{b} 格的框只停 {b - a} 格,不到 1 秒,讀不到")
        return out

    def data(self):
        bad = self.problems()
        if bad:
            raise SystemExit("框與鏡頭不合規則:\n  " + "\n  ".join(bad))
        cam = sorted(self.cam) or [[self.start, 1.0, self.w / 2, self.h / 2]]
        return {"id": self.id, "from": self.start, "dur": self.t["frames"], "w": self.w, "h": self.h, "cam": cam, "ol": self.ol, "rp": self.rp, "cv": self.cv,
                "cursor": [[round(x * self.k, 1), round(y * self.k, 1)] for x, y in self.t["cursor"]], "speed": self.t["speed"]}


def data(shots):
    return json.dumps([s.data() for s in shots], separators=(",", ":"))
