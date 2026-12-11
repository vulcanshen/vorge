"""錄影上面疊的東西:鏡頭、游標、點擊圈、框與打燈。全部由一個格數算出來(draw(F)),沒有各自的動畫時鐘。

用在產生頁面的程式裡:
    import overlay
    s = overlay.Shot("s1", track, video="assets/s1.mp4", width=1840, start=0)   # track 是 resample.py 寫的那份
    s.look(frame, zoom, x, y)                 # 鏡頭在這一格要到位(x、y 是頁面的像素;不給就是正中間)
    s.outline(a, b, s.box("saved"))           # 從第 a 格到第 b 格框住一塊並把周圍調暗;spot=False 只框不暗
    html = s.html()                           # 放進你的版面裡一個 overflow:hidden、寬 width 的容器
    頁面上:<style>overlay.CSS</style>,<script>overlay.JS</script>,
           然後 const draw = VorgeOverlay(overlay.data([s, ...]));每一格呼叫 draw(F)。
格數都是整支片的格數(start 是這一段從第幾格開始)。顏色用 CSS 變數 --accent。
時間(格,30 fps):鏡頭到位前 22 格開始移;框 16 格畫完、最後 6 格淡出;打燈 8 格淡入淡出;
點擊圈 18 格內從 0.3 倍放大到 1.6 倍並淡出;游標在點擊前 3 格到後 7 格縮小 22%,並抵銷鏡頭的放大。
"""
import json

CSS = """
.vo-cam { position: absolute; left: 0; top: 0; transform-origin: 0 0; }
.vo-cam video { position: absolute; left: 0; top: 0; display: block; }
.vo-over { position: absolute; left: 0; top: 0; width: 100%; height: 100%; }
.vo-ol { position: absolute; opacity: 0; overflow: visible; }
.vo-ol rect { fill: none; stroke: var(--accent, #2f5fe0); stroke-width: 5; stroke-dasharray: 1; stroke-dashoffset: 1; stroke-linecap: round; }
.vo-spot { position: absolute; border-radius: 12px; box-shadow: 0 0 0 4000px rgba(12, 17, 30, 0.55); opacity: 0; }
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
      for (const [id, a, b, s] of d.ol) {
        const el = $(id);
        if (s) $(id + "s").style.opacity = clamp((F - a) / 8) * clamp((b - F) / 8);
        if (F < a || F > b) { el.style.opacity = 0; continue; }
        el.style.opacity = clamp((b - F) / 6);
        el.firstChild.style.strokeDashoffset = 1 - ease(clamp((F - a) / 16));
      }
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


class Shot:
    def __init__(self, sid, track, video, width, start=0, attrs=""):
        """track:resample.py 寫的那份(dict);width:這段錄影在版面上的寬;attrs:加在 <video> 上的屬性(合成工具要的)。"""
        self.id, self.t, self.video, self.start, self.attrs = sid, track, video, start, attrs
        self.k = width / track["view"]["width"]
        self.w, self.h = width, track["view"]["height"] * self.k
        self.cam, self.ol, self.ov_back, self.ov = [], [], [], []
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

    def outline(self, a, b, box, pad=8, spot=True):
        oid = f"{self.id}-ol{len(self.ol)}"
        x, y, w, h = (v * self.k for v in box)
        x, y, w, h = x - pad, y - pad, w + pad * 2, h + pad * 2
        if spot:
            self.ov_back.append(f'<div id="{oid}s" class="vo-spot" style="left:{x:.1f}px;top:{y:.1f}px;width:{w:.1f}px;height:{h:.1f}px"></div>')
        self.ov.append(f'<svg id="{oid}" class="vo-ol" style="left:{x:.1f}px;top:{y:.1f}px" width="{w:.1f}" height="{h:.1f}">'
                       f'<rect x="3" y="3" width="{w - 6:.1f}" height="{h - 6:.1f}" rx="10" pathLength="1"/></svg>')
        self.ol.append([oid, a, b, 1 if spot else 0])

    def html(self):
        return (f'<div id="{self.id}-cam" class="vo-cam" style="width:{self.w:.1f}px;height:{self.h:.1f}px">'
                f'<video id="{self.id}-v" muted playsinline src="{self.video}" style="width:{self.w:.1f}px;height:{self.h:.1f}px" {self.attrs}></video>'
                f'<div class="vo-over">{"".join(self.ov_back)}{"".join(self.ov)}<div id="{self.id}-cur" class="vo-cur">{CURSOR}</div></div></div>')

    def data(self):
        cam = sorted(self.cam) or [[self.start, 1.0, self.w / 2, self.h / 2]]
        return {"id": self.id, "from": self.start, "dur": self.t["frames"], "w": self.w, "h": self.h, "cam": cam, "ol": self.ol, "rp": self.rp,
                "cursor": [[round(x * self.k, 1), round(y * self.k, 1)] for x, y in self.t["cursor"]], "speed": self.t["speed"]}


def data(shots):
    return json.dumps([s.data() for s in shots], separators=(",", ":"))
