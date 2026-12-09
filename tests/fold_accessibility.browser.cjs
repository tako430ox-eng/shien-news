// 折りたたみを本物の Chromium で点検する。AX tree はブラウザが支援技術に渡す情報であり、
// TalkBack / VoiceOver / NVDA が実際に何を読み上げ、見出し移動するかを試した結果ではない。
// 実機での確認手順は docs/review-fold-accessibility-20261208.md を参照。
//
// npm ci --ignore-scripts && node --test tests/fold_accessibility.browser.cjs
// MULTITAB_ROOT: 検査する生成済み site/（省略時は一時フォルダーに build.py で作る）。
// CHROMIUM_EXECUTABLE_PATH: 任意の Chromium 実行ファイル。省略時は Playwright の Chromium、次に Chrome。
// 外部への通信、電話発信、アンケート送信はしない。
const {test, before, after} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const http = require('node:http');
const path = require('node:path');
const {execFileSync} = require('node:child_process');

const FOLD_PAGES = [
  'byouki/', 'gaikoku/', 'hanarete/', 'korei/', 'kosodate/', 'seikatsuhi/',
  'shigoto/', 'shogai/', 'tatenaoshi/', 'wakamono/', 'shitsugyo/', 'seikatsuhogo/',
  'sasaeru/', 'sasaeru/oya-yachin/', 'sasaeru/seikatsuhogo/',
];
let browser, server, base, root, tmp;
const sessions = new WeakMap();

before(async () => {
  const {chromium} = require('playwright-core');
  if (process.env.MULTITAB_ROOT) root = path.resolve(process.env.MULTITAB_ROOT);
  else {
    tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'fold-accessibility-'));
    root = path.join(tmp, 'site');
    execFileSync('python3', [path.join(__dirname, '../scripts/build.py'), '--out', root], {stdio: ['ignore', 'ignore', 'inherit']});
  }
  if (process.env.CHROMIUM_EXECUTABLE_PATH) {
    browser = await chromium.launch({executablePath: process.env.CHROMIUM_EXECUTABLE_PATH});
  } else {
    try { browser = await chromium.launch(); }
    catch (first) {
      try { browser = await chromium.launch({channel: 'chrome'}); }
      catch (second) { throw new Error('Chromium を起動できません。CHROMIUM_EXECUTABLE_PATH で実行ファイルを指定できます。\n' + first.message.split('\n')[0] + '\n' + second.message.split('\n')[0]); }
    }
  }
  const types = {'.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png'};
  server = http.createServer((req, res) => {
    let rel;
    try { rel = decodeURIComponent(new URL(req.url, 'http://local').pathname); }
    catch { res.writeHead(400); res.end(); return; }
    let file = path.resolve(root, '.' + rel);
    if (file !== root && !file.startsWith(root + path.sep)) { res.writeHead(403); res.end(); return; }
    if (rel.endsWith('/')) file = path.join(file, 'index.html');
    fs.readFile(file, (err, body) => {
      if (err) { res.writeHead(404); res.end(); return; }
      res.writeHead(200, {'content-type': types[path.extname(file)] || 'application/octet-stream'});
      res.end(body);
    });
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  base = `http://127.0.0.1:${server.address().port}`;
});

after(async () => {
  await browser?.close();
  if (server) await new Promise(resolve => server.close(resolve));
  if (tmp) fs.rmSync(tmp, {recursive: true, force: true});
});

async function open(options = {}) {
  const ctx = await browser.newContext(options);
  await ctx.route('**/*', route => route.request().url().startsWith(base + '/') ? route.continue() : route.abort());
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', error => errors.push(error.message));
  p.on('console', message => {
    if (message.type() === 'error' && /Content Security Policy/i.test(message.text())) errors.push(message.text());
  });
  return {ctx, p, errors};
}

async function cdp(p) {
  if (!sessions.has(p)) sessions.set(p, await p.context().newCDPSession(p));
  return sessions.get(p);
}
async function axTree(p) {
  const {nodes} = await (await cdp(p)).send('Accessibility.getFullAXTree');
  return nodes.filter(n => !n.ignored);
}
async function axNode(p, selector) {
  const session = await cdp(p);
  const {root: doc} = await session.send('DOM.getDocument', {depth: 0});
  const {nodeId} = await session.send('DOM.querySelector', {nodeId: doc.nodeId, selector});
  assert.ok(nodeId, `要素がない: ${selector}`);
  const {node} = await session.send('DOM.describeNode', {nodeId});
  const {nodes} = await session.send('Accessibility.getPartialAXTree', {backendNodeId: node.backendNodeId, fetchRelatives: false});
  return nodes.find(n => n.backendDOMNodeId === node.backendNodeId);
}
const prop = (node, name) => node?.properties?.find(p => p.name === name)?.value?.value;
const focusIs = locator => locator.evaluate(el => el === document.activeElement);
const focusWithin = locator => locator.evaluate(el => el.contains(document.activeElement));
const control = (p, id) => p.locator('#' + id).getByRole('button').first();
async function panelFor(p, button) {
  const id = await button.getAttribute('aria-controls');
  assert.ok(id, '開閉ボタンには行き先がある');
  assert.equal(await p.locator('[id]').evaluateAll((els, id) => els.filter(el => el.id === id).length, id), 1, '開閉先の id は一意');
  return p.locator('#' + id);
}

test('対象15ページの閉じた行にも見出しのレベル・名前と、別の開閉ボタン・状態が AX tree に残る', async () => {
  const {ctx, p, errors} = await open();
  let checked = 0;
  try {
    for (const rel of FOLD_PAGES) {
      await p.goto(base + '/' + rel);
      const rows = await p.locator('main [data-disclosure]').evaluateAll(els => els.map(el => {
        const heading = [...el.children].find(x => /^H[2-4]$/.test(x.tagName));
        return {id: el.id, title: heading?.textContent.trim(), level: Number(heading?.tagName.slice(1))};
      }));
      assert.ok(rows.length > 0, `${rel}: 対象の行がない`);
      const tree = await axTree(p);
      for (const row of rows) {
        assert.ok(row.id && row.title && row.level, `${rel}: 見出しと id`);
        assert.ok(tree.some(n => n.role.value === 'heading' && n.name?.value === row.title && prop(n, 'level') === row.level), `${rel}#${row.id}: 見出し移動の情報がない`);
        const button = control(p, row.id);
        assert.equal(await button.count(), 1, `${rel}#${row.id}: ボタンは一つ`);
        assert.equal(await button.getAttribute('aria-expanded'), 'false', `${rel}#${row.id}: 閉じて始まる`);
        const node = await axNode(p, '#' + await button.getAttribute('id'));
        assert.equal(node.role.value, 'button', `${rel}#${row.id}: ボタンの role`);
        assert.equal(node.name.value, row.title, `${rel}#${row.id}: 名前は見出しと同じ`);
        assert.equal(prop(node, 'expanded'), false, `${rel}#${row.id}: AX の開閉状態`);
        assert.equal(await (await panelFor(p, button)).isVisible(), false, `${rel}#${row.id}: 本文は閉じている`);
        assert.equal(await button.evaluate(el => /^H[2-4]$/.test(el.parentElement.tagName) && !el.closest('summary')), true, `${rel}#${row.id}: 見出しをボタンの外に残す`);
        checked++;
      }
      assert.equal(await p.locator('main details.more > summary > :is(h2,h3,h4)').count(), 0, rel);
      assert.equal(await p.evaluate(() => document.activeElement === document.body), true, `${rel}: hash なしの初期表示ではフォーカスを奪わない`);
    }
    assert.ok(checked >= 40, `検査した行が少ない: ${checked}`);
    assert.deepEqual(errors, [], '例外や CSP による停止がある');
  } finally { await ctx.close(); }
});

test('Enter・Space で開閉し、AX の状態と本文の露出が連動する。フォーカスはボタンに残り、閉じた本文は Tab が飛ばす', async () => {
  const {ctx, p} = await open();
  try {
    await p.goto(base + '/byouki/');
    const button = control(p, 'denwa');
    const panel = await panelFor(p, button);
    const link = panel.locator('a').first();
    const selector = '#' + await panel.getAttribute('id') + ' a';
    assert.ok((await axNode(p, selector)).ignored, '閉じた本文のリンクは AX に公開しない');
    await button.focus();
    await p.keyboard.press('Enter');
    assert.equal(await button.getAttribute('aria-expanded'), 'true');
    assert.equal(prop(await axNode(p, '#' + await button.getAttribute('id')), 'expanded'), true);
    assert.ok(await panel.isVisible());
    assert.ok(await focusIs(button));
    assert.equal((await axNode(p, selector)).role.value, 'link');
    assert.equal((await axNode(p, selector)).ignored, false);
    await p.keyboard.press('Tab');
    assert.ok(await focusIs(link), '開いたあとの Tab は本文の先頭リンクへ');
    await p.keyboard.press('Shift+Tab');
    assert.ok(await focusIs(button));
    await p.keyboard.press('Space');
    assert.equal(await button.getAttribute('aria-expanded'), 'false');
    assert.equal(prop(await axNode(p, '#' + await button.getAttribute('id')), 'expanded'), false);
    assert.equal(await panel.isVisible(), false);
    assert.ok(await focusIs(button));
    await p.keyboard.press('Tab');
    assert.equal(await focusWithin(panel), false);
    assert.ok(await focusIs(control(p, 'tomatta')), '閉じた本文を飛ばして次の行へ');
  } finally { await ctx.close(); }
});

test('一つの行を開いても別の行を勝手に閉じず、期限の要点は閉じていても説明として伝わる', async () => {
  const {ctx, p} = await open();
  try {
    await p.goto(base + '/shitsugyo/');
    const first = control(p, 'tomatta-renraku');
    const deadline = control(p, 'tomatta-kettei');
    const described = await deadline.getAttribute('aria-describedby');
    assert.ok(described);
    const hint = p.locator('#' + described);
    assert.ok(await hint.isVisible());
    assert.match(await hint.textContent(), /3か月以内/);
    assert.match((await axNode(p, '#' + await deadline.getAttribute('id'))).description.value, /3か月以内/);
    await first.focus();
    await p.keyboard.press('Enter');
    await deadline.focus();
    await p.keyboard.press('Space');
    assert.equal(await first.getAttribute('aria-expanded'), 'true');
    assert.equal(await deadline.getAttribute('aria-expanded'), 'true');
    assert.ok(await focusIs(deadline));
  } finally { await ctx.close(); }
});

test('失業編の回答を選ぶと関連する本文が開く。本文内部の id が対象でも開き、質問のフォーカスを奪わない', async () => {
  const {ctx, p, errors} = await open();
  try {
    await p.goto(base + '/shitsugyo/');
    const insuranceQuestion = p.locator('#qd_kenpo > summary');
    await insuranceQuestion.focus();
    await p.keyboard.press('Enter');
    await p.locator('input[name="kenpo"][value="company"]').check();
    const company = control(p, 'kenpo-company');
    assert.equal(await company.getAttribute('aria-expanded'), 'true');
    assert.ok(await (await panelFor(p, company)).isVisible());
    assert.ok(await focusIs(insuranceQuestion), '答えた質問にフォーカスを残す');
    await insuranceQuestion.focus();
    await p.keyboard.press('Enter');
    await p.locator('input[name="kenpo"][value="kokuho"]').check();
    assert.equal(await control(p, 'kenpo-kokuho-fuyo').getAttribute('aria-expanded'), 'true');
    assert.equal(await company.getAttribute('aria-expanded'), 'true', '前に開いた説明は勝手に閉じない');
    // 会社都合の答えは行自身ではなく、中の #keigen が行き先。祖先の本文を開く必要がある。
    await p.goto(base + '/shitsugyo/');
    await p.locator('input[name="why"][value="company"]').check();
    assert.equal(await control(p, 'kenpo-company').getAttribute('aria-expanded'), 'true');
    assert.ok(await p.locator('#keigen').isVisible());
    assert.ok(await focusIs(p.locator('#qd_why > summary')));
    assert.deepEqual(errors, []);
  } finally { await ctx.close(); }
});

test('ページ内の近道と、同じ hash への再到達は行を開いてボタンにフォーカスし、履歴を増やさない', async () => {
  const {ctx, p} = await open();
  try {
    await p.goto(base + '/byouki/');
    const startHistory = await p.evaluate(() => history.length);
    const link = p.locator('.jumps a[href="#denwa"]');
    const button = control(p, 'denwa');
    for (let i = 0; i < 2; i++) {
      await link.focus();
      await p.keyboard.press('Enter');
      assert.ok(p.url().endsWith('#denwa'));
      assert.equal(await button.getAttribute('aria-expanded'), 'true');
      assert.ok(await focusIs(button));
      assert.equal(await p.evaluate(() => history.length), startHistory);
      await p.keyboard.press('Space');
      assert.equal(await button.getAttribute('aria-expanded'), 'false');
    }
  } finally { await ctx.close(); }
});

test('初回 URL・hashchange・閉じた本文内の id から来ても、対象を開き、フォーカスを行き先に置く', async () => {
  const {ctx, p, errors} = await open();
  try {
    await p.goto(base + '/byouki/#denwa');
    assert.equal(await control(p, 'denwa').getAttribute('aria-expanded'), 'true');
    assert.ok(await focusIs(control(p, 'denwa')));
    await p.evaluate(() => { location.hash = '#tomatta'; });
    await p.waitForFunction(() => document.activeElement?.id === 'tomatta-toggle');
    assert.equal(await control(p, 'tomatta').getAttribute('aria-expanded'), 'true');
    const panelId = await control(p, 'denwa').getAttribute('aria-controls');
    await p.goto(base + '/seikatsuhi/'); // 同じ文書内の hash 移動ではなく、閉じた初期状態から検査する。
    await p.goto(base + '/byouki/#' + panelId);
    assert.equal(await control(p, 'denwa').getAttribute('aria-expanded'), 'true');
    assert.ok(await p.locator('#' + panelId).isVisible());
    assert.ok(await focusWithin(p.locator('#denwa')), '本文内の id から来たときも対象の行にフォーカスがある');
    assert.deepEqual(errors, []);
  } finally { await ctx.close(); }
});

test('不正な percent escape の hash で例外を出さず、その後も開閉できる', async () => {
  const {ctx, p, errors} = await open();
  try {
    await p.goto(base + '/byouki/#%E0%A4%A');
    await p.evaluate(() => {
      const link = document.createElement('a');
      link.id = 'malformed-fragment-fixture';
      link.href = '#%';
      link.textContent = 'テスト用の不正なフラグメント';
      document.querySelector('main').prepend(link);
    });
    await p.locator('#malformed-fragment-fixture').focus();
    await p.keyboard.press('Enter');
    await control(p, 'denwa').focus();
    await p.keyboard.press('Space');
    assert.equal(await control(p, 'denwa').getAttribute('aria-expanded'), 'true');
    assert.deepEqual(errors, []);
  } finally { await ctx.close(); }
});

test('メニューは Tab・Enter・Space で操作でき、Escape で閉じて元のボタンへ戻る', async () => {
  const {ctx, p} = await open();
  try {
    await p.goto(base + '/byouki/');
    const menu = p.locator('[data-site-menu]');
    const nav = p.locator('#' + await menu.getAttribute('aria-controls'));
    await menu.focus();
    await p.keyboard.press('Enter');
    assert.equal(await menu.getAttribute('aria-expanded'), 'true');
    assert.ok(await nav.isVisible());
    await p.keyboard.press('Tab');
    assert.ok(await focusIs(nav.locator('summary').first()));
    const second = nav.locator('.site-menu-group').nth(1);
    const summary = second.locator('summary');
    await summary.focus();
    assert.equal(prop(await axNode(p, '.site-menu-group:nth-child(2) > summary'), 'expanded'), false);
    await p.keyboard.press('Space');
    assert.equal(prop(await axNode(p, '.site-menu-group:nth-child(2) > summary'), 'expanded'), true);
    assert.ok(await focusIs(summary));
    await p.keyboard.press('Tab');
    assert.ok(await focusIs(second.locator('a').first()));
    await p.keyboard.press('Escape');
    assert.equal(await nav.isVisible(), false);
    assert.equal(await menu.getAttribute('aria-expanded'), 'false');
    assert.ok(await focusIs(menu));
  } finally { await ctx.close(); }
});

test('Tab でメニューから本文へ出ると閉じ、移った先のフォーカスを保つ', async () => {
  const {ctx, p} = await open();
  try {
    await p.goto(base + '/byouki/');
    const menu = p.locator('[data-site-menu]');
    await menu.click();
    const nav = p.locator('#' + await menu.getAttribute('aria-controls'));
    const last = nav.locator('.site-menu-group').last().locator('summary');
    await last.focus();
    await p.keyboard.press('Tab');
    assert.equal(await nav.isVisible(), false);
    assert.equal(await focusWithin(nav), false);
    assert.equal(await focusIs(menu), false);
    assert.equal(await p.evaluate(() => document.activeElement === document.body), false);
    assert.ok(await p.locator(':focus').isVisible());
  } finally { await ctx.close(); }
});

test('Ctrl を押してメニューのリンクを別タブで開いたとき、元のメニューを閉じてフォーカスを隠さない', async () => {
  const {ctx, p} = await open();
  try {
    await p.goto(base + '/byouki/');
    const menu = p.locator('[data-site-menu]');
    await menu.click();
    const nav = p.locator('#' + await menu.getAttribute('aria-controls'));
    const link = nav.locator('.site-menu-group[open] a').first();
    await link.focus();
    const newPagePromise = ctx.waitForEvent('page');
    await link.click({modifiers: ['Control']});
    const newPage = await newPagePromise;
    await newPage.waitForLoadState('domcontentloaded');
    assert.equal(await menu.getAttribute('aria-expanded'), 'true');
    assert.ok(await nav.isVisible());
    assert.ok(await focusIs(link));
    assert.ok(await link.isVisible());
    assert.equal(p.url(), base + '/byouki/');
  } finally { await ctx.close(); }
});

test('緊急の入口は見出しとして公開され、native summary の開閉で連絡先が AX に現れる', async () => {
  const {ctx, p} = await open();
  try {
    await p.goto(base + '/seikatsuhi/');
    const heading = p.locator('#kinkyu').getByRole('heading', {level: 2});
    assert.match(await heading.textContent(), /緊急のとき/);
    assert.ok((await axTree(p)).some(n => n.role.value === 'heading' && /緊急のとき/.test(n.name?.value) && prop(n, 'level') === 2));
    const life = p.locator('#kinkyu details.urgent-fold').filter({has: p.locator('a[href="tel:110"]')});
    assert.equal(await life.count(), 1);
    const summary = life.locator('summary');
    const emergencyLink = life.locator('a[href="tel:110"]');
    assert.equal(await emergencyLink.isVisible(), false);
    await summary.focus();
    await p.keyboard.press('Enter');
    assert.ok(await emergencyLink.isVisible());
    assert.equal((await axNode(p, '#kinkyu a[href="tel:110"]')).role.value, 'link');
    assert.ok(await focusIs(summary));
    await p.keyboard.press('Space');
    assert.equal(await emergencyLink.isVisible(), false);
    assert.ok(await focusIs(summary));
  } finally { await ctx.close(); }
});

test('緊急案内への初回 hash は開閉状態とフォーカスをそろえる（全体・寝場所・内部の説明）', async () => {
  const {ctx, p, errors} = await open();
  try {
    await p.goto(base + '/seikatsuhi/#kinkyu');
    assert.ok(await focusIs(p.locator('#kinkyu').getByRole('heading', {level: 2})));
    assert.ok(await p.locator('#kinkyu details.urgent-fold').evaluateAll(ds => ds.length > 0 && ds.every(d => d.open)));
    assert.ok(await p.locator('#kinkyu a[href="tel:110"]').isVisible());
    await p.goto(base + '/byouki/'); // 前の #kinkyu で開いた状態を持ち越さず、初回到達を試す。
    await p.goto(base + '/seikatsuhi/#nerubasho');
    assert.ok(await p.locator('#nerubasho').evaluate(d => d.open));
    assert.ok(await focusIs(p.locator('#nerubasho > summary')));
    assert.equal(await p.locator('#kinkyu details.urgent-fold').evaluateAll(ds => ds.filter(d => d.open).length), 1);
    await p.goto(base + '/byouki/');
    await p.goto(base + '/seikatsuhi/#konseki');
    assert.ok(await p.locator('#konseki').isVisible());
    assert.ok(await focusIs(p.locator('#konseki')));
    assert.deepEqual(errors, []);
  } finally { await ctx.close(); }
});

test('今日の食べ物・寝場所の本文案内は閉じた行に入らず、見出しから引き続き見つけられる', async () => {
  const {ctx, p} = await open();
  try {
    for (const [rel, title] of [
      ['shitsugyo/', '決まるまでの食べ物や寝る場所がない'],
      ['seikatsuhogo/', '結果を待つ間に、今日の食べ物や寝る場所がない'],
      ['seikatsuhi/', '相談したが、今日の食べ物やお金がまだない'],
    ]) {
      await p.goto(base + '/' + rel);
      const heading = p.getByRole('heading', {name: title, exact: true});
      assert.ok(await heading.isVisible(), rel);
      assert.equal(await heading.evaluate(el => Boolean(el.closest('details, [data-disclosure]'))), false, rel);
      assert.ok((await axTree(p)).some(n => n.role.value === 'heading' && n.name?.value === title), rel);
    }
    await p.goto(base + '/seikatsuhi/#shokuhi');
    assert.ok(await p.locator('#shokuhi').isVisible(), '食べ物の場面への直リンクで本文が現れる');
    assert.ok(await p.locator('#shokuhi').getByRole('heading', {level: 2}).isVisible());
  } finally { await ctx.close(); }
});

test('JavaScript がないときは通常の見出しと本文を読み進められ、緊急の native details はキーボードで開ける', async () => {
  const {ctx, p} = await open({javaScriptEnabled: false});
  try {
    await p.goto(base + '/byouki/');
    const row = p.locator('#denwa');
    assert.equal(await row.getByRole('button').count(), 0, '動かないボタンを残さない');
    assert.ok(await row.getByRole('heading', {level: 2}).isVisible());
    assert.ok(await row.locator('.more-body').isVisible());
    assert.ok(await row.locator('a').first().isVisible());
    assert.equal((await axNode(p, '#denwa .more-body a')).role.value, 'link');
    const firstSummary = p.locator('#kinkyu details.urgent-fold > summary').first();
    const details = p.locator('#kinkyu details.urgent-fold').first();
    await firstSummary.focus();
    await p.keyboard.press('Enter');
    assert.ok(await details.evaluate(el => el.open));
    assert.ok(await focusIs(firstSummary));
    assert.equal(await p.locator('[data-site-menu]').isVisible(), false);
  } finally { await ctx.close(); }
});

test('印刷では本文・緊急・ページ下の行を開き、印刷後は各状態とフォーカスを復元する', async () => {
  const {ctx, p} = await open();
  try {
    await p.goto(base + '/byouki/');
    await control(p, 'tomatta').focus();
    await p.keyboard.press('Enter');
    const state = () => p.evaluate(() => ({
      buttons: [...document.querySelectorAll('[data-disclosure] button[aria-controls]')].map(b => [b.id, b.getAttribute('aria-expanded'), document.getElementById(b.getAttribute('aria-controls')).hidden]),
      details: [...document.querySelectorAll('details.urgent-fold, main details.more, details.foot-more')].map(d => d.open),
      focus: document.activeElement.id,
    }));
    const before = await state();
    await p.evaluate(() => window.dispatchEvent(new Event('beforeprint')));
    const print = await state();
    assert.ok(print.buttons.every(([, expanded, hidden]) => expanded === 'true' && !hidden));
    assert.ok(print.details.every(Boolean));
    await p.evaluate(() => window.dispatchEvent(new Event('afterprint')));
    assert.deepEqual(await state(), before);
  } finally { await ctx.close(); }
});

test('失業編の印刷は native と見出し付きの行を一緒に開き、質問も含めて印刷前の状態へ戻す', async () => {
  const {ctx, p} = await open();
  try {
    await p.goto(base + '/shitsugyo/');
    await p.locator('#menjo > summary').focus();
    await p.keyboard.press('Enter');
    await control(p, 'kenpo-company').focus();
    await p.keyboard.press('Enter');
    const state = () => p.evaluate(() => ({
      details: [...document.querySelectorAll('details')].map(d => ({id: d.id, open: d.open})),
      rows: [...document.querySelectorAll('[data-disclosure] button[aria-controls]')].map(b => ({id: b.id, expanded: b.getAttribute('aria-expanded'), hidden: document.getElementById(b.getAttribute('aria-controls')).hidden})),
      focus: document.activeElement.id,
    }));
    const before = await state();
    assert.ok(before.details.some(d => d.open) && before.details.some(d => !d.open), 'native の開いた行と閉じた行を両方検査');
    assert.ok(before.rows.some(r => r.hidden) && before.rows.some(r => !r.hidden), '見出し付きの開いた行と閉じた行を両方検査');
    await p.evaluate(() => window.dispatchEvent(new Event('beforeprint')));
    assert.ok(await p.locator('details.urgent-fold, main details.more, details.foot-more').evaluateAll(ds => ds.every(d => d.open)));
    assert.ok((await state()).rows.every(r => r.expanded === 'true' && !r.hidden));
    await p.evaluate(() => window.dispatchEvent(new Event('afterprint')));
    assert.deepEqual(await state(), before, '失業編固有の処理で共通の復元を上書きしない');
  } finally { await ctx.close(); }
});

test('古いお知らせとページ下は native details のまま操作でき、印刷後も元の開閉状態に戻る', async () => {
  const {ctx, p} = await open();
  try {
    await p.goto(base + '/talk.html');
    const older = p.locator('details#older');
    assert.equal(await older.count(), 1);
    const summary = older.locator('summary');
    const firstCard = older.locator('.card').first();
    assert.equal(await firstCard.isVisible(), false);
    await summary.focus();
    await p.keyboard.press('Enter');
    assert.ok(await firstCard.isVisible());
    assert.equal(prop(await axNode(p, '#older > summary'), 'expanded'), true);
    await p.keyboard.press('Space');
    assert.equal(await firstCard.isVisible(), false);
    await p.evaluate(() => window.dispatchEvent(new Event('beforeprint')));
    assert.ok(await firstCard.isVisible());
    await p.evaluate(() => window.dispatchEvent(new Event('afterprint')));
    assert.equal(await firstCard.isVisible(), false);
    assert.ok(await focusIs(summary));
    await p.goto(base + '/byouki/');
    const foot = p.locator('details.foot-more');
    const footSummary = foot.locator('summary');
    await footSummary.focus();
    await p.keyboard.press('Space');
    assert.ok(await foot.locator('a').first().isVisible());
    await p.keyboard.press('Tab');
    assert.ok(await focusWithin(foot));
  } finally { await ctx.close(); }
});

test('話し合い・その他の古いお知らせは件数を示す native details で、開閉に伴う日付見出しの AX 公開と深リンクを保つ', async t => {
  const {ctx, p, errors} = await open();
  try {
    for (const rel of ['talk.html', 'other.html']) {
      await p.goto(base + '/' + rel);
      const older = p.locator('#older');
      if (!(await older.count())) {
        // 新着データが少ない、または全件が同じ日のときは、build.py が折りたたみを作らない。
        // 全記事が表示される分岐を検査した後、実際の生成器に35日分のテストデータを渡して開閉も検査する。
        // データファイルや生成済み site は変えず、このブラウザのローカル応答だけを差し替える。
        assert.ok(await p.locator('main .card').evaluateAll(cards => cards.every(card => card.getClientRects().length > 0)), rel);
        const fixture = execFileSync('python3', ['-c', `
import sys
from pathlib import Path
from datetime import date, timedelta
sys.path.insert(0, str(Path(sys.argv[1]) / 'scripts'))
import build
site = build.Site(Path(sys.argv[1]) / 'data')
group = 'other' if sys.argv[2] == 'other.html' else 'talk'
kind = next(k['id'] for k in site.rules['kinds'] if k.get('group') == group)
items = []
for i in range(35):
    day = (date(2026, 12, 8) - timedelta(days=i)).isoformat()
    items.append(dict(id='fold-fixture-' + str(i), kind=kind, topics=[], source='fixture',
                      source_name='テスト資料', title='古い一覧の検査記事' + str(i + 1),
                      url='https://example.invalid/fold/' + str(i), published=day,
                      first_seen=day + 'T00:00:00+09:00'))
setattr(site, group, items)
html = site.page_other() if group == 'other' else site.page_talk()
html = html.replace(build.CSP_META, '<meta http-equiv="Content-Security-Policy" content="' + build.csp(build.script_hashes(html)) + '">', 1)
print(html)
`, path.resolve(__dirname, '..'), rel], {encoding: 'utf8'});
        await p.route(base + '/' + rel, route => route.fulfill({status: 200, contentType: 'text/html; charset=utf-8', body: fixture}));
        await p.reload();
        assert.equal(await older.count(), 1, `${rel}: 実際の生成器がテストデータの古い分を畳む`);
        t.diagnostic(`${rel}: 実データの全記事表示を検査後、既存生成器の35件のテストデータで #older の開閉・AX・深リンク・印刷を検査。`);
      }
      assert.equal(await older.evaluate(el => el.tagName), 'DETAILS', `${rel}: native details を維持する`);
      assert.equal(await older.getAttribute('data-disclosure'), null, `${rel}: 見出し付き行へ機械置換しない`);
      const summary = older.locator(':scope > summary');
      const name = (await summary.textContent()).trim();
      const match = name.match(/^もっと前のお知らせ（(\d+)件）を見る$/);
      assert.ok(match, `${rel}: 行を開く前に件数が分かる`);
      assert.equal(Number(match[1]), await older.locator('.card').count(), `${rel}: 表示件数と中の記事数`);
      assert.equal((await axNode(p, '#older > summary')).name.value, name, `${rel}: 件数込みの操作名を AX に渡す`);
      const dayTitles = await older.locator('h2.day').allTextContents();
      assert.ok(dayTitles.length > 0, `${rel}: 日付見出しを含む`);
      assert.equal(await older.evaluate(el => el.open), false, `${rel}: 閉じて始まる`);
      assert.equal(prop(await axNode(p, '#older > summary'), 'expanded'), false, rel);
      assert.ok((await axNode(p, '#older h2.day')).ignored, `${rel}: 閉じた中の日付を AX に出さない`);
      await summary.focus();
      await p.keyboard.press('Enter');
      assert.equal(prop(await axNode(p, '#older > summary'), 'expanded'), true, rel);
      const shown = await axTree(p);
      for (const day of dayTitles) {
        assert.ok(shown.some(n => n.role.value === 'heading' && n.name?.value === day && prop(n, 'level') === 2), `${rel}: ${day} が見出しとして現れる`);
      }
      await p.keyboard.press('Space');
      assert.equal(await older.evaluate(el => el.open), false, rel);
      assert.equal(prop(await axNode(p, '#older > summary'), 'expanded'), false, rel);
      assert.ok(await focusIs(summary), `${rel}: 閉じても操作行にフォーカスを残す`);
      assert.ok((await axNode(p, '#older h2.day')).ignored, `${rel}: 閉じたら内部見出しを再び除外する`);
      await p.evaluate(() => window.dispatchEvent(new Event('beforeprint')));
      assert.ok(await older.evaluate(el => el.open), `${rel}: 印刷時は古い分も出す`);
      await p.evaluate(() => window.dispatchEvent(new Event('afterprint')));
      assert.equal(await older.evaluate(el => el.open), false, `${rel}: 印刷後は元に戻る`);
      await p.goto(base + '/byouki/');
      await p.goto(base + '/' + rel + '#older');
      assert.ok(await older.evaluate(el => el.open), `${rel}: 別文書からの深リンクで開く`);
      assert.ok(await focusIs(summary), `${rel}: 深リンクのフォーカスは summary`);
      assert.equal(prop(await axNode(p, '#older > summary'), 'expanded'), true, rel);
    }
    assert.deepEqual(errors, []);
  } finally { await ctx.close(); }
});

// ---- 2026-12-09 取り込み時の追加：native details にあった動きを保つ ----
test('閉じた本文はページ内検索の対象に残り（hidden="until-found"）、見つかったらボタンの状態も「開いた」になる。閉じた行に線や余白を残さない', async () => {
  const {ctx, p, errors} = await open({viewport: {width: 390, height: 844}});
  try {
    await p.goto(base + '/seikatsuhogo/');
    const button = control(p, 'kuruma');
    const panel = await panelFor(p, button);
    if (!await p.evaluate(() => 'onbeforematch' in document.documentElement)) {
      assert.equal(await panel.getAttribute('hidden'), '', '対応しないブラウザでは普通の hidden');
      return;
    }
    assert.equal(await panel.getAttribute('hidden'), 'until-found');
    assert.equal(await panel.evaluate(el => el.getBoundingClientRect().height), 0, '閉じた本文は高さ 0');
    // 検索バーは自動操作できないので、同じ仕組み（beforematch）で開く「文を指すリンク」で確かめる。
    const phrase = await panel.locator('p, li').first().evaluate(el => el.textContent.trim().split('、')[1]);
    assert.ok(phrase && phrase.length > 4, phrase);
    await p.evaluate(phrase => {
      const a = document.createElement('a');
      a.id = 'find-probe'; a.textContent = '検索の代わり'; a.href = '#:~:text=' + encodeURIComponent(phrase);
      document.querySelector('main').prepend(a);
    }, phrase);
    await p.locator('#find-probe').click();
    await p.waitForFunction(() => document.getElementById('kuruma-toggle').getAttribute('aria-expanded') === 'true');
    assert.equal(await panel.getAttribute('hidden'), null);
    assert.ok(await panel.isVisible());
    assert.equal(prop(await axNode(p, '#kuruma-toggle'), 'expanded'), true);
    assert.equal(await control(p, 'mochiie').getAttribute('aria-expanded'), 'false', 'ほかの行は開かない');
    assert.deepEqual(errors, []);
  } finally { await ctx.close(); }
});

test('2行目の要点を押しても開閉する（押せる広さは今までの行と同じ）。ボタンの名前には要点を入れない', async () => {
  const {ctx, p} = await open({viewport: {width: 390, height: 844}});
  try {
    await p.goto(base + '/seikatsuhogo/');
    const button = control(p, 'kuruma');
    const panel = await panelFor(p, button);
    await p.locator('#kuruma-key').click();
    assert.equal(await button.getAttribute('aria-expanded'), 'true');
    assert.ok(await panel.isVisible());
    await p.locator('#kuruma-key').click();
    assert.equal(await button.getAttribute('aria-expanded'), 'false');
    assert.equal(await panel.isVisible(), false);
    assert.equal((await axNode(p, '#kuruma-toggle')).name.value, '車を持っている');
    // 要点はボタンのすぐ下（すき間は 4px 以内）
    const gap = await p.evaluate(() => document.getElementById('kuruma-key').getBoundingClientRect().top - document.getElementById('kuruma-toggle').getBoundingClientRect().bottom);
    assert.ok(gap >= 0 && gap <= 4, 'すき間 ' + gap);
  } finally { await ctx.close(); }
});

test('印刷のスタイルでは、閉じた本文（until-found）も中身と左の線が出る', async () => {
  const {ctx, p} = await open({viewport: {width: 390, height: 844}});
  try {
    await p.goto(base + '/seikatsuhogo/');
    await p.emulateMedia({media: 'print'});
    const panel = await panelFor(p, control(p, 'kuruma'));
    const box = await panel.evaluate(el => ({h: el.getBoundingClientRect().height, cv: getComputedStyle(el).contentVisibility, border: getComputedStyle(el).borderLeftWidth}));
    assert.ok(box.h > 50, JSON.stringify(box));
    assert.equal(box.cv, 'visible');
    assert.equal(box.border, '4px');
  } finally { await ctx.close(); }
});
