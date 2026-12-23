// 測試片的瀏覽器那一段:開本機的假網頁、改名稱、按儲存。不連外部。
// usage: ~/.vorge/bin/node-hyperframes browser.mjs <輸出資料夾>
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { launch, open, ownWindow } from "../record/lib.mjs";
import { Recorder } from "../record/recorder.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const out = process.argv[2];
if (!out) { console.log("usage: node browser.mjs <輸出資料夾>"); process.exit(1); }
const url = pathToFileURL(resolve(here, "site/index.html")).href;
const b = await launch();
await ownWindow(b, url);
const { page, cdp } = await open(b, "bench/site/index.html", { view: { width: 1440, height: 672, deviceScaleFactor: 4 / 3 } });
const r = new Recorder(page, cdp, out);
await r.start();
await r.hold(600);
await r.mark("b1");
await r.hold(1500);
await r.click("#name", { move: 900, before: 150, pause: 200 });
await r.mark("field", ".row", 6);
await page.evaluate(() => { const e = document.getElementById("name"); e.select(); });
await r.type("正式環境", { delay: 220 });
await r.hold(2500);
await r.mark("b2");
await r.hold(600);
await r.click("#save", { move: 700, before: 150, pause: 300 });
await r.waitText("已儲存", 5000);
await r.hold(300);
await r.mark("saved", "#toast", 6);
await r.hold(3500);
await r.stop();
await b.close();
