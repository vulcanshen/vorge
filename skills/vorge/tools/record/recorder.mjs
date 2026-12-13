// Vorge 的操作錄影：一邊照步驟操作瀏覽器，一邊記下
//   畫面格（瀏覽器畫面有變才有一格，附時間）、游標走過的位置、點了哪裡、要標註的區塊在哪、網址。
// 之後合成時靠這份紀錄畫游標、點擊圈、紅框，並決定哪裡快轉、哪裡停住。
import { mkdirSync, writeFileSync, rmSync } from "node:fs";
import { sleep } from "./lib.mjs";

export class Recorder {
  constructor(page, cdp, dir) {
    this.page = page; this.cdp = cdp; this.dir = dir;
    this.log = { view: null, frames: [], cursor: [], clicks: [], marks: [], urls: [], warnings: [], t0: 0 };
    this.stopped = false;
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
    // 腳本中途壞掉(找不到元素、逾時)也把已經錄到的紀錄寫出來,才查得到斷在哪
    process.once("exit", () => { if (!this.stopped) { this.log.end = this.now(); this.log.aborted = true; writeFileSync(`${this.dir}/log.json`, JSON.stringify(this.log)); } });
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
    this.stopped = true;
    writeFileSync(`${this.dir}/log.json`, JSON.stringify(this.log));
    if (this.log.warnings.length) console.log("注意:\n  " + this.log.warnings.join("\n  "));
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
  // "css" 或 "css >> 文字"（文字要完全一樣；選最內層的元素）。
  // 同一句字在頁面上不只一處時：選畫面裡最上面的那個，並記一筆警告（要框整塊元件就用 CSS 指，照字找只會找到字）
  async find(spec, timeout = 15000) {
    const [css, text] = spec.split(" >> ");
    const t0 = Date.now();
    for (;;) {
      const h = await this.page.evaluateHandle((css, text) => {
        const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 2 && r.height > 2; };
        const all = [...document.querySelectorAll(css)].filter(vis);
        if (!text) return all[0] || null;
        const hit = all.filter((e) => (e.innerText || "").trim().replace(/\s+/g, " ") === text);
        const inner = hit.filter((e) => !hit.some((o) => o !== e && e.contains(o)));
        const top = (e) => { const r = e.getBoundingClientRect(); return (r.bottom > 0 && r.top < innerHeight ? 0 : 1e6) + r.top; };
        inner.sort((a, b) => top(a) - top(b));
        if (inner[0]) inner[0].__vorgeHits = inner.length;
        return inner[0] || null;
      }, css, text || "");
      const el = h.asElement();
      if (el) {
        const n = await el.evaluate((e) => e.__vorgeHits || 1);
        if (n > 1) this.warn(`「${spec}」在頁面上有 ${n} 處，用了畫面裡最上面的那一個`);
        return el;
      }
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
  async click(target, { pause = 450, show = false, move = 650, before = 250 } = {}) {
    let h = typeof target === "string" ? await this.find(target) : target;
    if (show) h = await this.show(h);
    const b = await this.box(h);
    const x = Math.round(b.x + b.width / 2), y = Math.round(b.y + b.height / 2);
    await this.moveTo(x, y, move);
    await sleep(before);
    this.log.clicks.push({ t: this.now(), x, y });
    await this.page.mouse.click(x, y);
    await sleep(pause);
  }
  async type(text, { delay = 70, secret = false } = {}) {
    this.mark(secret ? "typing-secret" : "typing");
    await this.page.keyboard.type(text, { delay });
    await sleep(250);
  }
  warn(s) { const w = `${(this.now() / 1000).toFixed(1)}s ${s}`; if (!this.log.warnings.includes(w)) this.log.warnings.push(w); }
  // 記一個時間點；帶 target 的話順便記下它在畫面上的位置（之後畫框用）。
  // 框超出畫面（元素比畫面寬、或貼著邊再加留邊）會收進畫面內 4 點並記一筆警告，不然合成出來的框缺一邊。
  // hold：記下之後停幾毫秒再往下走。框要在畫面上停得夠久才讀得到；緊接著的下一步會蓋住它時用這個。
  async mark(name, target, pad = 0, hold = 0) {
    const m = { t: this.now(), name };
    if (target) {
      const b = await this.box(target), v = this.page.viewport(), IN = 4;
      const x0 = Math.max(IN, b.x - pad), y0 = Math.max(IN, b.y - pad);
      const x1 = Math.min(v.width - IN, b.x + b.width + pad), y1 = Math.min(v.height - IN, b.y + b.height + pad);
      if (x0 > b.x - pad || y0 > b.y - pad || x1 < b.x + b.width + pad || y1 < b.y + b.height + pad) { m.clipped = true; this.warn(`標記「${name}」的框超出畫面，已收進畫面內`); }
      m.box = { x: Math.round(x0), y: Math.round(y0), w: Math.round(x1 - x0), h: Math.round(y1 - y0) };
      // 被框住的東西上面的字(最多 80 個字):排程拿它跟 content 裡對的詞、那一句旁白比,框錯東西或對錯句在出片前就看得到
      const h = typeof target === "string" ? await this.find(target) : target;
      m.text = await h.evaluate((e) => (e.innerText || (e.type === "password" ? "" : e.value) || "").trim().replace(/\s+/g, " ").slice(0, 80));
    }
    this.log.marks.push(m);
    if (hold) await sleep(hold);
    return m;
  }
  // 上傳檔案：畫面上看得到游標點上傳的地方，檔案由程式選
  async upload(target, files, opts = {}) {
    const [chooser] = await Promise.all([this.page.waitForFileChooser(), this.click(target, opts)]);
    await chooser.accept(files);
  }
  async hold(ms) { await sleep(ms); }
  async waitText(text, timeout = 60000) {
    await this.page.waitForFunction((t) => document.body.innerText.includes(t), { timeout, polling: 200 }, text);
  }
}
