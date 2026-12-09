// 「すぐ閉じる」を、公開する全部のページで本物のブラウザ（Chromium）を使って確かめる（2026-12-07、docs/review-20261207-quick-exit.md）。
// 外部の報告書の5章の試験のうち、ここで実行できるもの：複数のページを渡ったあとの「戻る」、移る先の応答が遅い・届かないときの表示、
// 保存した内容の残り方、キーボードでの届き方、送り元の情報、スクリプトが動かないとき、幅320pxと文字2倍。
// 実機（iOS Safari・Android Chrome）、読み上げ、ブラウザの履歴の一覧やタブの復元は、ここでは確かめられない。
//
// 新着の一覧など build.py が作るページも対象なので、公開用に作ったサイトで確かめる。
// MULTITAB_ROOT を渡すとそのフォルダを使い、なければここで `python3 scripts/build.py` を走らせて作る。
const {test, before, after} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const http = require('node:http');
const path = require('node:path');
const {execFileSync} = require('node:child_process');

const EXIT = 'https://tenki.jp/';
const SG_KEY = 'recovery-step-records-v1';
const Y_KEY = 'yachin-tsugi-no-ippo-v1';
const SH_KEY = 'shigoto-memo-v1';
let chromium, browser, server, base, ROOT, PAGES = [], tmp = null;

function listPages(dir, rel = '') {
  let out = [];
  for (const f of fs.readdirSync(path.join(dir, rel), {withFileTypes: true})) {
    const r = rel ? rel + '/' + f.name : f.name;
    if (f.isDirectory()) { if (f.name !== 'assets') out = out.concat(listPages(dir, r)); }
    else if (f.name.endsWith('.html') && !/^google[0-9a-f]+\.html$/.test(f.name)) out.push(r.endsWith('index.html') ? r.slice(0, -'index.html'.length) : r);
  }
  return out.sort();
}

before(async () => {
  try { ({chromium} = require('playwright-core')); } catch (e) {
    if (e.code !== 'MODULE_NOT_FOUND') throw e;
    throw new Error('テスト用の部品 playwright-core が入っていません。リポジトリの直下で `npm ci --ignore-scripts` を実行してから、もう一度走らせてください。（ページの不具合ではありません）');
  }
  if (process.env.MULTITAB_ROOT) ROOT = path.resolve(process.env.MULTITAB_ROOT);
  else {
    tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'quick-exit-site-'));
    ROOT = path.join(tmp, 'site');
    execFileSync('python3', [path.join(__dirname, '../scripts/build.py'), '--out', ROOT], {stdio: ['ignore', 'ignore', 'inherit']});
  }
  PAGES = listPages(ROOT);
  try { browser = await chromium.launch(process.env.CHROMIUM_EXECUTABLE_PATH ? {executablePath: process.env.CHROMIUM_EXECUTABLE_PATH} : {}); } catch (first) {
    try { browser = await chromium.launch({channel: 'chrome'}); } catch (second) {
      throw new Error('ブラウザを起動できませんでした（Chromium も Google Chrome も見つからない）。ページの不具合ではありません。\n' + first.message.split('\n')[0] + '\n' + second.message.split('\n')[0]);
    }
  }
  const types = {'.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png'};
  server = http.createServer((req, res) => {
    const url = new URL(req.url, 'http://x');
    const rel = decodeURIComponent(url.pathname);
    let file = path.join(ROOT, rel);
    if (!file.startsWith(ROOT)) { res.writeHead(403); res.end(); return; }
    if (rel.endsWith('/')) file = path.join(file, 'index.html');
    fs.readFile(file, (err, body) => {
      if (err) { res.writeHead(404); res.end(); return; }
      // 対照用：?noref=0 のときだけ、送り元を渡さない指定を外して返す（指定が効いていることを確かめるため）
      if (url.searchParams.get('noref') === '0') body = String(body).replace('<meta name="referrer" content="no-referrer">', '');
      res.writeHead(200, {'content-type': types[path.extname(file)] || 'application/octet-stream'});
      res.end(body);
    });
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  base = `http://127.0.0.1:${server.address().port}`;
});
after(async () => { await browser?.close(); server?.close(); if (tmp) fs.rmSync(tmp, {recursive: true, force: true}); });

// 外への通信はしない。「すぐ閉じる」の行き先だけ、空のページを返す（delay：応答までの待ち、fail：届かない）。
// 行き先への要求の見出し（送り元の情報）を seen に残す。
async function open(opts = {}) {
  const {delay = 0, fail = false, ...ctxOpts} = opts;
  const ctx = await browser.newContext(ctxOpts);
  const seen = [], errors = [];
  await ctx.route('**/*', async route => {
    const u = route.request().url();
    if (u.startsWith(base)) return route.continue();
    if (u.startsWith(EXIT)) {
      seen.push(route.request().headers());
      if (delay) await new Promise(r => setTimeout(r, delay));
      if (fail) return route.abort('aborted').catch(() => {});
      return route.fulfill({status: 200, contentType: 'text/html', body: '<title>tenki</title>'}).catch(() => {});
    }
    return route.abort();
  });
  const p = await ctx.newPage();
  p.on('console', m => { if (m.type() === 'error' && /Content Security Policy/i.test(m.text())) errors.push(m.text()); });
  return {ctx, p, seen, errors};
}
const dock = p => p.locator('.exit-dock a, .exit-bar a').first();

test('公開する全部のページに「すぐ閉じる」が1つずつあり、説明と結ばれ、スクリプトが CSP で止められていない', async () => {
  assert.ok(PAGES.length >= 30, `ページの数が少ない：${PAGES.length}`);
  for (const must of ['', 'news.html', 'about.html', 'talk.html', 'hajimete.html', 'unei.html', 't/housing.html', 'yachin/', 'sake-gamble/', 'hanarete/', 'sasaeru/denwa/']) assert.ok(PAGES.includes(must), `${must} がない`);
  const {ctx, p, errors} = await open();
  for (const page of PAGES) {
    await p.goto(base + '/' + page);
    assert.equal(await p.locator('.exit-dock, .exit-bar').count(), 1, `${page}：帯の数`);
    assert.ok(await dock(p).isVisible(), `${page}：帯が見えない`);
    assert.equal(await dock(p).getAttribute('href'), EXIT, page);
    assert.equal(await p.locator('meta[name=referrer][content=no-referrer]').count(), 1, `${page}：送り元を渡さない指定`);
    if (page !== 'sake-gamble/') {  // お酒・ギャンブルは、説明を「記録と保存」の画面に書いている
      const id = await dock(p).getAttribute('aria-describedby');
      const note = await p.locator('#' + id).textContent();
      assert.match(note, /閲覧履歴/, `${page}：説明`);
      assert.match(note, /「戻る」を押すと、前に見たページが開くことがあります/, `${page}：戻るの説明`);
      assert.doesNotMatch(note, /履歴を消します|履歴も消/, page);
    }
  }
  assert.deepEqual(errors, [], 'CSP で止められたものがある');
  await ctx.close();
});

// 行き先の応答を待っているあいだの画面は、外からは調べられない（移る途中のページには、ブラウザが外からの問い合わせを通さない）。
// そこで、ページの中に見張りを置く：画面を描くたび（requestAnimationFrame）に、見えているものの数と題名を書き留める。
// 行き先は delay ミリ秒待たせてから取りやめにする（ページはそのまま残る）ので、あとで書き留めた内容を読める。
async function watch(p) {
  await p.evaluate(() => {
    window.__seen = []; window.__clicked = null;
    const grid = () => {
      const out = [];
      for (let x = 4; x < innerWidth; x += 24) for (let y = 4; y < innerHeight; y += 24) {
        const el = document.elementFromPoint(x, y);
        if (!el || el === document.documentElement || el === document.body || el.closest('#cover')) continue;
        out.push(el.tagName + (el.id ? '#' + el.id : ''));
      }
      return [...new Set(out)];
    };
    document.addEventListener('click', () => { if (window.__clicked === null) window.__clicked = performance.now(); }, true);
    const tick = () => { window.__seen.push({t: performance.now(), shown: grid(), title: document.title}); requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  });
  await p.waitForTimeout(80);
}
// 押したあとに描かれた画面の記録（押した瞬間より後のもの）
async function afterClick(p, label) {
  const r = await p.evaluate(() => ({clicked: window.__clicked, seen: window.__seen}));
  assert.ok(r.clicked !== null, `${label}：押したことが記録されていない`);
  const before = r.seen.filter(f => f.t < r.clicked), later = r.seen.filter(f => f.t > r.clicked);
  assert.ok(before.length > 0 && before[before.length - 1].shown.length > 0, `${label}：押す前は何か見えているはず`);
  assert.ok(later.length >= 5, `${label}：押したあとの画面の記録が少ない（${later.length}）`);
  return later;
}

test('どのページでも、押した直後に描かれる画面から、見出しも本文も消えている。タブの題名も替わる（行き先の応答が遅いあいだ・届かないとき）', async () => {
  for (const page of PAGES) {
    const {ctx, p} = await open({delay: 400, fail: true});
    await p.goto(base + '/' + page);
    await watch(p);
    await dock(p).click({noWaitAfter: true});
    await p.waitForTimeout(700);
    assert.ok(p.url().startsWith(base + '/' + page), `${page}：行き先に届かないときは、このページに残る（${p.url()}）`);
    const later = await afterClick(p, page);
    for (const f of later) {
      assert.deepEqual(f.shown, [], `${page}：押したあとの画面に見えているものがある`);
      assert.equal(f.title, '天気予報', `${page}：タブの題名`);
    }
    assert.ok(later[later.length - 1].t - later[0].t > 300, `${page}：待っているあいだずっと見張れていない`);
    await ctx.close();
  }
});

test('お酒・ギャンブル：削除の確認の窓を開いたまま押しても、窓・見出し・パンくずが押した直後に消える（報告書 ①）', async () => {
  const {ctx, p} = await open({delay: 400, fail: true});
  await p.goto(base + '/sake-gamble/');
  await p.evaluate(k => localStorage.setItem(k, 'x'), SG_KEY);
  await p.evaluate(() => document.getElementById('delete-dialog').showModal());
  assert.ok(await p.locator('#delete-dialog').isVisible());
  assert.ok(await p.locator('h1').isVisible());
  await watch(p);
  await p.locator('#delete-dialog .js-quick-exit').click({noWaitAfter: true});
  await p.waitForTimeout(700);
  for (const f of await afterClick(p, '削除の確認の窓')) assert.deepEqual(f.shown, []);
  assert.equal(await p.locator('#delete-dialog').isVisible(), false, '削除の確認の窓が残っている');
  assert.equal(await p.locator('h1').isVisible(), false, '見出しが残っている');
  assert.equal(await p.locator('.crumbs').isVisible(), false, 'パンくずが残っている');
  assert.equal(await p.evaluate(k => localStorage.getItem(k), SG_KEY), null, '記録は消える');
  await ctx.close();
});

test('記録や保存を消す処理が失敗しても、画面は隠れ、必ず移る（お酒・ギャンブル、家賃編）', async () => {
  for (const page of ['sake-gamble/', 'yachin/']) {
    const breakStorage = () => { Storage.prototype.removeItem = () => { throw new Error('x'); }; Storage.prototype.setItem = () => { throw new DOMException('q', 'QuotaExceededError'); }; };
    let {ctx, p} = await open({delay: 400, fail: true});
    await p.goto(base + '/' + page);
    await p.evaluate(breakStorage);
    await watch(p);
    await dock(p).click({noWaitAfter: true});
    await p.waitForTimeout(700);
    for (const f of await afterClick(p, page)) assert.deepEqual(f.shown, [], page);
    await ctx.close();
    ({ctx, p} = await open());
    await p.goto(base + '/' + page);
    await p.evaluate(breakStorage);
    await dock(p).click();
    await p.waitForURL(EXIT);
    await ctx.close();
  }
});

test('複数のページを渡ったあと：置き換わるのは最後の1件だけ。「戻る」で前に見たページが開き、そこでもまた閉じられる。「進む」で閉じたページは開かない', async () => {
  for (const route of [['', 'hanarete/', 'seikatsuhogo/'], ['yachin/', 'shigoto/', 'kosodate/'], ['', 'news.html', 't/housing.html'], ['hajimete.html', 'sake-gamble/', 'yachin/']]) {
    const {ctx, p} = await open();
    for (const page of route) await p.goto(base + '/' + page);
    const last = route[route.length - 1], prev = route[route.length - 2];
    await dock(p).click();
    await p.waitForURL(EXIT);
    await p.goBack();
    assert.equal(p.url(), base + '/' + prev, `${route.join(' → ')}：戻ると開いたページ（説明どおり、前に見たページ）`);
    assert.ok(await dock(p).isVisible(), '戻った先にも「すぐ閉じる」がある');
    await p.goForward();
    assert.equal(p.url(), EXIT, '進むと天気予報（閉じたページではない）');
    assert.ok(!p.url().includes(last) || last === '');
    await p.goBack();
    await dock(p).click();  // 戻った先でもう一度閉じる
    await p.waitForURL(EXIT);
    await p.goBack();
    assert.equal(p.url(), base + '/' + route[0], '2回閉じると、その前のページ');
    await ctx.close();
  }
});

test('直接開いたページ（検索などから来た形）で押して「戻る」を押しても、このサイトは開かない', async () => {
  for (const page of ['hanarete/', 'seikatsuhi/', '', 'yachin/', 'sake-gamble/']) {
    const {ctx, p} = await open();
    await p.goto(base + '/' + page);
    await dock(p).click();
    await p.waitForURL(EXIT);
    await p.goBack().catch(() => {});
    assert.ok(!p.url().startsWith(base), `${page}：戻ると ${p.url()} が開いた`);
    await ctx.close();
  }
});

test('保存した内容：共通の「すぐ閉じる」は何も消さない。家賃編はそのページの保存だけ、お酒・ギャンブルはその道具の記録だけを消す（説明どおり）', async () => {
  const cases = [['seikatsuhogo/', [Y_KEY, SG_KEY, SH_KEY]], ['', [Y_KEY, SG_KEY, SH_KEY]], ['shigoto/', [Y_KEY, SG_KEY, SH_KEY]], ['hanarete/', [Y_KEY, SG_KEY, SH_KEY]],
    ['yachin/', [SG_KEY, SH_KEY]], ['sake-gamble/', [Y_KEY, SH_KEY]]];
  for (const [page, kept] of cases) {
    const {ctx, p} = await open();
    await p.goto(base + '/unei.html');
    await p.evaluate(keys => keys.forEach(k => localStorage.setItem(k, '{"dummy":1}')), [Y_KEY, SG_KEY, SH_KEY]);
    await p.goto(base + '/' + page);
    await dock(p).click();
    await p.waitForURL(EXIT);
    await p.goto(base + '/unei.html');
    const left = await p.evaluate(keys => keys.filter(k => localStorage.getItem(k) !== null), [Y_KEY, SG_KEY, SH_KEY]);
    assert.deepEqual(left.sort(), [...kept].sort(), `${page} から閉じたあとに残る保存`);
    await ctx.close();
  }
});

test('キーボード：どのページでも、最初の Tab で「すぐ閉じる」に届き、見える場所に出る。Enter で移る', async () => {
  for (const page of PAGES) {
    const {ctx, p} = await open();
    await p.goto(base + '/' + page);
    await p.keyboard.press('Tab');
    const f = await p.evaluate(() => { const a = document.activeElement, r = a.getBoundingClientRect(); return {href: a.getAttribute('href'), text: a.textContent, ok: r.width > 0 && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight}; });
    assert.equal(f.href, EXIT, `${page}：最初に届いたのは「${f.text}」`);
    assert.match(f.text, /閉じる/, page);
    assert.ok(f.ok, `${page}：届いたリンクが画面の中に見えていない`);
    await p.keyboard.press('Enter');
    await p.waitForURL(EXIT);
    await ctx.close();
  }
});

test('キーボード：2つ目の Tab は「本文へ」で、押すと本文に移る（履歴は増えない）', async () => {
  for (const page of ['', 'news.html', 'hajimete.html', 'seikatsuhi/']) {
    const {ctx, p} = await open();
    await p.goto(base + '/' + page);
    const n = await p.evaluate(() => history.length);
    await p.keyboard.press('Tab'); await p.keyboard.press('Tab');
    assert.equal(await p.evaluate(() => document.activeElement.getAttribute('href')), '#main', page);
    await p.keyboard.press('Enter');
    assert.equal(await p.evaluate(() => document.activeElement.id), 'main', page);
    assert.equal(await p.evaluate(() => history.length), n, page);
    await ctx.close();
  }
});

test('送り元の情報：どのページから閉じても、行き先への要求に Referer が付かない（帯・先頭のリンクとも）', async () => {
  for (const page of PAGES) {
    for (const how of ['dock', 'top']) {
      const {ctx, p, seen} = await open();
      await p.goto(base + '/' + page);
      if (how === 'dock') await dock(p).click();
      else { await p.keyboard.press('Tab'); await p.keyboard.press('Enter'); }
      await p.waitForURL(EXIT);
      assert.equal(seen.length, 1, page);
      assert.equal(seen[0].referer, undefined, `${page}（${how}）：Referer が付いた`);
      await ctx.close();
    }
  }
});

test('対照：送り元を渡さない指定を外すと、スクリプトで移るときに Referer（サイトのアドレス）が付く。指定が要ることの確かめ', async () => {
  const {ctx, p, seen} = await open();
  await p.goto(base + '/seikatsuhi/?noref=0');
  assert.equal(await p.locator('meta[name=referrer]').count(), 0);
  await dock(p).click();
  await p.waitForURL(EXIT);
  assert.equal(seen[0].referer, base + '/', 'rel="noreferrer" だけでは、スクリプトで移るときの送り元は止まらない');
  await ctx.close();
});

test('スクリプトが動かないとき：リンクとして移る。画面はすぐには消えず、「戻る」で同じページが開く（説明は「移る」「履歴は消えない」だけ）', async () => {
  for (const page of ['', 'seikatsuhi/', 'hanarete/', 'yachin/', 'sake-gamble/', 'news.html']) {
    const {ctx, p, seen} = await open({javaScriptEnabled: false});
    await p.goto(base + '/' + page);
    await dock(p).click();
    await p.waitForURL(EXIT);
    assert.equal(seen[0].referer, undefined, `${page}：Referer`);
    await p.goBack();
    assert.equal(p.url(), base + '/' + page, page);
    const text = await p.locator('body').innerText();
    assert.doesNotMatch(text, /履歴を消します/, page);
    await ctx.close();
  }
});

test('幅320pxと文字2倍：新しく置いたページでも、帯が説明や最後の行を隠さず、横にはみ出さない。帯は画面の高さの4分の1以下', async () => {
  for (const page of ['', 'news.html', 'about.html', 'hajimete.html', 'unei.html', 't/housing.html']) {
    for (const big of [false, true]) {
      const {ctx, p} = await open({viewport: {width: 320, height: 568}});
      await p.goto(base + '/' + page);
      if (big) await p.addStyleTag({content: 'html { font-size: 200% !important; }'});
      await p.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
      await p.waitForTimeout(50);
      const m = await p.evaluate(() => {
        const d = document.querySelector('.exit-dock').getBoundingClientRect();
        const foot = document.querySelector('footer');
        const last = foot.lastElementChild.getBoundingClientRect();
        return {dockTop: d.top, dockH: d.height, lastBottom: last.bottom, over: document.documentElement.scrollWidth - innerWidth, vh: innerHeight};
      });
      assert.ok(m.lastBottom <= m.dockTop + 1, `${page}${big ? '（文字2倍）' : ''}：最後の行が帯に隠れる（${m.lastBottom} > ${m.dockTop}）`);
      assert.ok(m.over <= 0, `${page}${big ? '（文字2倍）' : ''}：横に ${m.over}px はみ出す`);
      assert.ok(m.dockH <= m.vh * 0.25, `${page}${big ? '（文字2倍）' : ''}：帯の高さ ${m.dockH}`);
      await ctx.close();
    }
  }
});
