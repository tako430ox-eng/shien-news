// 「すぐ閉じる」のあと、ブラウザの履歴に何が残るかを、本物の Chromium で確かめ直すための道具（2026-12-28）。
// 画面の説明（scripts/quick_exit.py の history_after_exit）のもとになった動きを見る。記録は docs/review-20261207-quick-exit.md の 6。
//
// 使い方：  python3 scripts/build.py --out /tmp/site && node tests/manual/history_after_exit.cjs /tmp/site
// GitHub 上では走らせない（tests/*.cjs に入れていない）。ブラウザの内部の画面（chrome://history、chrome://omnibox）を読むので、
// ブラウザの版が変わると、読み方から直すことになる。「すぐ閉じる」の移り方を変えたときと、説明を直すときに、手で走らせる。
// 外へは出ない：手元のサーバーだけを通し、天気予報のページ（tenki.jp）は、題名が tenki の空のページで代える。
// 見ること：開いてそのまま押したとき（1・2）、対照（3）、スクリプトなし（4）、シークレット（5）、ほかの使い方（6〜11：場面を選んだあと、
// 読み込み直したあと、前にも同じページを開いていたとき、このサイトの行だけを消したとき、前の回も開いてそのまま押していたとき、
// ページの中のリンクを押したあと）。全部で42項目。4〜5分かかる。
// 見られないもの：本物のアドレス欄の見た目と、候補を Shift＋Delete で消したとき（2026-12-28 は、Xvfb の中で画面を撮って確かめた。
// その道具は、リポジトリにない）、本物の天気予報のページの題名、日をまたいだとき、Chromium のパソコン版のほかのブラウザ。
// 注意：一時フォルダ（TMPDIR）の道が長いと、Chromium が起きない（Socket path too long）。そのときは TMPDIR=/tmp を付けて走らせる。
'use strict';
const {chromium} = require('playwright-core');
const fs = require('node:fs');
const os = require('node:os');
const http = require('node:http');
const path = require('node:path');
const {execFileSync} = require('node:child_process');

const SITE = path.resolve(process.argv[2] || 'site');
if (!fs.existsSync(path.join(SITE, 'yachin', 'index.html'))) { console.error('作ったサイトのフォルダを渡してください：' + SITE); process.exit(2); }
const WORK = fs.mkdtempSync(path.join(os.tmpdir(), 'history-after-exit-'));
const NET_ARGS = ['--disable-background-networking', '--disable-component-update', '--disable-sync', '--no-first-run', '--disable-default-apps',
  '--proxy-server=127.0.0.1:9', '--proxy-bypass-list=<-loopback>;127.0.0.1'];
const TYPES = {'.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png'};

function serve() {
  const server = http.createServer((req, res) => {
    let rel = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    let file = path.join(SITE, rel);
    if (!file.startsWith(SITE)) { res.writeHead(403); res.end(); return; }
    if (rel.endsWith('/')) file = path.join(file, 'index.html');
    fs.readFile(file, (err, body) => {
      if (err) { res.writeHead(404); res.end(); return; }
      res.writeHead(200, {'content-type': TYPES[path.extname(file)] || 'application/octet-stream'}); res.end(body);
    });
  });
  return new Promise(r => server.listen(0, '127.0.0.1', () => r(server)));
}
async function open(base, name, opts = {}) {
  const dir = path.join(WORK, name);
  const ctx = await chromium.launchPersistentContext(dir, {channel: 'chromium', viewport: {width: 1300, height: 900}, args: [...NET_ARGS, ...(opts.args || [])], javaScriptEnabled: opts.js !== false});
  await ctx.route('**/*', route => {
    const u = route.request().url();
    if (u.startsWith(base) || /^(chrome|about|data|devtools):/.test(u)) return route.continue();
    if (u.startsWith('https://tenki.jp/')) return route.fulfill({status: 200, contentType: 'text/html', body: '<title>tenki</title>'});
    return route.abort();
  });
  return {ctx, p: ctx.pages()[0], dir};
}
// 影の木（shadow DOM）の中も含めて、要素を集める
const DEEP = `const deep = sel => { const out = []; const w = root => { for (const e of root.querySelectorAll('*')) { if (e.shadowRoot) w(e.shadowRoot); if (e.matches(sel)) out.push(e); } }; w(document); return out; };`;
const rows = async p => { await p.goto('chrome://history/'); await p.waitForTimeout(1800);
  return p.evaluate(`(() => { ${DEEP} return deep('history-item').map(e => (e.shadowRoot ? e.shadowRoot.textContent : '').replace(/\\s+/g, ' ').trim()); })()`); };
const search = async (p, q) => { await p.goto('chrome://history/?q=' + encodeURIComponent(q)); await p.waitForTimeout(1800);
  return p.evaluate(`(() => { ${DEEP} return deep('history-item').length; })()`); };
// 一覧の行のうち、文字に pat を含むものを消す（チェック → Delete → 確かめの窓の Delete）
const deleteRow = async (p, pat) => { await p.goto('chrome://history/'); await p.waitForTimeout(1800);
  const found = await p.evaluate(`(() => { ${DEEP} const hit = deep('history-item').find(e => e.shadowRoot && e.shadowRoot.textContent.includes(${JSON.stringify(pat)})); if (!hit) return false; hit.shadowRoot.querySelector('cr-checkbox, #checkbox').click(); return true; })()`);
  if (!found) throw new Error('一覧に、消す行が見つからない：' + pat);
  await p.waitForTimeout(500);
  await p.evaluate(`(() => { ${DEEP} const b = deep('button, cr-button').filter(x => /^\\s*Delete\\s*$/.test(x.textContent)); (b.find(x => x.offsetParent !== null) || b[0]).click(); })()`);
  await p.waitForTimeout(700);
  await p.evaluate(`(() => { ${DEEP} deep('button, cr-button').find(x => /^\\s*(Remove|Delete)\\s*$/.test(x.textContent) && x.classList.contains('action-button')).click(); })()`);
  await p.waitForTimeout(1200); };
// アドレス欄の候補（ブラウザの確かめ用の画面 chrome://omnibox）。打った文字 q に対して、このサイトのアドレスが候補に出るか
const omnibox = async (p, q) => {
  await p.goto('chrome://chrome-urls/'); await p.waitForTimeout(700);
  await p.evaluate(`(() => { ${DEEP} const b = deep('button, cr-button').find(x => /enable internal debugging/i.test(x.textContent)); if (b) b.click(); })()`);
  await p.waitForTimeout(500);
  await p.goto('chrome://omnibox/'); await p.waitForTimeout(1300);
  await p.evaluate(`(() => { ${DEEP} const t = deep('input').find(e => e.id === 'input-text'); t.focus(); t.value = ${JSON.stringify(q)}; t.dispatchEvent(new Event('input', {bubbles: true, composed: true})); })()`);
  await p.waitForTimeout(2300);
  const text = await p.evaluate(`(() => { ${DEEP} return deep('tr').map(e => (e.innerText || e.textContent).replace(/\\s+/g, ' ')).join('\\n'); })()`);
  return [...new Set(text.split('\n').filter(x => /127\.0\.0\.1:\d+\//.test(x)).map(x => x.match(/127\.0\.0\.1:\d+(\/[^\s]*?\/)(tenki|http|\s|$)/)).filter(Boolean).map(m => m[1] + (m[2] === 'tenki' ? ' 題名=tenki' : '')))]; };
const db = dir => { const py = `
import sqlite3, sys, json, re, os
f = sys.argv[1]
if not os.path.exists(f):
    raise SystemExit('履歴のファイルがない：' + f)
c = sqlite3.connect('file:' + f + '?mode=ro', uri=True)
def tr(t):
    t &= 0xFFFFFFFF
    return ''.join('+' + n for n, b in (('START', 0x10000000), ('END', 0x20000000), ('CLIENT_REDIRECT', 0x40000000)) if t & b)
s = lambda u: re.sub(r'http://127\\.0\\.0\\.1:\\d+', '', u)
print(json.dumps({'urls': [s(u[0]) + ' 題名=' + (u[1] or '') for u in c.execute('select url, title from urls')], 'visits': [s(v[0]) + tr(v[1]) for v in c.execute('select u.url, v.transition from visits v join urls u on u.id = v.url')]}, ensure_ascii=False))
`; return JSON.parse(execFileSync('python3', ['-I', '-c', py, path.join(dir, 'Default', 'History')], {encoding: 'utf8'})); };

const results = []; let bad = 0;
const check = (name, ok, got) => { results.push({ok, name, got}); if (!ok) bad++; console.log((ok ? 'そのとおり  ' : '違っている  ') + name + (ok ? '' : '\n    実際：' + JSON.stringify(got))); };
const exitFrom = async (p, base, page, button) => { await p.goto(base + page); await p.waitForTimeout(3000); await p.click(button); await p.waitForURL(/tenki\.jp/); await p.waitForTimeout(800); };

(async () => {
  const server = await serve(); const base = `http://127.0.0.1:${server.address().port}`;
  try {
    // 1. 3つの形の「すぐ閉じる」を、初めて開いたページで、そのまま押す：押したページは一覧と検索に出ない。記録は残り、アドレス欄の候補に、行き先の題名つきで出る
    for (const [page, button, word] of [['/yachin/', '#quickExit', 'yachin'], ['/hanarete/', '#quickExit', 'hanarete'], ['/wakamono/', '#quickExit', 'wakamono'], ['/sake-gamble/', '#quick-exit', 'sake']]) {
      const {ctx, p, dir} = await open(base, 'exit' + word);
      await exitFrom(p, base, page, button);
      const r = await rows(p), n = await search(p, word), o = await omnibox(p, word), o2 = await omnibox(p, 'tenki');
      await ctx.close(); const d = db(dir);
      check(`${page}：履歴の一覧に、押したページが出ない（出るのは天気予報のページ）`, r.length === 1 && r[0].includes('tenki.jp') && !r[0].includes('127.0.0.1:'), r);
      check(`${page}：履歴の検索でも見つからない`, n === 0, n);
      check(`${page}：記録は残る（終わりの印のない訪問として）`, d.visits.includes(page + '+START') && d.urls.includes(page + ' 題名=tenki'), d);
      check(`${page}：アドレス欄の候補に、行き先の題名つきで出る`, o.includes(page + ' 題名=tenki'), o);
      check(`${page}：行き先の名前（tenki）を打っても、候補に出る`, o2.includes(page + ' 題名=tenki'), o2);
    }
    // 2. 同じ使い方で、一覧の天気予報のページの行を消すと、押したページの記録も消える。前に見たページは残る
    { const {ctx, p, dir} = await open(base, 'delete');
      await p.goto(base + '/hajimete.html'); await p.waitForTimeout(1500);
      await exitFrom(p, base, '/yachin/', '#quickExit');
      await deleteRow(p, 'tenki');
      const o = await omnibox(p, 'yachin');
      await ctx.close(); const d = db(dir);
      check('天気予報のページの行を消すと、押したページの記録も消える（前に見たページは残る）', d.urls.length === 1 && d.urls[0].startsWith('/hajimete.html'), d);
      check('消したあとは、アドレス欄の候補にも出ない', o.length === 0, o); }
    // 3. 対照：ふつうに別のページへ移ると、一覧に出る
    { const {ctx, p} = await open(base, 'control');
      await p.goto(base + '/yachin/'); await p.waitForTimeout(3000); await p.goto(base + '/unei.html'); await p.waitForTimeout(800);
      const r = await rows(p), n = await search(p, 'yachin'), n0 = await search(p, 'zzzz-nai'), o1 = await omnibox(p, 'yachin');
      await deleteRow(p, '家賃');
      const o2 = await omnibox(p, 'yachin'); await ctx.close();
      check('対照：ふつうに別のページへ移ったときは、一覧に出る', r.length === 2 && r.some(x => /家賃/.test(x)), r);
      check('対照：履歴の検索で見つかる（検索の読み方が働いていることの確かめ。当たらない言葉では0件）', n === 1 && n0 === 0, {yachin: n, nai: n0});
      check('対照：その行を消すと、アドレス欄の候補にも出なくなる（消す前は出る）', o1.some(x => x.startsWith('/yachin/')) && o2.length === 0, {before: o1, after: o2}); }
    // 4. スクリプトが動かないとき：ただのリンクで移るので、押したページも一覧に出る形（終わりの印つき）で残る
    { const {ctx, p, dir} = await open(base, 'nojs', {js: false});
      await p.goto(base + '/yachin/'); await p.waitForTimeout(2000); await p.click('#quickExit'); await p.waitForURL(/tenki\.jp/); await p.waitForTimeout(800);
      await ctx.close(); const d = db(dir);
      check('スクリプトが動かないとき：押したページも、一覧に出る形で残る', d.visits.includes('/yachin/+START+END'), d); }
    // 5. シークレットウィンドウ：履歴に何も残らない（--incognito で起こすと、最初からあるタブがシークレット）
    { const {ctx, p, dir} = await open(base, 'incognito', {args: ['--incognito']});
      await exitFrom(p, base, '/yachin/', '#quickExit');
      await ctx.close(); const d = db(dir);
      check('シークレットウィンドウ：履歴に何も残らない', d.urls.length === 0 && d.visits.length === 0, d); }
    // 6〜8・11. 開いて、そのまま押したとき（上の 1・2）のほかの使い方。押したページの行が一覧に残り、天気予報のページの行を消すだけでは、記録が残る。
    //      だから説明は、このサイトの行と、天気予報のページの行を、残さず消す、と案内する。
    const SITE_ROW = '127.0.0.1:', DEST_ROW = 'tenki.jp';
    const both = async (name, steps, want) => {
      const {ctx, p, dir} = await open(base, name);
      await steps(p);
      const r = await rows(p);
      check(`${want.label}：一覧に、天気予報のページの行と、このサイトの行（${want.titleLabel}）が出る`, r.some(x => x.includes(DEST_ROW)) && r.some(x => x.includes(SITE_ROW) && want.title.test(x)), r);
      await deleteRow(p, DEST_ROW);
      const o = await omnibox(p, want.word);
      const r2 = await rows(p);
      check(`${want.label}：天気予報のページの行を消しても、このサイトの行と、アドレス欄の候補が残る`, r2.some(x => x.includes(SITE_ROW) && want.title.test(x)) && o.some(x => x.startsWith(want.page)), {rows: r2, omnibox: o});
      for (let i = 0; (await rows(p)).some(x => x.includes(SITE_ROW)); i++) { if (i >= 8) throw new Error('このサイトの行が、消しても残る'); await deleteRow(p, SITE_ROW); }
      await ctx.close(); const d = db(dir);
      check(`${want.label}：このサイトの行も消すと、記録が残らない`, d.urls.length === 0 && d.visits.length === 0, d);
    };
    // 6. 場面を選んでから押す（場面のボタンとページの中のリンクは、アドレスの末尾を替える。替える前のアドレスの訪問が、ページの本当の題名で一覧に残る）
    await both('scene', async p => { await p.goto(base + '/hanarete/'); await p.waitForTimeout(2000); await p.click('[data-pick="jusho"]'); await p.waitForTimeout(500);
      await p.click('#quickExit'); await p.waitForURL(/tenki\.jp/); await p.waitForTimeout(800); },
      {label: '場面を選んでから押す', page: '/hanarete/', word: 'hanarete', title: /暴力から離れたあと/, titleLabel: 'ページの本当の題名'});
    // 7. 読み込み直してから押す（前の訪問の行が残り、題名が行き先のものに書き換わる）
    await both('reload', async p => { await p.goto(base + '/yachin/'); await p.waitForTimeout(2000); await p.reload(); await p.waitForTimeout(2000);
      await p.click('#quickExit'); await p.waitForURL(/tenki\.jp/); await p.waitForTimeout(800); },
      {label: '読み込み直してから押す', page: '/yachin/', word: 'yachin', title: /tenki/, titleLabel: '題名は天気予報のページのもの'});
    // 8. 前にも同じページを開いていた（前の回は、押さずに離れた）
    await both('revisit', async p => { await p.goto(base + '/yachin/'); await p.waitForTimeout(2000); await p.goto('about:blank'); await p.waitForTimeout(300);
      await exitFrom(p, base, '/yachin/', '#quickExit'); },
      {label: '前にも同じページを開いて、押さずに離れていた', page: '/yachin/', word: 'yachin', title: /tenki/, titleLabel: '題名は天気予報のページのもの'});
    // 9. 場面を選んでから押し、このサイトの行だけを消す：末尾つきのアドレスの記録が、行き先の題名で残る（天気予報のページの行も消す、が要る）
    { const {ctx, p, dir} = await open(base, 'siteonly');
      await p.goto(base + '/hanarete/'); await p.waitForTimeout(2000); await p.click('[data-pick="jusho"]'); await p.waitForTimeout(500);
      await p.click('#quickExit'); await p.waitForURL(/tenki\.jp/); await p.waitForTimeout(800);
      await deleteRow(p, SITE_ROW);
      await ctx.close(); const d = db(dir);
      check('場面を選んでから押し、このサイトの行だけを消す：末尾つきのアドレスの記録が、行き先の題名で残る', d.urls.includes('/hanarete/#jusho 題名=tenki'), d); }
    // 10. 前の回も、開いてそのまま押していた（「すぐ閉じる」を毎回使う形）：今回も、押したページの行は一覧に出ない。天気予報のページの行を消すと、記録が残らない
    { const {ctx, p, dir} = await open(base, 'twice');
      await exitFrom(p, base, '/yachin/', '#quickExit');
      await exitFrom(p, base, '/yachin/', '#quickExit');
      const r = await rows(p), o = await omnibox(p, 'yachin');
      check('前の回も、開いてそのまま押していた：一覧に出るのは、天気予報のページの行だけ（記録は残り、アドレス欄の候補に出る）',
        r.length >= 1 && r.every(x => x.includes(DEST_ROW) && !x.includes(SITE_ROW)) && o.some(x => x.startsWith('/yachin/')), {rows: r, omnibox: o});
      for (let i = 0; (await rows(p)).length; i++) { if (i >= 8) throw new Error('天気予報のページの行が、消しても残る'); await deleteRow(p, DEST_ROW); }
      await ctx.close(); const d = db(dir);
      check('前の回も、開いてそのまま押していた：天気予報のページの行を残さず消すと、記録が残らない', d.urls.length === 0 && d.visits.length === 0, d); }
    // 11. ページの中のリンク（「場面を選ぶ ↓」）を押してから押す（場面のボタンと同じで、アドレスの末尾が替わる）
    await both('inpage', async p => { await p.goto(base + '/hanarete/'); await p.waitForTimeout(2000); await p.click('a[href="#tool-h"]'); await p.waitForTimeout(500);
      await p.click('#quickExit'); await p.waitForURL(/tenki\.jp/); await p.waitForTimeout(800); },
      {label: 'ページの中のリンクを押してから押す', page: '/hanarete/', word: 'hanarete', title: /暴力から離れたあと/, titleLabel: 'ページの本当の題名'});
  } finally { server.close(); fs.rmSync(WORK, {recursive: true, force: true}); }
  console.log(bad ? `\n${bad} 件が、記録と違っている。docs/review-20261207-quick-exit.md の 6 と、画面の説明を見直す。` : '\n全部、記録のとおり。');
  process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); try { fs.rmSync(WORK, {recursive: true, force: true}); } catch (_) {} process.exit(1); });
