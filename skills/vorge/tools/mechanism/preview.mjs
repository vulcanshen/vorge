// 把機制動畫的幾格畫成圖,給做片的一方自己看(不是給使用者的預覽)。
// usage: node preview.mjs <spec.json> <輸出資料夾> [格數 …]
//   沒給格數:每一步的「開始前 1 格、演到一半、演完後 8 格」。畫在 1920×1080、上下各留 120 的深色底上。
//   片子裡的位置與顏色放在 spec:"rect": { x, y, w, h }(舞台在 1920×1080 的哪一塊)、"look": { … }。
//   沒寫就用 60,120 起 1800×840 與下面的中性色;方塊多高看 rect,要照片子的寫才看得出會不會擠。
import { readFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { launch } from "../record/lib.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const [specPath, outDir, ...rest] = process.argv.slice(2);
if (!specPath || !outDir) { console.log("usage: node preview.mjs <spec.json> <輸出資料夾> [格數 …]"); process.exit(1); }
const spec = JSON.parse(readFileSync(specPath, "utf8"));
const js = readFileSync(resolve(here, "mechanism.js"), "utf8");
const look = { bg: "#0f1420", card: "#1a2233", border: "#3a4763", ink: "#f2f5fa", dim: "#9aa7bd", accent: "#5aa9ff", warn: "#ff8a5a", done: "#5fd39a",
               sans: '"PingFang TC", "Noto Sans TC", sans-serif', mono: '"SF Mono", Menlo, monospace', ...(spec.look || {}) };
mkdirSync(outDir, { recursive: true });
const browser = await launch();
const page = await browser.newPage();
await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
await page.setContent(`<body style="margin:0;background:${look.bg}"><canvas id="cv" width="1920" height="1080"></canvas><script>${js}</script></body>`);
const frames = rest.length ? rest.map(Number) : await page.evaluate((spec) =>
  [...new Set(spec.steps.flatMap((s) => { const d = Mech.stepFrames(s); return [s.at - 1, s.at + Math.round(d / 2), s.at + d + 8]; }))].sort((a, b) => a - b), spec);
for (const f of frames) {
  await page.evaluate((spec, f, look) => {
    const g = document.getElementById("cv").getContext("2d");
    g.fillStyle = look.bg; g.fillRect(0, 0, 1920, 1080);
    Mech.draw(g, spec, f, spec.rect || { x: 60, y: 120, w: 1800, h: 840 }, look, spec.alpha);
    g.fillStyle = look.dim; g.font = "24px monospace"; g.textBaseline = "top"; g.fillText("f " + f, 24, 20);
  }, spec, f, look);
  await page.screenshot({ path: `${outDir}/f${String(f).padStart(5, "0")}.png` });
}
await browser.close();
console.log(`${frames.length} 格 → ${outDir}`);
