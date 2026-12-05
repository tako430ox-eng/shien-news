// 同じブラウザで2つのタブを開いたときの、保存・削除・「すぐ閉じる」の動きを、本物のブラウザ（Chromium）で確かめる。
// 2026-12-05 外部レビューの指摘1〜4・8（お酒・ギャンブル）と2（家賃編）を、指摘どおりの手順で再現したものが元になっている。
// 2つのタブの間の storage イベントは、本物のブラウザでないと起きないため、linkedom ではなくブラウザを使う。
//
// 部品：playwright-core（package.json で版を固定）。先に `npm ci --ignore-scripts` で入れる。
// ブラウザ：playwright-core と同じ版の Chromium があればそれを、なければ Google Chrome（GitHub Actions の ubuntu に入っている）を使う。
// MULTITAB_ROOT を渡すと、そのフォルダ（例：公開用に作ったサイト）のページで確かめる。既定は pages/（正本）。
const {test, before, after} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');

const ROOT = path.resolve(process.env.MULTITAB_ROOT || path.join(__dirname, '../pages'));
const SG_KEY = 'recovery-step-records-v1';
const Y_KEY = 'yachin-tsugi-no-ippo-v1';
let chromium, browser, server, base;

before(async () => {
  try {
    ({chromium} = require('playwright-core'));
  } catch (e) {
    if (e.code !== 'MODULE_NOT_FOUND') throw e;
    throw new Error('テスト用の部品 playwright-core が入っていません。リポジトリの直下で `npm ci --ignore-scripts` を実行してから、もう一度走らせてください。（ページの不具合ではありません）');
  }
  try {
    browser = await chromium.launch();
  } catch (first) {
    try {
      browser = await chromium.launch({channel: 'chrome'});
    } catch (second) {
      throw new Error('ブラウザを起動できませんでした（Chromium も Google Chrome も見つからない）。ページの不具合ではありません。\n' + first.message.split('\n')[0] + '\n' + second.message.split('\n')[0]);
    }
  }
  const types = {'.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png'};
  server = http.createServer((req, res) => {
    const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    let file = path.join(ROOT, rel);
    if (!file.startsWith(ROOT)) { res.writeHead(403); res.end(); return; }
    if (rel.endsWith('/')) file = path.join(file, 'index.html');
    fs.readFile(file, (err, body) => {
      if (err) { res.writeHead(404); res.end(); return; }
      res.writeHead(200, {'content-type': types[path.extname(file)] || 'application/octet-stream'});
      res.end(body);
    });
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  base = `http://127.0.0.1:${server.address().port}`;
});
after(async () => { await browser?.close(); server?.close(); });

// 1つのブラウザの中の2つのタブ（保存場所を共有する）。外への通信はしない。「すぐ閉じる」の行き先は空のページを返す
async function twoTabs() {
  const ctx = await browser.newContext();
  await ctx.route('**/*', route => {
    const u = route.request().url();
    if (u.startsWith(base)) return route.continue();
    if (u.startsWith('https://tenki.jp/')) return route.fulfill({status: 200, contentType: 'text/html', body: '<title>tenki</title>'});
    return route.abort();
  });
  return [ctx, await ctx.newPage(), await ctx.newPage()];
}
const settle = p => p.waitForTimeout(150); // 別のタブの storage イベントが届くのを待つ

// ---- お酒・ギャンブル ----
const SG = () => base + '/sake-gamble/';
async function start(p) {
  await p.goto(SG());
  await p.check('input[name=role][value=self]');
  await p.check('input[name=domain][value=alcohol]');
  await p.check('input[name=age][value=adult]');
  await p.click('#setup-form button[type=submit]');
}
async function toDashboard(p) { await p.evaluate(() => document.querySelector('.back[data-go=dashboard]')?.click()); }
async function toSettings(p) { await toDashboard(p); await p.click('[data-go=reflect]'); await p.click('button[data-go=settings]'); }
async function addReflection(p, feeling) {
  if (!(await p.$('#reflect-form'))) { await toDashboard(p); await p.click('[data-go=reflect]'); }
  await p.selectOption('#f-feeling', feeling);
  await p.click('#reflect-form button[type=submit]');
}
async function deleteReflection(p, label) {
  await p.evaluate(label => [...document.querySelectorAll('.record')].find(x => x.textContent.includes(label)).querySelector('[data-delete-record]').click(), label);
}
async function toMemo(p) { await toDashboard(p); await p.click('[data-go=consult]'); await p.click('#consult-form button[type=submit]'); }
const storedFeelings = p => p.evaluate(k => { const r = localStorage.getItem(k); return r === null ? null : JSON.parse(r).records.map(x => x.feeling); }, SG_KEY);
const one = (id, feeling) => ({id, date: '2026-12-04', role: 'self', domain: 'alcohol', feeling, trigger: 'skip', urge: 'skip', action: 'skip', result: 'skip', behavior: 'skip'});

test('指摘1：保存オフで設定画面を開いたまま、別のタブで保存されたら、読み込みを先に求める', async () => {
  const [ctx, A, B] = await twoTabs();
  await start(A); await toSettings(A);
  await start(B); await toSettings(B); await B.check('#save-toggle'); await addReflection(B, 'tired');
  await settle(A);
  assert.ok(await A.$('#load-records'), '読み込みのボタンが出る');
  assert.equal(await A.isEnabled('#save-toggle'), false, '読み込む前は保存をオンにできない');
  assert.deepEqual(await storedFeelings(A), ['tired']);
  await ctx.close();
});

test('指摘1：別のタブの保存をまだ知らない画面で保存をオンにしても、その記録を消さずにまとめる', async () => {
  const [ctx, A] = await twoTabs();
  await start(A); await addReflection(A, 'lonely'); await toSettings(A);
  // 同じタブで書き込むと storage イベントは届かない＝別のタブの保存を知らない状態
  await A.evaluate(([k, v]) => localStorage.setItem(k, v), [SG_KEY, JSON.stringify({version: 1, records: [one('other-1', 'tired')]})]);
  await A.click('#save-toggle');
  assert.deepEqual(await storedFeelings(A), ['tired', 'lonely']);
  assert.match(await A.textContent('#live-status'), /保存されていた記録も読み込み/);
  await ctx.close();
});

test('指摘1：保存データが読めない形なら、上書きせず保存はオフのまま', async () => {
  const [ctx, A] = await twoTabs();
  await start(A); await toSettings(A);
  await A.evaluate(k => localStorage.setItem(k, '{"broken'), SG_KEY);
  await A.click('#save-toggle');
  assert.equal(await A.evaluate(k => localStorage.getItem(k), SG_KEY), '{"broken');
  assert.equal(await A.isChecked('#save-toggle'), false);
  await ctx.close();
});

test('指摘3：別のタブで消された記録は、相談メモのプレビューにも印刷用にも残らず、ほかの選択は残る', async () => {
  const [ctx, A, B] = await twoTabs();
  await start(A); await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired'); await addReflection(A, 'calm');
  await start(B); await toSettings(B); await B.click('#load-records');
  await toMemo(A);
  for (const v of await A.$$eval('input[name=memo]', x => x.map(e => e.value).filter(v => v.startsWith('record-') || v === 'intro'))) await A.check(`input[name=memo][value="${v}"]`);
  assert.match(await A.textContent('#print-output'), /疲れている/);
  await addReflection(B, 'skip').catch(() => {}); // 振り返りの画面へ（何も選ばないので記録はしない）
  await deleteReflection(B, '疲れている');
  await settle(A);
  const printed = await A.textContent('#print-output');
  assert.doesNotMatch(printed, /疲れている/);
  assert.match(printed, /少し落ち着いている/);
  assert.match(printed, /相談したいです/);
  assert.equal(await A.textContent('#memo-preview'), printed, 'プレビューと印刷用は同じ');
  await ctx.close();
});

test('指摘3：別のタブで全部消されたら、印刷用は空になり印刷ボタンも押せない', async () => {
  const [ctx, A, B] = await twoTabs();
  await start(A); await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired');
  await start(B); await toSettings(B); await B.click('#load-records');
  await toMemo(A);
  const rec = (await A.$$eval('input[name=memo]', x => x.map(e => e.value))).find(v => v.startsWith('record-'));
  await A.check(`input[name=memo][value="${rec}"]`);
  await B.click('#delete-all'); await B.click('#confirm-delete');
  await settle(A);
  assert.equal(await A.textContent('#print-output'), '');
  const btn = await A.$('#print-memo');
  assert.ok(!btn || await btn.isDisabled());
  await ctx.close();
});

test('指摘4：別のタブで保存されても、入力途中の振り返りは消えず、そのまま記録できる', async () => {
  const [ctx, A, B] = await twoTabs();
  await start(A); await toSettings(A); await A.check('#save-toggle');
  await toDashboard(A); await A.click('[data-go=reflect]');
  await A.selectOption('#f-feeling', 'lonely'); await A.selectOption('#f-trigger', 'money'); await A.fill('#f-date', '2026-12-01');
  await start(B); await toSettings(B); await B.click('#load-records'); await addReflection(B, 'calm');
  await settle(A);
  assert.equal(await A.inputValue('#f-feeling'), 'lonely');
  assert.equal(await A.inputValue('#f-trigger'), 'money');
  assert.equal(await A.inputValue('#f-date'), '2026-12-01');
  assert.match(await A.textContent('main'), /少し落ち着いている/, '記録の一覧は新しくなる');
  await A.click('#reflect-form button[type=submit]');
  assert.deepEqual(await storedFeelings(A), ['calm', 'lonely']);
  await ctx.close();
});

test('指摘8：別のタブが古い内容で書き戻して、この画面で消した記録がよみがえったら、もう一度消す', async () => {
  const [ctx, A, B] = await twoTabs();
  await start(A); await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired'); await addReflection(A, 'calm');
  const before = await A.evaluate(k => localStorage.getItem(k), SG_KEY);
  await deleteReflection(A, '疲れている');
  await B.goto(SG());
  await B.evaluate(([k, v]) => localStorage.setItem(k, v), [SG_KEY, before]); // 消す前の内容での書き戻し
  await settle(A);
  assert.deepEqual(await storedFeelings(A), ['calm']);
  await ctx.close();
});

test('「記録を消して閉じる」は、保存していない別のタブの画面も消す', async () => {
  const [ctx, A, B] = await twoTabs();
  await start(A); await addReflection(A, 'tired');
  await start(B); await B.click('.js-quick-exit');
  await settle(A);
  assert.doesNotMatch(await A.textContent('main'), /疲れている/);
  assert.ok(await A.$('#setup-form'), '最初の画面に戻る');
  await ctx.close();
});

// ---- 家賃編 ----
const Y = () => base + '/yachin/';

test('指摘2：別のタブで「すぐ閉じる」が押されたら、このタブの内容も消え、保存しても復活しない', async () => {
  const [ctx, A, B] = await twoTabs();
  await A.goto(Y()); await A.fill('#city', '〇〇市'); await A.click('#saveBtn');
  await B.goto(Y());
  assert.equal(await B.inputValue('#city'), '〇〇市');
  await A.click('#quickExit'); await A.waitForURL(/tenki\.jp/);
  await settle(B);
  assert.equal(await B.inputValue('#city'), '');
  await B.click('#saveBtn'); await B.reload();
  assert.equal(await B.inputValue('#city'), '');
  await ctx.close();
});

test('指摘2：消されたことを知らせが届かなくても、保存のときに消される前の内容を書き戻さない', async () => {
  const [ctx, A] = await twoTabs();
  await A.goto(Y()); await A.fill('#city', '〇〇市'); await A.click('#saveBtn');
  await A.evaluate(k => localStorage.removeItem(k), Y_KEY); // 同じタブで消す＝storage イベントは届かない
  await A.click('#saveBtn');
  assert.equal(await A.evaluate(k => localStorage.getItem(k), Y_KEY), null);
  assert.equal(await A.inputValue('#city'), '');
  assert.match(await A.textContent('#status'), /別の画面で/);
  await ctx.close();
});

test('家賃編：保存していない別のタブも、「すぐ閉じる」で内容が消える', async () => {
  const [ctx, A, B] = await twoTabs();
  await A.goto(Y()); await A.fill('#city', '△△市');
  await B.goto(Y()); await B.click('#quickExit');
  await settle(A);
  assert.equal(await A.inputValue('#city'), '');
  await ctx.close();
});

test('家賃編：ふだんの保存と読み込みは変わらない', async () => {
  const [ctx, A] = await twoTabs();
  await A.goto(Y()); await A.fill('#city', '□□市'); await A.click('#saveBtn'); await A.click('#saveBtn');
  await A.reload();
  assert.equal(await A.inputValue('#city'), '□□市');
  await ctx.close();
});

// ---- 仕事を探す・学び直す（相談メモ。保存は「この端末に保存」を押したときだけ） ----
const SH = () => base + '/shigoto/';
const SH_KEY = 'shigoto-memo-v1';
const shStored = p => p.evaluate(k => { const r = localStorage.getItem(k); return r === null ? null : (JSON.parse(r).texts || {}).m_sagyo || ""; }, SH_KEY);

test('仕事：書いただけでは保存されず、押したときだけ残る。開いただけでは読み込まない', async () => {
  const [ctx, A, B] = await twoTabs();
  await A.goto(SH()); await A.fill('#m_sagyo', '接客');
  assert.equal(await shStored(A), null);
  await A.click('#saveBtn');
  assert.equal(await shStored(A), '接客');
  await B.goto(SH());
  assert.equal(await B.inputValue('#m_sagyo'), '', '自動では開かない');
  assert.equal(await B.isVisible('#resumeBox'), true, '続きを開く案内が出る');
  await B.click('#resumeOpen');
  assert.equal(await B.inputValue('#m_sagyo'), '接客');
  await ctx.close();
});

test('仕事：別のタブで消されたら、この画面も消え、保存を押しても復活しない', async () => {
  const [ctx, A, B] = await twoTabs();
  await A.goto(SH()); await A.fill('#m_sagyo', '接客'); await A.click('#saveBtn');
  await B.goto(SH()); await B.click('#resumeOpen');
  await A.click('#saveDelete');
  await settle(B);
  assert.equal(await B.inputValue('#m_sagyo'), '');
  assert.match(await B.textContent('#saveState'), /別の画面で/);
  await B.fill('#m_sagyo', '新しく書いた');
  await B.click('#saveBtn');
  assert.equal(await shStored(B), '新しく書いた', '消したあとに新しく書いた分は保存できる');
  await ctx.close();
});

test('仕事：知らせが届かなくても（同じタブで消えた形）、保存のときに消える前の内容を書き戻さない', async () => {
  const [ctx, A] = await twoTabs();
  await A.goto(SH()); await A.fill('#m_sagyo', '接客'); await A.click('#saveBtn');
  await A.evaluate(k => localStorage.removeItem(k), SH_KEY); // 同じタブなので storage イベントは来ない
  await A.click('#saveBtn');
  assert.equal(await shStored(A), null);
  assert.equal(await A.inputValue('#m_sagyo'), '');
  await ctx.close();
});

test('仕事：別のタブで新しく保存されたら、黙って上書きせず確かめる。やめれば新しい方が残る', async () => {
  const [ctx, A, B] = await twoTabs();
  await A.goto(SH()); await A.fill('#m_sagyo', '古い'); await A.click('#saveBtn');
  await B.goto(SH()); await B.click('#resumeOpen'); await B.fill('#m_sagyo', '新しい'); await B.click('#saveBtn');
  await settle(A);
  await A.fill('#m_sagyo', '古い画面で書き足し'); await A.click('#saveBtn');
  assert.equal(await A.isVisible('#overwriteRow'), true);
  assert.equal(await shStored(A), '新しい');
  await A.click('#overwriteNo');
  assert.equal(await shStored(A), '新しい');
  await A.click('#saveBtn'); await A.click('#overwriteYes');
  assert.equal(await shStored(A), '古い画面で書き足し', '確かめたうえでなら上書きできる');
  await ctx.close();
});

test('仕事：消すのはこのページの保存だけで、家賃編の保存は残る', async () => {
  const [ctx, A] = await twoTabs();
  await A.goto(Y()); await A.fill('#city', '〇〇市'); await A.click('#saveBtn');
  await A.goto(SH()); await A.fill('#m_sagyo', '接客'); await A.click('#saveBtn'); await A.click('#saveDelete');
  assert.equal(await shStored(A), null);
  assert.notEqual(await A.evaluate(k => localStorage.getItem(k), Y_KEY), null);
  await ctx.close();
});
