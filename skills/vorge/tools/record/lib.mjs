// 錄瀏覽器共用:找到瀏覽器、連上、把分頁設成固定大小與語言。
// 這些設定跟著連線走,斷線就失效,所以每支操作腳本一開始都要呼叫 open()。
// puppeteer-core 用的是 Vorge 裝的 hyperframes 帶的那一份(VORGE_TOOLS 可以改位置);不另外下載。
import { createRequire } from "node:module";
import { readdirSync, existsSync } from "node:fs";
const TOOLS = process.env.VORGE_TOOLS || process.env.HOME + "/.vorge/tools";
const require = createRequire(TOOLS + "/hyperframes/node_modules/");
export const puppeteer = require("puppeteer-core");
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// 預設的畫面:1440x672 的頁面。錄出來的格子多大看瀏覽器與螢幕(測到過 1440x672 與 2880x1344),合成前看第一格。呼叫者可以整個換掉。
export const VIEW = { width: 1440, height: 672, deviceScaleFactor: 4 / 3 };

// 視窗被別的視窗蓋住、或放在別的桌面時照樣畫畫面、計時器照樣走。使用者自己開瀏覽器給 connect() 用時，啟動也要加這三個。
export const VISIBLE_ANYWHERE = ["--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding", "--disable-background-timer-throttling"];

// 連上一個已經開著、開了遠端除錯埠的瀏覽器(使用者自己開、自己登入的那一個)。
export async function connect(port = process.env.VORGE_BROWSER_PORT || 9333) {
  return puppeteer.connect({ browserURL: "http://127.0.0.1:" + port, defaultViewport: null });
}

// 或者自己開一個乾淨的(沒有任何登入狀態):用 hyperframes 下載的那個瀏覽器,或 VORGE_BROWSER 指的執行檔。
export async function launch({ headless = true, args = [] } = {}) {
  let exe = process.env.VORGE_BROWSER;
  if (!exe) {
    const base = process.env.HOME + "/.cache/hyperframes/chrome/chrome-headless-shell";
    if (existsSync(base)) for (const v of readdirSync(base).sort().reverse()) for (const d of readdirSync(`${base}/${v}`)) {
      const p = `${base}/${v}/${d}/chrome-headless-shell`;
      if (!exe && existsSync(p)) exe = p;
    }
  }
  if (!exe) throw new Error("找不到瀏覽器:設 VORGE_BROWSER,或先讓 hyperframes 下載它的瀏覽器");
  return puppeteer.launch({ executablePath: exe, headless, args: [...VISIBLE_ANYWHERE, ...args], defaultViewport: null });
}

// 拿到要錄的那個分頁。match 是網址裡的一段字;沒有這個分頁就丟錯,不自己開(開哪個網址是操作腳本的事)。
// prepare(page) 是呼叫者的:產品自己要先設的東西(例:把介面語言記在瀏覽器裡的產品)。它回傳 true 表示改了、要重新載入。
export async function open(browser, match, { view = VIEW, locale = "zh-TW", reload = true, prepare } = {}) {
  const page = (await browser.pages()).find((p) => p.url().includes(match));
  if (!page) throw new Error("找不到分頁:" + match);
  const cdp = await page.createCDPSession();
  const ua = await browser.userAgent();
  await cdp.send("Emulation.setUserAgentOverride", { userAgent: ua, acceptLanguage: locale + "," + locale.split("-")[0] });
  await cdp.send("Emulation.setLocaleOverride", { locale }).catch(() => {});
  // 視窗放在別的桌面時頁面會以為自己被藏起來;讓它當作在前景
  await cdp.send("Emulation.setFocusEmulationEnabled", { enabled: true }).catch(() => {});
  await page.setViewport(view);
  const changed = prepare ? await prepare(page) : false;
  if (reload && (changed || (await page.evaluate(() => navigator.language)) !== locale || !(await page.evaluate(() => window.__vorge)))) {
    await page.reload({ waitUntil: "networkidle2" });
    await page.evaluate(() => { window.__vorge = 1; });
    await sleep(1200);
  }
  return { page, cdp };
}

// 同一個視窗裡沒在顯示的分頁不會畫畫面,沒辦法點也沒辦法錄。把要錄的網址開在它自己的視窗。
export async function ownWindow(browser, url) {
  const cdp = await browser.target().createCDPSession();
  await cdp.send("Target.createTarget", { url, newWindow: true, background: true });
  await sleep(2500);
}

// 只看不改:畫面上看得到的欄位、按鈕、文字與位置。寫操作腳本之前用它找要點的東西。
// extra 是呼叫者補的選擇器(產品用的元件庫自己的標籤)。密碼欄的內容不會印出來。
export async function look(page, extra = "") {
  return page.evaluate((extra) => {
    const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 2 && r.height > 2 && r.bottom > 0 && getComputedStyle(e).visibility !== "hidden"; };
    const box = (e) => { const r = e.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)].join(","); };
    const t = (e) => e.type === "password" ? "(密碼欄,不顯示)" : (e.innerText || e.value || e.getAttribute("aria-label") || e.placeholder || "").trim().replace(/\s+/g, " ").slice(0, 60);
    const rows = [];
    const sel = "input,textarea,select,button,a,[role=button],[role=switch],[role=tab],[role=menuitem],[role=option],[role=checkbox],label,h1,h2,h3,h4,th,td,[class*=error],[class*=snack],[class*=toast],[class*=title]" + (extra ? "," + extra : "");
    for (const e of document.querySelectorAll(sel)) {
      if (!vis(e)) continue;
      const tag = e.tagName.toLowerCase();
      const more = tag === "input" ? ` type=${e.type} id=${e.id} name=${e.name}` : e.id ? ` id=${e.id}` : "";
      const cls = (e.className && e.className.toString().split(/\s+/).slice(0, 2).join(".")) || "";
      rows.push(`${tag}${cls ? "." + cls : ""}${more} [${box(e)}] ${e.disabled ? "(disabled) " : ""}${t(e)}`);
    }
    return rows.join("\n");
  }, extra);
}
