// Vorge 的操作錄影：一邊照步驟操作瀏覽器，一邊記下
//   畫面格（瀏覽器畫面有變才有一格，附時間）、游標走過的位置、點了哪裡、要標註的區塊在哪、網址。
// 之後合成時靠這份紀錄畫游標、點擊圈、紅框，並決定哪裡快轉、哪裡停住。
import { mkdirSync, writeFileSync, rmSync } from "node:fs";
import { sleep } from "./lib.mjs";

export class Recorder {
  constructor(page, cdp, dir) {
    this.page = page; this.cdp = cdp; this.dir = dir;
    this.log = { view: null, frames: [], cursor: [], clicks: [], marks: [], urls: [], t0: 0 };
    this.pos = { x: 720, y: 336 };
    this.n = 0;
  }
  now() { return Date.now() - this.log.t0; }
  async start() {
    rmSync(this.dir, { recursive: true, force: true });
    mkdirSync(this.dir + "/shots", { recursive: true });
    const v = this.page.viewport();
    this.log.view = { width: v.width, height: v.height, scale: v.deviceScaleFactor };
    this.log.t0 = Date.now();
    this.cdp.on("Page.screencastFrame", (f) => {
      const name = String(++this.n).padStart(5, "0") + ".jpg";
      writeFileSync(`${this.dir}/shots/${name}`, Buffer.from(f.data, "base64"));
      this.log.frames.push({ t: Math.round(f.metadata.timestamp * 1000) - this.log.t0, src: name });
      this.cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
    });
    await this.cdp.send("Page.startScreencast", { format: "jpeg", quality: 93, everyNthFrame: 1 });
    this.page.on("framenavigated", (fr) => { if (fr === this.page.mainFrame()) this.log.urls.push({ t: this.now(), url: fr.url() }); });
    this.log.urls.push({ t: 0, url: this.page.url() });
    this.log.cursor.push({ t: 0, ...this.pos });
    await this.page.mouse.move(this.pos.x, this.pos.y);
    await sleep(600);
  }
  async stop() {
    await sleep(500);
    await this.cdp.send("Page.stopScreencast").catch(() => {});
    this.log.end = this.now();
    writeFileSync(`${this.dir}/log.json`, JSON.stringify(this.log));
    return this.log;
  }
  // 游標用緩進緩出走過去（像人在移）
  async moveTo(x, y, ms = 650) {
    const { x: x0, y: y0 } = this.pos;
    const steps = Math.max(8, Math.round(ms / 16));
    for (let i = 1; i <= steps; i++) {
      const k = i / steps, e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
      const px = x0 + (x - x0) * e, py = y0 + (y - y0) * e;
      await this.page.mouse.move(px, py);
      this.log.cursor.push({ t: this.now(), x: Math.round(px), y: Math.round(py) });
      await sleep(ms / steps);
    }
    this.pos = { x, y };
  }
  async box(target) {
    const h = typeof target === "string" ? await this.find(target) : target;
    const b = await h.boundingBox();
    if (!b) throw new Error("看不到：" + target);
    return b;
  }
  // "css" 或 "css >> 文字"（文字要完全一樣；選最小的那個元素）
  async find(spec, timeout = 15000) {
    const [css, text] = spec.split(" >> ");
    const t0 = Date.now();
    for (;;) {
      const h = await this.page.evaluateHandle((css, text) => {
        const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 2 && r.height > 2; };
        const all = [...document.querySelectorAll(css)].filter(vis);
        if (!text) return all[0] || null;
        const hit = all.filter((e) => (e.innerText || "").trim().replace(/\s+/g, " ") === text);
        hit.sort((a, b) => a.innerText.length - b.innerText.length || (b.compareDocumentPosition(a) & 16 ? 1 : -1));
        return hit[hit.length ? 0 : -1] || null;
      }, css, text || "");
      const el = h.asElement();
      if (el) return el;
      if (Date.now() - t0 > timeout) throw new Error("找不到：" + spec);
      await sleep(200);
    }
  }
  async show(target) {
    const h = typeof target === "string" ? await this.find(target) : target;
    await h.evaluate((e) => e.scrollIntoView({ block: "center", behavior: "smooth" }));
    await sleep(700);
    return h;
  }
  async click(target, { pause = 450, show = false } = {}) {
    let h = typeof target === "string" ? await this.find(target) : target;
    if (show) h = await this.show(h);
    const b = await this.box(h);
    const x = Math.round(b.x + b.width / 2), y = Math.round(b.y + b.height / 2);
    await this.moveTo(x, y);
    await sleep(250);
    this.log.clicks.push({ t: this.now(), x, y });
    await this.page.mouse.click(x, y);
    await sleep(pause);
  }
  async type(text, { delay = 70, secret = false } = {}) {
    this.mark(secret ? "typing-secret" : "typing");
    await this.page.keyboard.type(text, { delay });
    await sleep(250);
  }
  // 記一個時間點；帶 target 的話順便記下它在畫面上的位置（之後畫紅框用）
  async mark(name, target, pad = 0) {
    const m = { t: this.now(), name };
    if (target) { const b = await this.box(target); m.box = { x: Math.round(b.x - pad), y: Math.round(b.y - pad), w: Math.round(b.width + pad * 2), h: Math.round(b.height + pad * 2) }; }
    this.log.marks.push(m);
    return m;
  }
  async hold(ms) { await sleep(ms); }
  async waitText(text, timeout = 60000) {
    await this.page.waitForFunction((t) => document.body.innerText.includes(t), { timeout, polling: 200 }, text);
  }
}
