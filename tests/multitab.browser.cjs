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
    browser = await chromium.launch(process.env.CHROMIUM_EXECUTABLE_PATH ? {executablePath: process.env.CHROMIUM_EXECUTABLE_PATH} : {});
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
  await start(B); await B.click('#quick-exit');  // 画面の下の帯（2026-12-07 から、先頭にもキーボード用の同じリンクがある）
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

test('仕事：上書きの確認を出したあとに別のタブがもう一度保存したら、古い確認では上書きせず確かめ直す（2026-12-06 点検）', async () => {
  const [ctx, A, B] = await twoTabs();
  await A.goto(SH()); await A.fill('#m_sagyo', '古い'); await A.click('#saveBtn');
  await B.goto(SH()); await B.click('#resumeOpen'); await B.fill('#m_sagyo', 'Bの1回目'); await B.click('#saveBtn');
  await settle(A);
  await A.fill('#m_sagyo', 'Aの書き足し'); await A.click('#saveBtn');
  assert.equal(await A.isVisible('#overwriteRow'), true, 'A に上書きの確認が出る');
  await B.fill('#m_sagyo', 'Bの2回目'); await B.click('#saveBtn');
  assert.equal(await shStored(B), 'Bの2回目');
  await A.click('#overwriteYes');
  assert.equal(await shStored(A), 'Bの2回目', '古い確認では、B のあとの保存を消さない');
  assert.equal(await A.isVisible('#overwriteRow'), true, '確かめ直す');
  assert.match(await A.textContent('#overwriteMsg'), /さらに新しく/);
  assert.equal(await A.inputValue('#m_sagyo'), 'Aの書き足し', 'A の画面の内容は残る');
  await A.click('#overwriteYes');
  assert.equal(await shStored(A), 'Aの書き足し', '確かめ直したうえでなら上書きできる');
  await ctx.close();
});

test('仕事：上書きの確認を出したあとに別のタブで消されたら、確認を押しても書かない（2026-12-06 点検）', async () => {
  const [ctx, A, B] = await twoTabs();
  await A.goto(SH()); await A.fill('#m_sagyo', '古い'); await A.click('#saveBtn');
  await B.goto(SH());
  await B.fill('#m_sagyo', 'Bの内容'); await B.click('#saveBtn');
  assert.equal(await B.isVisible('#overwriteRow'), true);
  await A.click('#saveDelete');
  await B.click('#overwriteYes');
  assert.equal(await shStored(B), null, '消された保存のあとに、確認だけで書かない');
  assert.equal(await B.isVisible('#overwriteRow'), false);
  assert.equal(await B.inputValue('#m_sagyo'), 'Bの内容', 'B の画面の内容は残る');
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

// ---- 削除と保存が交差したとき（2026-12-05 再レビュー M1） ----
// localStorage にはタブの間のロックがない（HTML Standard の Web Storage）。Chrome などは、タブごとに保存内容の写しを持ち、
// 別のタブの変更は少し遅れて届く。そのため「B が保存前に読んだ → A が消す → B が読んだ内容で書く」順が起こりうる。
// ここでは B の読み取りを A が消す前の写しに固定し（B 自身の書き込みは写しにも入る）、B への storage イベントを止めておいて、その順を作る。
// 知らせを止める受け口は、ページのプログラムより先に登録しておく必要がある（同じ window では登録順に呼ばれるため）
const HOLD_EVENTS = () => {
  window.__held = null;
  window.addEventListener('storage', e => {
    if (!window.__held || e.__replayed) return;
    e.stopImmediatePropagation();
    window.__held.push({key: e.key, oldValue: e.oldValue, newValue: e.newValue});
  }, true);
};
async function raceTabs() {
  const [ctx, A, B] = await twoTabs();
  await ctx.addInitScript(HOLD_EVENTS);
  return [ctx, A, B];
}
// 「すぐ閉じる」「記録を消して閉じる」の別の知らせ（BroadcastChannel）を止める。
// この知らせが B に先に届くと、B が自分で画面を空にしてしまい、「B が消す前の内容を書き戻す」形にならない
// （2026-12-28 の2回目の点検：家賃編の「すぐ閉じる」の回は、この知らせのために書き戻しにならず、世代の書き直しを外しても落ちなかった）
const NO_BROADCAST = () => { try { Object.defineProperty(window, 'BroadcastChannel', {value: undefined, configurable: true, writable: true}); } catch (e) {} };
async function freezeView(p) {
  await p.evaluate(() => {
    const orig = {get: Storage.prototype.getItem, set: Storage.prototype.setItem, remove: Storage.prototype.removeItem};
    const snap = new Map();
    for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); snap.set(k, orig.get.call(localStorage, k)); }
    const race = window.__race = {orig, snap, on: true};
    window.__held = [];
    Storage.prototype.getItem = function (k) { return race.on ? (snap.has(k) ? snap.get(k) : null) : orig.get.call(this, k); };
    Storage.prototype.setItem = function (k, v) { orig.set.call(this, k, v); if (race.on) snap.set(k, String(v)); };
    Storage.prototype.removeItem = function (k) { orig.remove.call(this, k); if (race.on) snap.delete(k); };
  });
}
// 写しを本物に戻し、止めていた知らせを届いた順に渡す（通知の遅れ）
async function releaseView(p) {
  await p.evaluate(() => {
    const race = window.__race; race.on = false;
    Storage.prototype.getItem = race.orig.get; Storage.prototype.setItem = race.orig.set; Storage.prototype.removeItem = race.orig.remove;
    const held = window.__held; window.__held = null;
    for (const h of held) { const e = new StorageEvent('storage', {...h, storageArea: localStorage, url: location.href}); e.__replayed = true; window.dispatchEvent(e); }
  });
}
const rawOf = (p, k) => p.evaluate(k => localStorage.getItem(k), k);

test('M1 お酒・ギャンブル：B が読んだ後に A が全部消し、A を閉じ、B が書いても、消した記録は次に開いたとき出てこない', async () => {
  for (const deliver of [true, false]) {
    const [ctx, A, B] = await raceTabs();
    await start(A); await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired'); await addReflection(A, 'calm');
    await start(B); await toSettings(B); await B.click('#load-records');
    await freezeView(B);
    await toSettings(A); await A.click('#delete-all'); await A.click('#confirm-delete');
    await A.close();
    await addReflection(B, 'lonely'); // B は消されたことを知らないまま、読んだ内容に足して書く
    if (deliver) { await releaseView(B); await settle(B); assert.equal(await B.locator('.record').count(), 0, 'B の画面からも消える'); }
    else await B.close();
    const C = await ctx.newPage(); await C.goto(SG()); await settle(C);
    const left = await storedFeelings(C);
    assert.ok(left === null || (!left.includes('tired') && !left.includes('calm')), `消した記録が保存に残っている（知らせ${deliver ? 'あり' : 'なし'}）: ${left}`);
    await start(C); await toSettings(C);
    assert.equal(await C.$('#load-records'), null, '読み込む記録はない');
    await ctx.close();
  }
});

test('M1 お酒・ギャンブル：B が読んだ後に A が1件消し、A を閉じ、B が書いても、その1件だけ戻らず、ほかは残る', async () => {
  const [ctx, A, B] = await raceTabs();
  await start(A); await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired'); await addReflection(A, 'calm');
  await start(B); await toSettings(B); await B.click('#load-records');
  await freezeView(B);
  await deleteReflection(A, '疲れている');
  await A.close();
  await addReflection(B, 'lonely');
  await B.close();
  const C = await ctx.newPage(); await C.goto(SG()); await settle(C);
  assert.deepEqual(((await storedFeelings(C)) || []).sort(), ['calm', 'lonely']);
  await ctx.close();
});

test('M1 家賃編：B が読んだ後に A が「全部消す」「すぐ閉じる」をしても、B の書き込みで消した内容は戻らない', async () => {
  for (const how of ['clear', 'exit']) {
    const [ctx, A, B] = await raceTabs();
    await ctx.addInitScript(NO_BROADCAST);  // 「すぐ閉じる」の回も、B が書き戻す形にする
    await A.goto(Y()); await A.fill('#city', '〇〇市'); await A.click('#saveBtn');
    await B.goto(Y()); assert.equal(await B.inputValue('#city'), '〇〇市');
    await freezeView(B);
    if (how === 'clear') { await A.click('#clearBtn'); await A.click('#clearYes'); }
    else { await A.click('#quickExit'); await A.waitForURL(/tenki\.jp/); }
    await A.close();
    await B.evaluate(() => document.getElementById('saveBtn').click()); // どの知らせも届く前の形
    await B.close();
    const C = await ctx.newPage(); await C.goto(Y()); await settle(C);
    assert.equal(await C.inputValue('#city'), '', how);
    const raw = await rawOf(C, Y_KEY);
    assert.ok(raw === null || !raw.includes('〇〇市'), `消した内容が保存に残っている（${how}）`);
    await ctx.close();
  }
});

test('M1 仕事：B が読んだ後に A が消し、A を閉じ、B が書いても、消した相談メモは開けない', async () => {
  for (const deliver of [true, false]) {
    const [ctx, A, B] = await raceTabs();
    await A.goto(SH()); await A.fill('#m_sagyo', '接客'); await A.click('#saveBtn');
    await B.goto(SH()); await B.click('#resumeOpen');
    await freezeView(B);
    await A.click('#saveDelete'); await A.close();
    await B.click('#saveBtn');
    if (deliver) { await releaseView(B); await settle(B); assert.equal(await B.inputValue('#m_sagyo'), ''); }
    else await B.close();
    const C = await ctx.newPage(); await C.goto(SH()); await settle(C);
    assert.equal(await C.isVisible('#resumeBox'), false, '続きを開く案内は出ない');
    const raw = await rawOf(C, SH_KEY);
    assert.ok(raw === null || !raw.includes('接客'), `消した相談メモが保存に残っている（知らせ${deliver ? 'あり' : 'なし'}）`);
    await ctx.close();
  }
});

// 2026-12-06 内部レビュー C-01：ページ内のリンク（#…）を押してから「すぐ閉じる」を押し、「戻る」を押しても、
// 暴力から離れたあと・家賃編に戻らない（ページ内のリンクが履歴を増やすと、置き換わるのは最後の1件だけになっていた）。
// 2026-12-06 本人の決定で若い人のページにも置いた（C-06）。
// 2026-12-07：緊急の案内を畳んだ行にして近道の「…の相談先 ↓」（#kinkyu）を外したので、そのリンクがなくなったページは近道のボタン（#tool-h・#iu）で確かめる。
for (const [page, link] of [['hanarete/', '#konseki'], ['hanarete/', '#tool-h'], ['yachin/', '#first'], ['wakamono/', '#tool-h'], ['wakamono/', '#denwa'],
  // 同じ日の本人の決定で、ほかの相談のページにも置いた（scripts/quick_exit.py）。型の違うページを1つずつ
  ['seikatsuhi/', '#tool-h'], ['seikatsuhi/', '#shokuhi'], ['seikatsuhogo/', '#kinkyu'], ['shitsugyo/', '#kinkyu'], ['shigoto/', '#tool-h'], ['byouki/', '#denwa'], ['sasaeru/denwa/', '#iu']]) {
  test(`内部レビュー C-01：${page} で ${link} を押してから すぐ閉じる → 戻る でこのページに戻らない`, async () => {
    const ctx = await browser.newContext();
    await ctx.route('**/*', route => {
      const u = route.request().url();
      if (u.startsWith(base)) return route.continue();
      if (u.startsWith('https://tenki.jp/')) return route.fulfill({status: 200, contentType: 'text/html', body: '<title>tenki</title>'});
      return route.abort();
    });
    const p = await ctx.newPage();
    await p.goto(base + '/unei.html');
    await p.goto(base + '/' + page);
    const before = await p.evaluate(() => history.length);
    await p.locator(`a[href="${link}"]`).first().evaluate(a => a.click());
    assert.equal(await p.evaluate(() => history.length), before, 'ページ内のリンクで履歴が増えた');
    assert.equal(await p.evaluate(() => location.hash), link);
    await p.locator('#quickExit').click();
    await p.waitForURL('https://tenki.jp/');
    await p.goBack();
    assert.ok(!p.url().includes(page), `戻ると ${p.url()} が開いた`);
    await ctx.close();
  });
}
// ---- 生活費編：届いた通知の番号ではなく、契約先の窓口を別に確認 ----
test('公共料金：公式窓口の確認が先にあり、停止前・停止後の文をコピーできる', async () => {
  const ctx = await browser.newContext({
    viewport: {width: 390, height: 844}, permissions: ['clipboard-read', 'clipboard-write'],
  });
  try {
    const p = await ctx.newPage();
    await p.goto(base + '/seikatsuhi/#kounetsu');
    const sec = p.locator('#kounetsu');
    const lead = await sec.locator('.today').innerText();
    assert.match(lead, /紙の請求書や「供給停止」などの通知/);
    assert.match(lead, /リンクや、そこに書かれた電話番号は使わず/);
    assert.match(lead, /公式サイトを自分で開くか、いつものアプリや紙の請求書/);
    assert.match(lead, /払う期限と止まる予定の日/);
    assert.match(lead, /支払いとは別に再開の申込みや再契約が必要か、いつ再開できるか/);
    for (const suffix of ['kounetsu', 'kounetsu_tomatta']) {
      const id = 'say_' + suffix;
      const expected = await sec.locator('#' + id).textContent();
      await sec.locator('[data-copy="' + id + '"]').click();
      await p.waitForFunction(async text => await navigator.clipboard.readText() === text, expected);
    }
    assert.match(await sec.locator('#say_kounetsu_tomatta').textContent(), /いつ再開できるか/);
    const food = sec.getByRole('link', {name: '今日・明日の食べ物やお金がない'});
    await food.click();
    assert.ok(await p.locator('#shokuhi .today').isVisible());
  } finally {
    await ctx.close();
  }
});
// ---- 緊急の行（2026-12-07 本人の指示：緊急の案内を、押すと開く行に畳む。scripts/urgent_fold.py） ----
for (const page of ['kosodate/', 'seikatsuhi/', 'hanarete/', 'sasaeru/denwa/', 'shitsugyo/']) {
  test(`緊急の行：${page} は最初は閉じていて、1回押すと110番が見える。#kinkyu で来ると全部開く。履歴は増えない`, async () => {
    const ctx = await browser.newContext({viewport: {width: 390, height: 844}});
    const p = await ctx.newPage();
    await p.goto(base + '/' + page);
    const before = await p.evaluate(() => history.length);
    assert.equal(await p.locator('details.urgent-fold[open]').count(), 0);
    assert.ok(await p.locator('details.urgent-fold').count() >= 2);
    assert.equal(await p.locator('#kinkyu a[href="tel:110"]').first().isVisible(), false);
    // 110番の入っている行を押す
    await p.locator('details.urgent-fold:has(a[href="tel:110"]) > summary').first().click();
    assert.equal(await p.locator('#kinkyu a[href="tel:110"]').first().isVisible(), true);
    assert.equal(await p.evaluate(() => history.length), before);
    await p.goto(base + '/' + page + '#kinkyu');
    await p.waitForFunction(() => [...document.querySelectorAll('details.urgent-fold')].every(d => d.open));
    await ctx.close();
  });
}
test('緊急の行：ほかのページから seikatsuhi/#nerubasho で来ると、その行だけが開く。スクリプトなしでも行が見える', async () => {
  const ctx = await browser.newContext({viewport: {width: 390, height: 844}});
  const p = await ctx.newPage();
  await p.goto(base + '/seikatsuhi/#nerubasho');
  await p.waitForFunction(() => document.getElementById('nerubasho').open);
  assert.equal(await p.locator('details.urgent-fold[open]').count(), 1);
  await ctx.close();
  const plain = await browser.newContext({viewport: {width: 390, height: 844}, javaScriptEnabled: false});
  const q = await plain.newPage();
  await q.goto(base + '/seikatsuhi/#nerubasho');
  const box = await q.locator('#nerubasho > summary').boundingBox();
  assert.ok(box && box.y > -5 && box.y < 844, 'スクリプトなしで、行き先の行が画面に入らない');
  await q.locator('#nerubasho > summary').click();
  assert.equal(await q.locator('#nerubasho a').first().isVisible(), true);
  await plain.close();
});
// ---- 病気・けが編：薬が切れそうなときから無料低額診療の費用・実施先へ ----
test('無料低額診療：服薬の案内から該当項目に移り、検索語と院外薬局の注意が読める', async () => {
  const ctx = await browser.newContext({viewport: {width: 390, height: 844}});
  try {
    const p = await ctx.newPage();
    await p.goto(base + '/byouki/#shunyu');
    assert.equal(await p.locator('#iryouhi').isVisible(), false);
    assert.match(await p.locator('#shunyu').innerText(), /かかっている病院や薬局に早めに伝え/);
    const handoff = p.locator('#shunyu a[href="#mutei"]');
    assert.equal(await handoff.count(), 1, '薬の案内から無料低額診療の項目に直接届く');
    await handoff.click();
    assert.equal(new URL(p.url()).hash, '#mutei');
    const row = p.locator('#iryouhi li:has(#mutei)');
    assert.equal(await row.isVisible(), true);
    assert.match(await row.innerText(), /市区町村名 無料低額診療事業/);
    assert.match(await row.innerText(), /都道府県名 無料低額診療事業/);
    assert.match(await row.innerText(), /病院の外の薬局で払う薬代は、ふつう減免されません/);
    await p.reload();
    assert.equal(await row.isVisible(), true, 'URLから開いても項目が隠れない');
  } finally {
    await ctx.close();
  }
  const plain = await browser.newContext({viewport: {width: 390, height: 844}, javaScriptEnabled: false});
  try {
    const p = await plain.newPage();
    await p.goto(base + '/byouki/#mutei');
    assert.equal(await p.locator('#mutei').isVisible(), true);
    assert.match(await p.locator('#iryouhi li:has(#mutei)').innerText(), /病院の外の薬局で払う薬代は、ふつう減免されません/);
  } finally {
    await plain.close();
  }
});
// ---- 生活保護費の追加給付：緊急と新規申請には手を加えず、別の折りたたみにする ----
test('追加給付：スマホ幅で開閉でき、スクリプトなしでは本文と厚労省リンクを読める', async () => {
  for (const javaScriptEnabled of [true, false]) {
    const ctx = await browser.newContext({viewport: {width: 390, height: 844}, javaScriptEnabled});
    try {
      const p = await ctx.newPage();
      await p.goto(base + '/seikatsuhogo/');
      const row = p.locator('#tsuika[data-disclosure]');
      assert.equal(await row.count(), 1, '追加給付は新規申請とは別の行');
      assert.ok(await p.locator('#kyou').isVisible());
      assert.ok(await p.locator('#kinkyu').isVisible());
      if (javaScriptEnabled) {
        assert.equal(await row.locator('.more-body').isVisible(), false);
        await row.getByRole('button').click();
        assert.equal(await row.getByRole('button').getAttribute('aria-expanded'), 'true');
      } else {
        assert.equal(await row.getByRole('button').count(), 0, '動かないボタンを残さない');
        assert.equal(await row.getByRole('heading', {level: 2}).count(), 1);
      }
      assert.ok(await row.locator('.more-body').isVisible());
      assert.equal(await row.locator('a[href="https://www.mhlw.go.jp/stf/newpage_75020.html"]').count(), 1);
      assert.equal(await row.locator('a[href="tel:0120179445"]').isVisible(), true);
      if (javaScriptEnabled) {
        await p.goto(base + '/seikatsuhogo/#tsuika');
        await p.reload();
        await p.waitForFunction(() => document.getElementById('tsuika-toggle').getAttribute('aria-expanded') === 'true');
        assert.ok(await row.getByRole('button').evaluate(el => document.activeElement === el));
      }
    } finally {
      await ctx.close();
    }
  }
});
// ---- 食料支援：一覧への導線と、表計算を開けない人向けの案内 ----
test('食料支援：スマホ幅で公式一覧へのリンクと検索語が見え、今日の相談先が先にある', async () => {
  const ctx = await browser.newContext({viewport: {width: 390, height: 844}});
  try {
    const p = await ctx.newPage();
    await p.goto(base + '/seikatsuhi/#shokuhi');
    const row = p.locator('#shokuhi .next-list > li').filter({hasText: '食べ物の支援（フードバンクなど）'});
    const link = row.getByRole('link', {name: /フードバンクの一覧/});
    assert.equal(await link.count(), 1, '出典欄ではなく食べ物の支援の行で一覧を開ける');
    assert.ok(await p.locator('#shokuhi .today').isVisible());
    assert.ok(await link.isVisible());
    assert.match(await row.innerText(), /市区町村名 食料支援.*市区町村名 フードパントリー/);
    assert.match(await row.innerText(), /行けば今日もらえるとは限りません/);
    assert.equal(await link.getAttribute('href'), 'https://www.maff.go.jp/j/syouan/access/index.html');
  } finally {
    await ctx.close();
  }
});
// ---- 削除の世代を書き込めないとき（2026-12-06 公開版レビュー 中3） ----
// 容量の模型：保存場所の全部のキーと値の文字数の合計が上限を超える書き込みは、QuotaExceededError で失敗する（特定のキーだけ失敗させるのではない）。
// 上限は「いまの使用量＋少し」にする。消す前の世代キーの書き込みは入らず、本体を消して空いたあとなら入る。
// all=true のときは、どの書き込みも失敗する（容量が別の道具でいっぱい、書き込みが拒まれる環境など）。
// spy=true のときは、localStorage への書き込み（入ったか、入らなかったか）と消す操作を、順に控える。控えは sessionStorage の test-ops に置く
// （ページは sessionStorage を使わない。同じタブなら、「すぐ閉じる」でよそへ移って戻ったあとも読める）。
async function nearlyFull(p, {all = false, slack = 8, spy = false} = {}) {
  await p.evaluate(({all, slack, spy}) => {
    const set = Storage.prototype.setItem, remove = Storage.prototype.removeItem;
    const used = s => { let n = 0; for (let i = 0; i < s.length; i++) { const k = s.key(i); n += k.length + (Storage.prototype.getItem.call(s, k) || '').length; } return n; };
    const limit = used(localStorage) + slack;
    const note = (store, line) => { if (spy && store === localStorage) set.call(sessionStorage, 'test-ops', (sessionStorage.getItem('test-ops') || '') + line + '\n'); };
    Storage.prototype.setItem = function (k, v) {
      const before = Storage.prototype.getItem.call(this, k);
      const after = used(this) - (before === null ? 0 : k.length + before.length) + k.length + String(v).length;
      if (all || after > limit) { note(this, `set ${k} fail`); throw new DOMException('quota', 'QuotaExceededError'); }
      note(this, `set ${k} ok`);
      return set.call(this, k, v);
    };
    if (spy) Storage.prototype.removeItem = function (k) { note(this, `remove ${k}`); return remove.call(this, k); };
  }, {all, slack, spy});
}

test('中3 仕事：保存場所がほぼいっぱいでも、消すと世代が変わり、B が古い内容を書き戻しても開けない', async () => {
  const [ctx, A, B] = await raceTabs();
  await A.goto(SH()); await A.fill('#m_sagyo', '削除する架空メモ'); await A.click('#saveBtn');
  await B.goto(SH()); await B.click('#resumeOpen');
  await freezeView(B);
  const epBefore = await rawOf(A, 'shigoto-memo-epoch-v1');
  await nearlyFull(A);
  await A.click('#saveDelete');
  assert.notEqual(await rawOf(A, 'shigoto-memo-epoch-v1'), epBefore, '世代が変わる（本体を消して空いたあとに書く）');
  await A.close();
  await B.click('#saveBtn'); await B.close();
  const C = await ctx.newPage(); await C.goto(SH()); await settle(C);
  assert.equal(await C.isVisible('#resumeBox'), false, '続きを開く案内は出ない');
  const raw = await rawOf(C, SH_KEY);
  assert.ok(raw === null || !raw.includes('削除する架空メモ'), '消した相談メモが保存に残っている');
  await ctx.close();
});

test('中3 仕事：世代をどうしても書けないときは、消したとだけ言わず、ほかの画面のことを伝える', async () => {
  const [ctx, A] = await twoTabs();
  await A.goto(SH()); await A.fill('#m_sagyo', '削除する架空メモ'); await A.click('#saveBtn');
  await nearlyFull(A, {all: true});
  await A.click('#saveDelete');
  const msg = await A.textContent('#status');
  assert.equal(await rawOf(A, SH_KEY), null, '本体は消える');
  assert.match(msg, /ほかに開いている画面/);
  assert.doesNotMatch(msg, /サイトのデータ|Cookie|閲覧データ/, 'サイトデータ全体の削除は勧めない');
  await ctx.close();
});

test('中3 家賃編：保存場所がほぼいっぱいでも、「全部消す」「すぐ閉じる」で世代が変わり、書き戻しで戻らない', async () => {
  for (const how of ['clear', 'exit']) {
    const [ctx, A, B] = await raceTabs();
    await ctx.addInitScript(NO_BROADCAST);  // 「すぐ閉じる」の回も、B が書き戻す形にする（空いたあとの世代の書き直しを、この回が見る）
    await A.goto(Y()); await A.fill('#city', '架空市'); await A.click('#saveBtn');
    await B.goto(Y()); assert.equal(await B.inputValue('#city'), '架空市');
    await freezeView(B);
    await nearlyFull(A);
    if (how === 'clear') { await A.click('#clearBtn'); await A.click('#clearYes'); }
    else { await A.click('#quickExit'); await A.waitForURL(/tenki\.jp/); }
    await A.close();
    await B.evaluate(() => document.getElementById('saveBtn').click());
    await B.close();
    const C = await ctx.newPage(); await C.goto(Y()); await settle(C);
    assert.equal(await C.inputValue('#city'), '', how);
    const raw = await rawOf(C, Y_KEY);
    assert.ok(raw === null || !raw.includes('架空市'), `消した内容が保存に残っている（${how}）`);
    await ctx.close();
  }
});

test('中3 家賃編：世代をどうしても書けないときは、ほかの画面のことを伝える', async () => {
  const [ctx, A] = await twoTabs();
  await A.goto(Y()); await A.fill('#city', '架空市'); await A.click('#saveBtn');
  await nearlyFull(A, {all: true});
  await A.click('#clearBtn'); await A.click('#clearYes');
  assert.equal(await rawOf(A, Y_KEY), null);
  const msg = await A.textContent('#status');
  assert.match(msg, /ほかに開いている画面/);
  assert.doesNotMatch(msg, /サイトのデータ|Cookie|閲覧データ/);
  await ctx.close();
});

test('中3 お酒・ギャンブル：保存場所がほぼいっぱいでも、全部消すと世代が変わり、書き戻しで戻らない', async () => {
  const [ctx, A, B] = await raceTabs();
  await start(A); await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired'); await addReflection(A, 'calm');
  await start(B); await toSettings(B); await B.click('#load-records');
  await freezeView(B);
  await nearlyFull(A);
  await toSettings(A); await A.click('#delete-all'); await A.click('#confirm-delete');
  await A.close();
  await addReflection(B, 'lonely'); await B.close();
  const C = await ctx.newPage(); await C.goto(SG()); await settle(C);
  const left = await storedFeelings(C);
  assert.ok(left === null || (!left.includes('tired') && !left.includes('calm')), `消した記録が保存に残っている: ${left}`);
  await ctx.close();
});

test('中3 お酒・ギャンブル：1件消すときの目印を書けなくても、記録を減らした保存のあとに書き、書き戻しで戻らない', async () => {
  const [ctx, A, B] = await raceTabs();
  await start(A); await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired'); await addReflection(A, 'calm');
  await start(B); await toSettings(B); await B.click('#load-records');
  await freezeView(B);
  await nearlyFull(A, {slack: 20});
  await deleteReflection(A, '疲れている');
  await A.close();
  await addReflection(B, 'lonely'); await B.close();
  const C = await ctx.newPage(); await C.goto(SG()); await settle(C);
  assert.ok(!((await storedFeelings(C)) || []).includes('tired'), '消した1件が戻っている');
  await ctx.close();
});

test('中3 お酒・ギャンブル：世代や目印をどうしても書けないときは、ほかの画面のことを伝える', async () => {
  const [ctx, A] = await twoTabs();
  await start(A); await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired'); await addReflection(A, 'calm');
  await nearlyFull(A, {all: true});
  await deleteReflection(A, '疲れている');
  let msg = await A.textContent('body');
  assert.match(msg, /ほかに開いている画面/, '1件');
  await toSettings(A); await A.click('#delete-all'); await A.click('#confirm-delete');
  assert.equal(await rawOf(A, SG_KEY), null);
  msg = await A.textContent('body');
  assert.match(msg, /ほかに開いている画面/, '全部');
  assert.doesNotMatch(msg, /サイトのデータ|Cookie|閲覧データ/);
  await ctx.close();
});

// ---- 削除の世代の値に、押した時刻を入れない（2026-12-28） ----
// 前は、値の先頭が「押した時刻を36進にした8文字」で、消したあとも端末に残る値から、押した時刻が読めた。
// 時計を止めたブラウザで何度も押し、残った値に時刻から作った部分がないことを確かめる（確かめ方は tests/epoch_helpers.js）。
// 時計を止めているので、値に時刻が入っていれば、どの値も同じ文字で始まり、ここで落ちる。
const {NEW_FORM, OLD_FORM_SAMPLE, assertNoClock, expectedEpoch} = require('./epoch_helpers.js');
// 止めた時計は、ページが初めて時計を読んだときから効く。押す前に一度読んで、押す時点で必ず止まっているようにする
// （お酒・ギャンブルの最初の画面は、押すまで時計を読まない。読まずに押すと、もう1つの時計 performance から作った値を見逃す）
const clockIsFixed = async p => assert.equal(await p.evaluate(() => Date.now()), FIXED, '時計が止まっている');
const FIXED = Date.UTC(2026, 10, 16, 1, 0, 0);
const Y_EPOCH = 'yachin-tsugi-no-ippo-epoch-v1', SG_EPOCH = 'recovery-step-epoch-v1', SH_EPOCH = 'shigoto-memo-epoch-v1';
async function fixedClockTab() {
  const [ctx, A, B] = await twoTabs();
  await B.close();
  await ctx.clock.setFixedTime(FIXED);  // Date.now() も new Date() も、この時刻を返す。タイマーは動く
  return [ctx, A];
}
const keysOf = p => p.evaluate(() => Object.keys(localStorage).sort());

test('世代の値 家賃編：一度も保存せずに「すぐ閉じる」「全部消す」を押しても、端末に残る値に時刻が入らない', async () => {
  const [ctx, A] = await fixedClockTab();
  const exits = [], clears = [];
  for (let i = 0; i < 8; i++) {
    await A.goto(Y());
    await clockIsFixed(A);
    if (i === 0) assert.deepEqual(await keysOf(A), [], '開いただけでは何も書かない');
    await A.click('#quickExit'); await A.waitForURL(/tenki\.jp/);
    await A.goto(Y());
    assert.deepEqual(await keysOf(A), [Y_EPOCH], '残るのは削除の世代だけ（保存していなくても、押すと残る）');
    exits.push(await rawOf(A, Y_EPOCH));
  }
  assertNoClock(exits, FIXED, '家賃編「すぐ閉じる」');
  await clockIsFixed(A);
  for (let i = 0; i < 8; i++) {
    await A.click('#clearBtn'); await A.click('#clearYes');
    clears.push(await rawOf(A, Y_EPOCH));
  }
  assertNoClock(clears, FIXED, '家賃編「全部消す」');
  await ctx.close();
});

test('世代の値 お酒・ギャンブル：一度も保存せずに「記録を消して閉じる」を押しても、端末に残る値に時刻が入らない。「保存オフ」「すべて削除」も同じ', async () => {
  const [ctx, A] = await fixedClockTab();
  const vals = [], offs = [], wipes = [];
  for (let i = 0; i < 8; i++) {
    await A.goto(SG());
    await clockIsFixed(A);
    if (i === 0) assert.deepEqual(await keysOf(A), [], '開いただけでは何も書かない');
    await A.click('#quick-exit'); await A.waitForURL(/tenki\.jp/);
    await A.goto(SG());
    assert.deepEqual(await keysOf(A), [SG_EPOCH], '残るのは削除の世代だけ（保存していなくても、押すと残る）');
    vals.push(await rawOf(A, SG_EPOCH));
  }
  assertNoClock(vals, FIXED, 'お酒・ギャンブル「記録を消して閉じる」');
  // 「保存オフ」「すべて削除」は、別の道（wipeStored）で世代を書く。そこだけに時刻が入っても、ここで落ちる
  await start(A); await clockIsFixed(A);
  for (let i = 0; i < 8; i++) {
    await toSettings(A); await A.check('#save-toggle'); await A.uncheck('#save-toggle');
    assert.deepEqual(await keysOf(A), [SG_EPOCH], '保存をオフにしたあとに残るのは削除の世代だけ');
    offs.push(await rawOf(A, SG_EPOCH));
  }
  assertNoClock(offs, FIXED, 'お酒・ギャンブル「保存オフ」');
  for (let i = 0; i < 8; i++) {
    await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired');
    await toSettings(A); await A.click('#delete-all'); await A.click('#confirm-delete');
    assert.deepEqual(await keysOf(A), [SG_EPOCH], 'すべて削除のあとに残るのは削除の世代だけ');
    wipes.push(await rawOf(A, SG_EPOCH));
  }
  assertNoClock(wipes, FIXED, 'お酒・ギャンブル「すべて削除」');
  await ctx.close();
});

test('世代の値 仕事：「保存した内容を消す」を押しても、端末に残る値に時刻が入らない', async () => {
  const [ctx, A] = await fixedClockTab();
  await A.goto(SH());
  await clockIsFixed(A);
  assert.deepEqual(await keysOf(A), [], '開いただけでは何も書かない');
  const vals = [], unsaved = [];
  for (let i = 0; i < 8; i++) {
    await A.click('#saveDelete');  // 一度も保存していなくても押せて、世代が残る
    assert.deepEqual(await keysOf(A), [SH_EPOCH], '保存していなくても、押すと削除の世代が残る');
    unsaved.push(await rawOf(A, SH_EPOCH));
  }
  assertNoClock(unsaved, FIXED, '仕事「保存した内容を消す」（保存なし）');
  for (let i = 0; i < 8; i++) {
    await A.fill('#m_sagyo', '架空のメモ' + i); await A.click('#saveBtn');
    await A.click('#saveDelete');
    assert.deepEqual(await keysOf(A), [SH_EPOCH], '消したあとに残るのは削除の世代だけ');
    vals.push(await rawOf(A, SH_EPOCH));
  }
  assertNoClock(vals, FIXED, '仕事「保存した内容を消す」');
  await ctx.close();
});

test('世代の値：前の形の値（時刻入り）が端末に残っていても、保存はそのまま読める。押すと、新しい形に替わり、前の保存の書き戻しは使わない', async () => {
  const [ctx, A] = await twoTabs();
  await A.goto(Y());
  await A.evaluate(([k, v]) => localStorage.setItem(k, v), [Y_EPOCH, OLD_FORM_SAMPLE]);
  await A.reload(); await A.fill('#city', '架空市'); await A.click('#saveBtn');
  const raw = await rawOf(A, Y_KEY);
  assert.equal(JSON.parse(raw).ep, OLD_FORM_SAMPLE);
  await A.reload();
  assert.equal(await A.inputValue('#city'), '架空市');
  assert.equal(await rawOf(A, Y_EPOCH), OLD_FORM_SAMPLE, '開いただけでは世代を書き換えない');
  await A.click('#quickExit'); await A.waitForURL(/tenki\.jp/);
  await A.goto(Y());
  assert.match(await rawOf(A, Y_EPOCH), NEW_FORM);
  await A.evaluate(([k, v]) => localStorage.setItem(k, v), [Y_KEY, raw]);  // 前の世代で書かれた保存が書き戻された
  await A.reload();
  assert.equal(await A.inputValue('#city'), '');
  assert.equal(await rawOf(A, Y_KEY), null, '使わずに消す');
  await ctx.close();
});

test('世代の値 お酒・ギャンブル：前の形の値（時刻入り）が端末に残っていても、開いただけでは書き換えず、保存した記録はそのまま読み込める。消すと、新しい形に替わる', async () => {
  const [ctx, A] = await twoTabs();
  await A.goto(SG());
  await A.evaluate(([k, v]) => localStorage.setItem(k, v), [SG_EPOCH, OLD_FORM_SAMPLE]);
  await start(A); await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired');
  const raw = await rawOf(A, SG_KEY);
  assert.equal(JSON.parse(raw).epoch, OLD_FORM_SAMPLE);
  await A.close();
  const C = await ctx.newPage(); await C.goto(SG()); await settle(C);
  // 開いたときに世代を書き換えると、この記録が古い世代として捨てられる（本人が残した記録が、開いただけで消える）
  assert.equal(await rawOf(C, SG_EPOCH), OLD_FORM_SAMPLE, '開いただけでは世代を書き換えない');
  assert.equal(await rawOf(C, SG_KEY), raw, '保存した記録もそのまま');
  await start(C); await toSettings(C); await C.click('#load-records');
  assert.deepEqual(await storedFeelings(C), ['tired'], '読み込める');
  assert.equal(await rawOf(C, SG_EPOCH), OLD_FORM_SAMPLE, '読み込んでも書き換えない');
  await toSettings(C); await C.click('#delete-all'); await C.click('#confirm-delete');
  assert.match(await rawOf(C, SG_EPOCH), NEW_FORM);
  await C.evaluate(([k, v]) => localStorage.setItem(k, v), [SG_KEY, raw]);  // 前の世代で書かれた保存が書き戻された
  const D = await ctx.newPage(); await D.goto(SG()); await settle(D);
  assert.equal(await rawOf(D, SG_KEY), null, '使わずに消す');
  await ctx.close();
});

// 値の長さは、前の形と同じ16文字にしてある。前の形の値がある端末で、保存場所がほぼいっぱいで、消して空けられる保存もないとき、
// 長い値では書けず、世代が変わらない（前の作りでは同じ長さの置き換えなので書けた）。2026-12-28 の点検で分かった
test('世代の値：保存場所がいっぱいで、前の形の値があり、保存がなくても、押すと新しい形に替わる（長さが同じなので、空きが要らない）', async () => {
  const quick = sel => async p => { await p.click(sel); await p.waitForURL(/tenki\.jp/); };
  for (const [name, url, key, press] of [
    ['家賃編「すぐ閉じる」', Y, Y_EPOCH, quick('#quickExit')],
    ['家賃編「全部消す」', Y, Y_EPOCH, async p => { await p.click('#clearBtn'); await p.click('#clearYes'); }],
    ['お酒・ギャンブル「記録を消して閉じる」', SG, SG_EPOCH, quick('#quick-exit')],
    ['仕事「保存した内容を消す」', SH, SH_EPOCH, async p => { await p.click('#saveDelete'); }],
  ]) {
    const [ctx, A] = await twoTabs();
    await A.goto(url());
    await A.evaluate(([k, v]) => localStorage.setItem(k, v), [key, OLD_FORM_SAMPLE]);
    await A.reload();
    await nearlyFull(A, {slack: 0});
    await press(A);
    await A.goto(url());
    assert.match(await rawOf(A, key), NEW_FORM, name);
    await ctx.close();
  }
});

// 2026-12-28 の2回目の点検で分かった、前からのテストの穴：「記録を消して閉じる」の、空いたあとの世代の書き直し（if(!ep)newEpoch）を外しても、落ちるテストがなかった。
// お酒・ギャンブルのページは、タブを2つ開いたままの形が GitHub 上で遅いので、タブは1つずつ開き、消す前の保存（消す前の記録を知っていた画面が書き戻す中身）は、取っておいた文字をそのまま書いて代える
test('中3 お酒・ギャンブル：保存場所がほぼいっぱいでも、「記録を消して閉じる」で世代が変わり、消す前の保存を書き戻しても使わない', async () => {
  const [ctx, A, B] = await twoTabs();
  await B.close();
  await start(A); await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired');
  const stale = await rawOf(A, SG_KEY), epBefore = await rawOf(A, SG_EPOCH);
  assert.ok(stale && stale.includes('tired'));
  await nearlyFull(A);
  await A.click('#quick-exit'); await A.waitForURL(/tenki\.jp/);
  await A.close();
  const C = await ctx.newPage(); await C.goto(SG()); await settle(C);
  const epAfter = await rawOf(C, SG_EPOCH);
  assert.ok(epAfter, '世代がない（記録を消して空いたあとに、書き直していない）');
  assert.notEqual(epAfter, epBefore, '世代が変わる（記録を消して空いたあとに書く）');
  await C.evaluate(([k, v]) => localStorage.setItem(k, v), [SG_KEY, stale]);  // 消す前の記録を知っていた画面が、あとから書き戻した
  await C.reload(); await settle(C);
  const left = await storedFeelings(C);
  assert.ok(left === null || !left.includes('tired'), `消した記録が保存に残っている: ${left}`);
  await start(C); await toSettings(C);
  assert.equal(await C.$('#load-records'), null, '読み込む記録はない');
  await ctx.close();
});

// 2026-12-28 の3回目の点検で分かったテストの穴：保存場所がほぼいっぱいのときは、1回目の世代の書き込みが入らず、保存の本体を消して空いたあとに
// もう一度書く（if (!ep) newEpoch()）。この道で書いた値の中身を見るテストがなく、ここだけに押した時刻を入れる変更を、どのテストも拾わなかった。
// 乱数の部品（crypto）が決まった8バイトを返すようにして、残った値が、その8バイトだけで決まる値と同じことを見る（時計は本物のまま。時刻が混ざれば、値が合わない）。
// あわせて、次の3つも見る（そのあとの確かめで分かった、すり抜ける形をふさぐ）。
// ・書いた順番：世代を書こうとして入らない → 保存の本体を消す → 世代を書き直して入る（この道を本当に通っていること。先に世代を変える順番を、5つの消し方で見ることにもなる）
// ・残るキーが世代のキーだけ（この道だけで、別のキーに時刻を書く変更）
// ・世代のキーがない端末と、短い値がある端末の両方（キーがあるときだけ時刻を入れる変更。短い値は新しい形でないので、足さない。だから期待する値は同じ）
// どちらの端末でも、1回目の書き込みは必ず入らない（空きは8文字。キーがなければ、キーの名前と値で38文字以上。短い値「abc」を16文字に替えるには13文字）。タブは1つずつ開く
const FIXED_BYTES = [1, 2, 3, 4, 5, 6, 7, 8];
const FIXED_CRYPTO = () => { Crypto.prototype.getRandomValues = function (a) { for (let i = 0; i < a.length; i++) a[i] = (i % 8) + 1; return a; }; };
test('世代の値：保存場所がほぼいっぱいで、空いたあとに書き直した値も、乱数だけで決まり、ほかのキーは残らない（5つの消し方）', async () => {
  const want = expectedEpoch(null, FIXED_BYTES), bad = [];
  assert.equal(expectedEpoch('abc', FIXED_BYTES), want);
  const quick = sel => async p => { await p.click(sel); await p.waitForURL(/tenki\.jp/); };
  const saveY = async p => { await p.goto(Y()); await p.fill('#city', '架空市'); await p.click('#saveBtn'); };
  const saveSG = async p => { await start(p); await toSettings(p); await p.check('#save-toggle'); await addReflection(p, 'tired'); };
  const saveSH = async p => { await p.goto(SH()); await p.fill('#m_sagyo', '架空のメモ'); await p.click('#saveBtn'); };
  for (const [name, url, epochKey, bodyKey, save, press] of [
    ['家賃編「全部消す」', Y, Y_EPOCH, Y_KEY, saveY, async p => { await p.click('#clearBtn'); await p.click('#clearYes'); }],
    ['家賃編「すぐ閉じる」', Y, Y_EPOCH, Y_KEY, saveY, quick('#quickExit')],
    ['お酒・ギャンブル「すべて削除」', SG, SG_EPOCH, SG_KEY, saveSG, async p => { await toSettings(p); await p.click('#delete-all'); await p.click('#confirm-delete'); }],
    ['お酒・ギャンブル「記録を消して閉じる」', SG, SG_EPOCH, SG_KEY, saveSG, quick('#quick-exit')],
    ['仕事「保存した内容を消す」', SH, SH_EPOCH, SH_KEY, saveSH, async p => { await p.click('#saveDelete'); }],
  ]) for (const seed of [null, 'abc']) {
    const label = `${name}・${seed === null ? '世代のキーがない端末' : '世代が短い値の端末'}`;
    const [ctx, A, B] = await twoTabs();
    await B.close();
    await ctx.addInitScript(FIXED_CRYPTO);
    if (seed !== null) { await A.goto(url()); await A.evaluate(([k, v]) => localStorage.setItem(k, v), [epochKey, seed]); }
    await save(A);
    assert.ok(await rawOf(A, bodyKey), `${label}：保存がある`);
    assert.equal(await rawOf(A, epochKey), seed, `${label}：消す前の世代`);
    await nearlyFull(A, {spy: true});
    await press(A);
    await A.goto(url());
    assert.equal(await rawOf(A, bodyKey), null, `${label}：保存の本体は消えている`);
    const ops = ((await A.evaluate(() => sessionStorage.getItem('test-ops'))) || '').split('\n').filter(o => o.startsWith(`set ${epochKey} `) || o === `remove ${bodyKey}`);
    const order = ops.slice(0, 3).join(' → ');
    if (order !== `set ${epochKey} fail → remove ${bodyKey} → set ${epochKey} ok`) bad.push(`${label}：書いた順番が違う（${ops.join(' → ')}）`);
    const keys = await keysOf(A), got = await rawOf(A, epochKey);
    if (keys.join() !== epochKey) bad.push(`${label}：世代のキーのほかに残っている（${keys.join()}）`);
    if (got !== want) bad.push(`${label}：値が ${got}`);
    await ctx.close();
  }
  assert.deepEqual(bad, [], `空いたあとに書き直した値は、乱数の8バイトだけで決まる値（${want}）のはず`);
});

// ---- 乱数が壊れた環境の模型（2026-12-28 の点検） ----
// 乱数がいつも同じ値を返すと、乱数だけで作った世代は、2回目に消したときに前と同じ値になり、消す前の内容を知っていた画面の書き戻しが使われてしまう
// （値に時刻が入っていた前の作りでは、時刻の部分が違うので起きなかった）。いまの世代に乱数を足す作りで、こういう環境でも世代が進むことを、
// 同じ端末で2回続けて消して確かめる。こういう乱数を返すブラウザが実際にあるかは、確かめていない（模型）。
// ここでは数を絞ってある：ページごとに模型を1つ、1回目は消すだけ、2回目（前と同じ値になりうるのは2回目から）に B の書き戻しを試す。
// 1回目と2回目は別の消し方にして、家賃編の「すぐ閉じる」のような、本物のブラウザでしか通らない道を通す。
// 2つの模型のどちらでも、何十回消しても世代が進むことは、単体のテスト（test_yachin.cjs・test_sake_gamble.cjs・test_shigoto.cjs の「乱数が壊れていて…」）が見ている。
// 絞った理由：本物のブラウザのテストは、GitHub 上では手元より何倍も遅い（模型2つ・消し方を全部通す形は、3本で約4分40秒かかった）。
// 公開の前に走る仕事には時間の上限があり、超えると公開が止まる（.github/workflows/update.yml）
const BROKEN_RANDOM = {
  zeroCrypto: () => { Crypto.prototype.getRandomValues = function (a) { return a; }; },  // crypto が何も書かない（全部0）
  stuckMath: () => { Object.defineProperty(window, 'crypto', {configurable: true, writable: true, value: undefined}); Math.random = () => 0.5; },  // crypto がなく Math.random がいつも同じ
};
async function brokenRandomContext(init) {
  const [ctx, A, B] = await raceTabs();
  await A.close(); await B.close();
  await ctx.addInitScript(init);
  await ctx.addInitScript(NO_BROADCAST);
  return ctx;
}
const assertTwoEpochs = (eps, label) => {
  for (const v of eps) assert.match(String(v), NEW_FORM, label);
  assert.notEqual(eps[0], eps[1], `2回目に消しても世代が変わらない（${label}）`);
};

test('乱数が壊れた模型 家賃編：「全部消す」のあと、同じ端末で「すぐ閉じる」で消しても、世代が変わり、B の書き戻しで消した内容は戻らない', async () => {
  const ctx = await brokenRandomContext(BROKEN_RANDOM.zeroCrypto), mark = '架空市';
  const P = await ctx.newPage();  // 1回目：消すだけ
  await P.goto(Y()); await P.click('#clearBtn'); await P.click('#clearYes');
  assert.doesNotMatch(await P.textContent('#status'), /防ぐ印を残せません/);
  const first = await rawOf(P, Y_EPOCH);
  await P.close();
  const A = await ctx.newPage(), B = await ctx.newPage();  // 2回目：B が読んだあとに A が消し、B が書き戻す
  await A.goto(Y()); await A.fill('#city', mark); await A.click('#saveBtn');
  await B.goto(Y()); assert.equal(await B.inputValue('#city'), mark);
  await freezeView(B);
  await A.click('#quickExit'); await A.waitForURL(/tenki\.jp/);
  await A.close();
  await B.evaluate(() => document.getElementById('saveBtn').click());
  await B.close();
  const C = await ctx.newPage(); await C.goto(Y()); await settle(C);
  assert.equal(await C.inputValue('#city'), '');
  const raw = await rawOf(C, Y_KEY);
  assert.ok(raw === null || !raw.includes(mark), '消した内容が保存に残っている');
  assertTwoEpochs([first, await rawOf(C, Y_EPOCH)], '家賃編');
  await ctx.close();
});

test('乱数が壊れた模型 お酒・ギャンブル：「記録を消して閉じる」のあと、同じ端末で「すべて削除」で消しても、世代が変わり、B の書き戻しで消した記録は戻らない', async () => {
  const ctx = await brokenRandomContext(BROKEN_RANDOM.zeroCrypto);
  const P = await ctx.newPage();  // 1回目：消すだけ
  await P.goto(SG()); await P.click('#quick-exit'); await P.waitForURL(/tenki\.jp/);
  await P.close();
  const A = await ctx.newPage(), B = await ctx.newPage();  // 2回目：B が読んだあとに A が消し、B が足して書く
  await start(A);
  const first = await rawOf(A, SG_EPOCH);
  await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired');
  await start(B); await toSettings(B); await B.click('#load-records');
  await freezeView(B);
  await toSettings(A); await A.click('#delete-all'); await A.click('#confirm-delete');
  assert.doesNotMatch(await A.textContent('#main'), /防ぐ印を残せません/);
  await A.close();
  await addReflection(B, 'lonely');  // B は消されたことを知らないまま、読んだ内容に足して書く
  await B.close();
  const C = await ctx.newPage(); await C.goto(SG()); await settle(C);
  const left = await storedFeelings(C);
  assert.ok(left === null || !left.includes('tired'), `消した記録が保存に残っている: ${left}`);
  assertTwoEpochs([first, await rawOf(C, SG_EPOCH)], 'お酒・ギャンブル');
  await ctx.close();
});

test('乱数が壊れた模型 仕事：「保存した内容を消す」のあと、同じ端末で続きの案内の「消す」で消しても、世代が変わり、B の書き戻しで消した相談メモは開けない', async () => {
  const ctx = await brokenRandomContext(BROKEN_RANDOM.stuckMath), mark = '架空のメモ';
  const P = await ctx.newPage();  // 1回目：消すだけ
  await P.goto(SH()); await P.click('#saveDelete');
  assert.doesNotMatch(await P.textContent('#status'), /防ぐ印を残せません/);
  const first = await rawOf(P, SH_EPOCH);
  await P.close();
  const A = await ctx.newPage(), B = await ctx.newPage();  // 2回目：B が読んだあとに A が消し、B が書き戻す
  await A.goto(SH()); await A.fill('#m_sagyo', mark); await A.click('#saveBtn');
  await B.goto(SH()); await B.click('#resumeOpen');
  await freezeView(B);
  await A.reload(); await A.click('#resumeDelete');  // 開き直すと出る、続きの案内の「消す」
  assert.doesNotMatch(await A.textContent('#status'), /防ぐ印を残せません/);
  await A.close();
  await B.click('#saveBtn');
  await B.close();
  const C = await ctx.newPage(); await C.goto(SH()); await settle(C);
  assert.equal(await C.isVisible('#resumeBox'), false, '続きを開く案内は出ない');
  const raw = await rawOf(C, SH_KEY);
  assert.ok(raw === null || !raw.includes(mark), '消した相談メモが保存に残っている');
  assertTwoEpochs([first, await rawOf(C, SH_EPOCH)], '仕事');
  await ctx.close();
});

// ---- 1件だけ消したときの目印（2026-12-28。運営者のページの「1件だけ消したときの印」の説明と、動きをそろえる）----
// 文字の照合（tests/test_marker_wording_20261228.py）では、目印を書く条件だけを変える書き換えを拾えないので、動きで見る
test('1件削除の目印：保存がオフなら書かない。保存がオンなら残り、世代を作る3つの操作で消える', async () => {
  const SG_TOMB = 'recovery-step-deleted-v1';
  // 保存オフ：1件記録して、1件消す → 何も残らない
  { const [ctx, A] = await twoTabs();
    await start(A); await addReflection(A, 'tired'); await deleteReflection(A, '疲れている');
    assert.deepEqual(await keysOf(A), [], '保存がオフのときは、1件消しても何も書かない');
    await ctx.close(); }
  // 保存オン：1件消すと目印が残り、3つの操作のどれでも消えて、世代だけが残る
  const ops = [
    ['記録を消して閉じる', async p => { await p.click('#quick-exit'); await p.waitForURL(/tenki\.jp/); await p.goto(SG()); }],
    ['保存オフ', async p => { await toSettings(p); await p.uncheck('#save-toggle'); }],
    ['すべて削除', async p => { await toSettings(p); await p.click('#delete-all'); await p.click('#confirm-delete'); }],
  ];
  for (const [name, op] of ops) {
    const [ctx, A] = await twoTabs();
    await start(A); await toSettings(A); await A.check('#save-toggle'); await addReflection(A, 'tired'); await addReflection(A, 'calm');
    await deleteReflection(A, '疲れている');
    assert.deepEqual(await keysOf(A), [SG_TOMB, SG_KEY], '保存がオンの間に1件消すと、目印が残る');
    await op(A);
    assert.deepEqual(await keysOf(A), [SG_EPOCH], name + '：目印は消えて、世代だけが残る');
    await ctx.close();
  }
});
