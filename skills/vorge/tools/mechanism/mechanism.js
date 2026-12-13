// 機制動畫:在一個舞台上把「狀態怎麼變」演出來。東西真的移動、掛上、拿掉、換掉,不是只把圖點亮。
// 用法(畫在 canvas 2D 上,整張圖只由格數決定,不依賴別的函式庫):
//   Mech.draw(g, spec, f, rect, look, alpha)
//     g     canvas 的 2D context
//     spec  見 README(nodes、chips、groups、links、steps);steps 的 at 是「這一段開始後第幾格」
//     f     這一段開始後第幾格(可以是小數)
//     rect  { x, y, w, h } 畫在畫面的哪一塊
//     alpha 整張的不透明度(可不寫,預設 1)。整段要淡入淡出、跟別的畫面交疊時用;裡面每樣東西各自有透明度,所以是先畫到另一張畫布再貼上
//     look  { card, border, ink, dim, accent, warn, done, sans, mono } 顏色與字型(從 theme 來)
// 每個動作花幾格只寫在下面這一行;mechanism.py 讀這一行,不另外寫一份。
const DUR = { appear: 14, remove: 14, copy: 22, move: 22, drop: 16, merge: 26, swap: 16, restart: 36, tag: 10, untag: 10, ping: 54, switch: 12, point: 45 };
const STAGGER = 6;   // 一次送到好幾個地方時,每一份晚幾格出發
const PING = { trip: 32, leg: 16, hold: 22, hold_label: 75 };   // ping:點來回共幾格(步驟寫 frames 可改)、單程最多幾格、記號停幾格(有 label 時停久一點;步驟寫 hold 可改)。trip + hold 要等於 DUR.ping
const SIZE = { label: 30, sub: 22, chip: 22, tag: 22, note: 22, chipH: 36, pad: 20 };

const Mech = (() => {
  const clamp = (u) => Math.max(0, Math.min(1, u));
  const ease = (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
  const list = (v) => (v === undefined ? [] : Array.isArray(v) ? v : [v]);
  const lerp = (a, b, u) => a + (b - a) * u;

  const pingTrip = (s) => (s.frames === undefined ? PING.trip : s.frames);
  const pingHold = (s) => (s.hold === undefined ? (s.label ? PING.hold_label : PING.hold) : s.hold);

  function stepFrames(s) {
    if (s.do === "ping") return pingTrip(s) + pingHold(s);
    const n = Math.max(1, list(s.to).length, list(s.from).length);
    const many = s.do === "copy" || s.do === "move" || s.do === "drop";
    return DUR[s.do] + (many ? (n - 1) * STAGGER : 0);
  }

  function layout(spec, rect) {
    const [cols, rows] = spec.grid;
    const cw = rect.w / cols, ch = rect.h / rows;
    const box = (o, gx, gy) => {
      const [c, r] = o.at, [sw, sh] = o.span || [1, 1];
      return { x: rect.x + c * cw + gx, y: rect.y + r * ch + gy, w: sw * cw - 2 * gx, h: sh * ch - 2 * gy };
    };
    const L = { nodes: {}, groups: [] };
    for (const n of spec.nodes) L.nodes[n.id] = box(n, 28, 26);
    for (const q of spec.groups || []) L.groups.push({ ...box(q, 8, 6), label: q.label });
    return L;
  }

  // 第 f 格的狀態:每個方塊看不看得到、掛著哪些東西、有哪些字;加上這一格正在演的動作。
  function stateAt(spec, f) {
    const N = {};
    for (const n of spec.nodes) N[n.id] = { alpha: n.hidden ? 0 : 1, holds: [...(n.holds || [])], tags: (n.tags || []).map((t) => ({ text: t, a: 1 })),
                                           on: n.switch, retry: null, hot: 0, dim: 1, lift: {}, flip: {} };
    const acts = [];
    const steps = [...spec.steps].sort((a, b) => a.at - b.at);
    for (const s of steps) {
      const D = stepFrames(s), raw = (f - s.at) / D;
      if (raw <= 0) continue;
      const u = clamp(raw), live = raw < 1;
      const hot = (id) => { if (live && N[id]) N[id].hot = Math.max(N[id].hot, Math.min(1, u * 6, (1 - u) * 6)); };
      const kind = s.do;
      if (kind === "appear") { N[s.node].alpha = ease(u); hot(s.node); }
      else if (kind === "remove") { N[s.node].alpha = 1 - ease(u); }
      else if (kind === "copy" || kind === "move") {
        const tos = list(s.to), fail = list(s.fail);
        hot(s.from);
        if (kind === "move") N[s.from].holds = N[s.from].holds.filter((c) => c !== s.chip);
        tos.forEach((to, k) => {
          const uk = (f - s.at - k * STAGGER) / DUR[kind];
          if (uk <= 0) return;
          const bad = fail.includes(to);
          if (uk >= 1) {
            if (bad) N[to].retry = s.retry_label || "";
            else { if (!N[to].holds.includes(s.chip)) N[to].holds.push(s.chip); N[to].retry = null; }
          } else { acts.push({ kind: "fly", chip: s.chip, from: s.from, to, u: uk, bad }); hot(to); }
        });
      } else if (kind === "drop") {
        list(s.from).forEach((id, k) => {
          const uk = (f - s.at - k * STAGGER) / DUR.drop;
          if (uk <= 0) return;
          if (uk >= 1) N[id].holds = N[id].holds.filter((c) => c !== s.chip);
          else { N[id].lift[s.chip] = uk; hot(id); }
        });
      } else if (kind === "merge") {
        s.from.forEach((id, k) => { if (live) { acts.push({ kind: "fly", chip: s.chips[k], from: id, to: s.to, u, into: s.into }); hot(id); } });
        hot(s.to);
        if (!live) N[s.to].holds.push(s.into);
      } else if (kind === "swap") {
        const h = N[s.node].holds, i = h.indexOf(s.chip);
        if (i >= 0) { if (u >= 0.5) h[i] = s.with; if (live) N[s.node].flip[h[i]] = u; }
        hot(s.node);
      } else if (kind === "restart") {
        const n = N[s.node];
        if (live) { n.dim = 1 - 0.75 * Math.sin(Math.PI * u); acts.push({ kind: "ring", node: s.node, u }); }
        if (u >= 0.5) {
          n.holds = n.holds.filter((c) => !list(s.drop).includes(c));
          n.tags = n.tags.filter((t) => !list(s.untag).includes(t.text));
          for (const c of list(s.hold)) if (!n.holds.includes(c)) n.holds.push(c);
          for (const t of list(s.tag)) n.tags.push({ text: t, a: 1 });
        }
        hot(s.node);
      } else if (kind === "tag") { N[s.node].tags.push({ text: s.text, a: ease(u) }); hot(s.node); }
      else if (kind === "untag") {
        const n = N[s.node];
        if (live) n.tags.forEach((t) => { if (t.text === s.text) t.a = 1 - ease(u); });
        else n.tags = n.tags.filter((t) => t.text !== s.text);
        hot(s.node);
      } else if (kind === "ping") {
        // 點去程、回程各最多 PING.leg 格,多出來的時間停在 to 等;第 trip 格結果落下,記號停 hold 格(keep 的留到同一個 from 下一次 ping)
        const t = f - s.at, trip = pingTrip(s), hold = pingHold(s), leg = Math.min(PING.leg, trip / 2);
        for (let i = acts.length - 1; i >= 0; i--) if (acts[i].kind === "mark" && acts[i].from === s.from) acts.splice(i, 1);
        if (t < trip) {
          const back = t > trip - leg;
          acts.push({ kind: "ping", from: s.from, to: s.to, back, fail: s.fail, carry: s.carry,
                      pos: t < leg ? ease(t / leg) : back ? 1 - ease((t - (trip - leg)) / leg) : 1, v: back ? (t - (trip - leg)) / leg : 0 });
        } else if (live || s.keep) {
          acts.push({ kind: "mark", from: s.from, to: s.to, fail: s.fail, label: s.label, k: Math.min(1, (t - trip) / 5.5), a: s.keep ? 1 : Math.min(1, (trip + hold - t) / 7) });
        }
        hot(s.from); hot(s.to);
      }
      else if (kind === "point") { list(s.node).forEach(hot); }
      else if (kind === "switch") { N[s.node].on = s.on; N[s.node].knob = live ? (s.on ? ease(u) : 1 - ease(u)) : undefined; hot(s.node); }
    }
    return { N, acts };
  }

  function rr(g, x, y, w, h, r) {
    g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
  }

  function draw(g, spec, f, rect, look) {
    const L = layout(spec, rect), { N, acts } = stateAt(spec, f);
    const chips = Object.fromEntries(spec.chips.map((c) => [c.id, c]));
    const tone = (c) => look[c.tone || "accent"] || look.accent;
    const sans = (px, w) => `${w || 500} ${px}px ${look.sans}`;
    g.save();
    g.textBaseline = "middle";
    const chipW = (id) => { g.font = sans(SIZE.chip, 600); return g.measureText(chips[id].label).width + 28; };
    // 方塊裡第 i 顆的位置(掛在方塊底部,由左到右)
    const dock = (nid, holds, i) => {
      const b = L.nodes[nid];
      let x = b.x + SIZE.pad;
      for (let k = 0; k < i; k++) x += chipW(holds[k]) + 10;
      return { x, y: b.y + b.h - SIZE.pad - SIZE.chipH };
    };
    const drawChip = (id, x, y, a, sx, warn) => {
      const c = chips[id], w = chipW(id), col = warn ? look.warn : tone(c);
      g.save();
      g.translate(x + w / 2, y + SIZE.chipH / 2); g.scale(sx === undefined ? 1 : sx, 1);
      g.globalAlpha = a * 0.24; g.fillStyle = col; rr(g, -w / 2, -SIZE.chipH / 2, w, SIZE.chipH, SIZE.chipH / 2); g.fill();
      g.globalAlpha = a; g.strokeStyle = col; g.lineWidth = 2; g.stroke();
      g.fillStyle = look.ink; g.font = sans(SIZE.chip, 600); g.textAlign = "center"; g.fillText(c.label, 0, 1);
      g.restore();
    };
    // 群組的外框
    for (const q of L.groups) {
      g.save(); g.strokeStyle = look.border; g.lineWidth = 2; g.setLineDash([10, 8]); rr(g, q.x, q.y, q.w, q.h, 18); g.stroke(); g.setLineDash([]);
      g.fillStyle = look.dim; g.font = sans(SIZE.sub); g.textAlign = "left"; g.fillText(q.label, q.x + 6, q.y - 18); g.restore();   // 名字寫在框的上面,不跟裡面的方塊搶位置
    }
    // 連線:從一個方塊的邊到另一個的邊
    const edge = (b, tx, ty) => {
      const cx = b.x + b.w / 2, cy = b.y + b.h / 2, dx = tx - cx, dy = ty - cy;
      const k = Math.min(Math.abs(b.w / 2 / (dx || 1e-6)), Math.abs(b.h / 2 / (dy || 1e-6)));
      return [cx + dx * k, cy + dy * k];
    };
    for (const [a, b] of spec.links || []) {
      const A = L.nodes[a], B = L.nodes[b], al = Math.min(N[a].alpha, N[b].alpha);
      if (al <= 0) continue;
      const [x0, y0] = edge(A, B.x + B.w / 2, B.y + B.h / 2), [x1, y1] = edge(B, A.x + A.w / 2, A.y + A.h / 2);
      g.save(); g.globalAlpha = al * 0.7; g.strokeStyle = look.border; g.lineWidth = 2; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
      const an = Math.atan2(y1 - y0, x1 - x0);
      g.fillStyle = look.border; g.beginPath(); g.moveTo(x1, y1); g.lineTo(x1 - 14 * Math.cos(an - 0.4), y1 - 14 * Math.sin(an - 0.4));
      g.lineTo(x1 - 14 * Math.cos(an + 0.4), y1 - 14 * Math.sin(an + 0.4)); g.closePath(); g.fill(); g.restore();
    }
    // 方塊
    for (const n of spec.nodes) {
      const s = N[n.id], b = L.nodes[n.id];
      if (s.alpha <= 0) continue;
      const k = 0.92 + 0.08 * s.alpha;
      g.save();
      g.translate(b.x + b.w / 2, b.y + b.h / 2); g.scale(k, k); g.translate(-(b.x + b.w / 2), -(b.y + b.h / 2));
      g.globalAlpha = s.alpha; g.fillStyle = look.card; rr(g, b.x, b.y, b.w, b.h, 16); g.fill();
      g.strokeStyle = look.border; g.lineWidth = 2; g.stroke();
      if (s.hot > 0) { g.globalAlpha = s.alpha * s.hot; g.strokeStyle = look.accent; g.lineWidth = 4; rr(g, b.x, b.y, b.w, b.h, 16); g.stroke(); }
      const A = s.alpha * s.dim;
      g.globalAlpha = A; g.textAlign = "left";
      g.fillStyle = look.ink; g.font = sans(SIZE.label, 700); g.fillText(n.label, b.x + SIZE.pad, b.y + SIZE.pad + SIZE.label / 2);
      let ty = b.y + SIZE.pad + SIZE.label + 10;
      if (n.sub) { g.fillStyle = look.dim; g.font = sans(SIZE.sub); g.fillText(n.sub, b.x + SIZE.pad, ty + SIZE.sub / 2); ty += SIZE.sub + 10; }
      if (s.on !== undefined) {
        const w = 58, h = 30, x = b.x + b.w - SIZE.pad - w, y = b.y + SIZE.pad, p = s.knob === undefined ? (s.on ? 1 : 0) : s.knob;
        g.globalAlpha = A * (0.6 + 0.4 * p); g.fillStyle = p > 0.5 ? look.accent : look.border; rr(g, x, y, w, h, h / 2); g.fill();
        g.globalAlpha = A * (1 - p); g.strokeStyle = look.dim; g.lineWidth = 2; g.stroke();   // 關著時軌道描一圈,不然深色底上只剩一個白點
        g.globalAlpha = A; g.fillStyle = look.ink; g.beginPath(); g.arc(x + h / 2 + (w - h) * p, y + h / 2, h / 2 - 4, 0, 7); g.fill();
      }
      for (const t of s.tags) {
        g.globalAlpha = A * t.a; g.fillStyle = look.dim; g.font = `${SIZE.tag}px ${look.mono}`; g.fillText(t.text, b.x + SIZE.pad, ty + SIZE.tag / 2); ty += SIZE.tag + 8;
      }
      s.holds.forEach((id, i) => {
        const p = dock(n.id, s.holds, i), up = s.lift[id], fl = s.flip[id];
        drawChip(id, p.x, p.y - (up ? 34 * ease(up) : 0), A * (up ? 1 - up : 1), fl === undefined ? 1 : Math.abs(Math.cos(Math.PI * fl)));
      });
      if (s.retry !== null) {
        g.globalAlpha = s.alpha; g.fillStyle = look.warn; g.font = sans(SIZE.note, 600); g.textAlign = "left";
        g.fillText("↻ " + s.retry, b.x + SIZE.pad, b.y + b.h + 20);
      }
      g.restore();
    }
    // 正在演的動作(畫在最上面)
    for (const a of acts) {
      if (a.kind === "fly") {
        const src = N[a.from].holds, i = Math.max(0, src.indexOf(a.chip));
        const p0 = dock(a.from, src.length ? src : [a.chip], i), dst = N[a.to].holds, p1 = dock(a.to, [...dst, a.into || a.chip], dst.length);
        if (a.bad) {
          const go = ease(clamp(a.u / 0.6)), shake = a.u > 0.6 && a.u < 0.82 ? Math.sin((a.u - 0.6) * 90) * 9 : 0, out = clamp((a.u - 0.82) / 0.18);
          drawChip(a.chip, lerp(p0.x, p1.x, go) + shake, lerp(p0.y, p1.y, go), 1 - out, 1, a.u > 0.6);
        } else {
          const e = ease(a.u), arc = -46 * Math.sin(Math.PI * e), x = lerp(p0.x, p1.x, e), y = lerp(p0.y, p1.y, e) + arc;
          if (a.into && a.u > 0.75) { const m = (a.u - 0.75) / 0.25; drawChip(a.chip, x, y, 1 - m); drawChip(a.into, x, y, m); }
          else drawChip(a.chip, x, y, 1);
        }
      } else if (a.kind === "ring") {
        const b = L.nodes[a.node], cx = b.x + b.w - 44, cy = b.y + b.h - 44;
        g.save(); g.strokeStyle = look.accent; g.lineWidth = 5; g.lineCap = "round"; g.globalAlpha = Math.min(1, a.u * 5, (1 - a.u) * 5);
        g.beginPath(); g.arc(cx, cy, 20, -Math.PI / 2 + a.u * 4 * Math.PI, -Math.PI / 2 + a.u * 4 * Math.PI + 4.4); g.stroke(); g.restore();
      } else if (a.kind === "ping") {
        const A = L.nodes[a.from], B = L.nodes[a.to];
        const [x0, y0] = edge(A, B.x + B.w / 2, B.y + B.h / 2), [x1, y1] = edge(B, A.x + A.w / 2, A.y + A.h / 2);
        const x = lerp(x0, x1, a.pos), y = lerp(y0, y1, a.pos);
        if (a.back && a.carry) drawChip(a.carry, x - chipW(a.carry) / 2, y - SIZE.chipH - 16, Math.min(1, a.v * 5, (1 - a.v) * 4));   // 帶回來的東西跟著點飛,到了淡掉
        g.save(); g.fillStyle = a.back && a.fail ? look.warn : look.accent;
        g.beginPath(); g.arc(x, y, 9, 0, 7); g.fill(); g.restore();
      } else if (a.kind === "mark") {
        // 結果:勾或叉。沒有 label 畫在 from 朝 to 那一邊的上方;有 label 就跟字排成一行,畫在 from 方塊的正下方
        const A = L.nodes[a.from], B = L.nodes[a.to], col = a.fail ? look.warn : look.done || look.accent;
        const [x0, y0] = edge(A, B.x + B.w / 2, B.y + B.h / 2);
        g.save(); g.globalAlpha = a.a; g.strokeStyle = col; g.lineCap = "round"; g.lineJoin = "round";
        if (a.label) {
          g.fillStyle = col; g.font = sans(SIZE.note, 600); g.textAlign = "left"; g.fillText(a.label, A.x + SIZE.pad + 30, A.y + A.h + 20);
          g.translate(A.x + SIZE.pad + 10, A.y + A.h + 20); g.scale(0.4 + 0.25 * a.k, 0.4 + 0.25 * a.k); g.lineWidth = 7;
        } else { g.translate(x0, y0 - 30); g.scale(0.6 + 0.4 * a.k, 0.6 + 0.4 * a.k); g.lineWidth = 6; }
        g.beginPath();
        if (a.fail) { g.moveTo(-12, -12); g.lineTo(12, 12); g.moveTo(12, -12); g.lineTo(-12, 12); }
        else { g.moveTo(-14, 0); g.lineTo(-4, 10); g.lineTo(16, -12); }
        g.stroke(); g.restore();
      }
    }
    g.restore();
  }

  let spare = null;
  function drawFaded(g, spec, f, rect, look, alpha) {
    if (alpha === undefined || alpha >= 1) return draw(g, spec, f, rect, look);
    if (alpha <= 0) return;
    const c = g.canvas;
    if (!spare || spare.width !== c.width || spare.height !== c.height) { spare = document.createElement("canvas"); spare.width = c.width; spare.height = c.height; }
    const sg = spare.getContext("2d");
    sg.setTransform(1, 0, 0, 1, 0, 0); sg.clearRect(0, 0, c.width, c.height); sg.setTransform(g.getTransform());
    draw(sg, spec, f, rect, look);
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = alpha; g.drawImage(spare, 0, 0); g.restore();
  }

  return { draw: drawFaded, stateAt, stepFrames, DUR, STAGGER, PING, SIZE };
})();
if (typeof module !== "undefined") module.exports = Mech;
