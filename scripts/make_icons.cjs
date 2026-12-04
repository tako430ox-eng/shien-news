// サイトのアイコン（assets/icons/）を assets/icons/icon.svg から作り直すスクリプト。
// 公開のたびには動かさない（できた画像をリポジトリに置く）。ロゴを変えたときだけ手で動かす：
//   node scripts/make_icons.cjs && python3 scripts/make_icons_ico.py
// 図柄は看板のロゴ（帆の舟、scripts/build.py の header）と同じ。色は tokens.css の --c-sign・--c-sign-ink・--c-sign-accent。
// Google 検索のアイコンは正方形・48px の倍数が勧められ、SVG は対象外なので PNG と ICO を作る。
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const dir = path.join(__dirname, "..", "assets", "icons");
const rounded = fs.readFileSync(path.join(dir, "icon.svg"), "utf8");
// ホーム画面用は角を丸めない（iPhone・Android が自分で形を切り抜くため）
const square = rounded.replace(' rx="10"', "");
const jobs = [
  ["icon-48.png", rounded, 48], ["icon-96.png", rounded, 96], ["icon-192.png", rounded, 192],
  ["icon-16.png", rounded, 16], ["icon-32.png", rounded, 32],
  ["apple-touch-icon.png", square, 180], ["icon-512.png", square, 512],
];
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 1 });
  for (const [name, svg, size] of jobs) {
    await page.setViewportSize({ width: size, height: size });
    const sized = svg.replace("<svg ", `<svg width="${size}" height="${size}" `);
    await page.setContent(`<html><body style="margin:0;background:transparent">${sized}</body></html>`);
    await page.locator("svg").screenshot({ path: path.join(dir, name), omitBackground: true });
  }
  await browser.close();
  console.log("made", jobs.map((j) => j[0]).join(" "));
})();
