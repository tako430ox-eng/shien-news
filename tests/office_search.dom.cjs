// Run with Node.js and linkedom 0.18.12 (or its standalone worker.js as .mjs).
// linkedom は package.json で版を固定している。先に `npm ci --ignore-scripts` で入れる（CI も同じ）。
const {test, before} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const vm = require('node:vm');

const pageFile = process.env.OFFICE_PAGE || path.join(__dirname, '../pages/shitsugyo/index.html');
const html = readFileSync(pageFile, 'utf8');
let parseHTML;
before(async () => {
  const module = process.env.OFFICE_DOM ? pathToFileURL(path.resolve(process.env.OFFICE_DOM)).href : 'linkedom';
  try {
    ({parseHTML} = await import(module));
  } catch (e) {
    if (e.code !== 'ERR_MODULE_NOT_FOUND') throw e;
    // ページの不具合と見分けがつくよう、部品が入っていないことをはっきり書いて止める
    throw new Error('テスト用の部品 linkedom が入っていません。リポジトリの直下で `npm ci --ignore-scripts` を実行してから、もう一度走らせてください。（ページの不具合ではありません）');
  }
});

function page(clock = null) {
  const {document, Event} = parseHTML(html);
  const script = [...document.querySelectorAll('script')].find(el => el.textContent.includes('function plan('));
  assert.ok(script);
  // Only the DOM and form events are exercised. This suite has no navigation or layout engine.
  const winHandlers = {};
  const window = {addEventListener(type, fn) { (winHandlers[type] = winHandlers[type] || []).push(fn); }};
  // clock を渡すと、その時刻（関数で返す）をページの「今」にする。テストの途中で時計を進められる
  const D = clock ? class extends Date { constructor(...a) { super(...(a.length ? a : [clock()])); } static now() { return new Date(clock()).getTime(); } } : Date;
  vm.runInNewContext(script.textContent, {window, document, Event, location:{hash:''}, URLSearchParams, Date: D, Math, Array, String, console, setTimeout: fn => fn(), setInterval() {}});
  const id = k => document.getElementById(k);
  function fill(value) {
    id('city').value = value;
    id('city').dispatchEvent(new Event('input', {bubbles:true}));
  }
  function choose(group, value) {
    const radio = document.querySelector('input[name="' + group + '"][value="' + value + '"]');
    radio.setAttribute('checked', '');
    radio.dispatchEvent(new Event('change', {bubbles:true}));
  }
  const searches = () => [...document.querySelectorAll('a[href^="https://www.google.com/search?"]')];
  const fire = type => (winHandlers[type] || []).forEach(fn => fn());
  return {document, id, fill, choose, searches, fire, Event};
}
const terms = ['生活保護 相談窓口 電話', '生活困窮 自立相談 窓口 電話', '国民健康保険 退職 加入 窓口', '国民年金 窓口'];

test('緊急案内をたどり、地域名だけで生活保護を検索できる', () => {
  const p = page();
  assert.ok(p.document.querySelector('a[href="#city"]'));
  p.fill('八王子市');
  assert.ok(p.searches().some(link => /生活保護/.test(link.textContent) && !link.closest('[hidden]') && !link.closest('details:not([open])')));
});

test('市・区・町・村の4種類の検索と、入力の書き替え・前後の空白', () => {
  const p = page();
  for (const place of ['八王子市','東京都中央区','埼玉県小川町','埼玉県東秩父村']) {
    p.fill('　' + place + ' ');
    const values = p.searches().map(a => {
      const u = new URL(a.getAttribute('href'));
      assert.equal(u.origin + u.pathname, 'https://www.google.com/search');
      assert.deepEqual([...u.searchParams.keys()], ['q']);
      return u.searchParams.get('q');
    });
    assert.deepEqual(values.sort(), terms.map(term => place + ' ' + term).sort());
  }
});

test('地域名だけの入力・消去で、今日やることの初期案内を保つ', () => {
  const p = page();
  const initial = p.id('todayOut').innerHTML;
  p.fill('八王子市');
  assert.equal(p.id('todayOut').innerHTML, initial);
  p.fill('　 ');
  assert.deepEqual(p.searches(), []);
  assert.equal(p.id('todayOut').innerHTML, initial);
});

test('全消去で地域名・検索リンクが消え、再入力で新しい地域に切り替わる', () => {
  const p = page();
  p.fill('東京都中央区');
  assert.ok(p.searches().length);
  p.id('resetBtn').click();
  assert.equal(p.id('city').value, '');
  assert.deepEqual(p.searches(), []);
  p.fill('埼玉県東秩父村');
  assert.equal(p.searches().length, 4);
  assert.ok(p.searches().every(a => new URL(a.href).searchParams.get('q').startsWith('埼玉県東秩父村 ')));
});

test('年金免除の行には年金の窓口の検索があり、国保の検索は混ざらない（主な操作は用件に合わせる）', () => {
  const p = page();
  p.fill('八王子市');
  p.choose('money', 'short');
  const qs = el => [...el.querySelectorAll('a[href^="https://www.google.com/search?"]')].map(a => new URL(a.getAttribute('href')).searchParams.get('q'));
  const row = [...p.id('nextOut').querySelectorAll('li')].find(li => li.textContent.includes('免除を申請'));
  assert.ok(row);
  assert.deepEqual(qs(row), ['八王子市 国民年金 窓口']);
  // 今日やること（生活費の相談）の枠には、生活費の窓口の検索が塗りのボタンで出る
  assert.deepEqual(qs(p.id('todayOut')), ['八王子市 生活困窮 自立相談 窓口 電話']);
  assert.ok(p.id('todayOut').querySelector('a.btn.primary[href^="https://www.google.com/search?"]'));
  p.choose('kenpo', 'company');
  // 市区町村の欄の下のボタンは4つのまま
  assert.equal(p.document.querySelectorAll('[data-office-query][href]').length, 4);
  const rows = [...p.id('nextOut').querySelectorAll('li')];
  const kenpo = rows.find(li => li.querySelector('h4').textContent === '健康保険の加入先を選ぶ');
  const nenkin = rows.find(li => li.querySelector('h4').textContent === '年金の手続きをする');
  assert.deepEqual(qs(kenpo), ['八王子市 国民健康保険 退職 加入 窓口']);
  assert.deepEqual(qs(nenkin), ['八王子市 国民年金 窓口']);
});

test('記号や空白を含む入力と退職日は別に扱い、検索語は1個に保つ', () => {
  const p = page();
  p.id('leave').value = '2026-11-01';
  const name = " 町&区 #駅 +＜南＞ ".trim();
  p.fill(name);
  assert.equal(p.searches().length, 4);
  for (const link of p.searches()) {
    const u = new URL(link.getAttribute('href'));
    assert.deepEqual([...u.searchParams.keys()], ['q']);
    assert.ok(terms.some(t => u.searchParams.get('q') === name + ' ' + t));
    assert.equal(u.hash, '');
  }
});

test('地域欄は同名区の区別を説明し、入力なしでも窓口一覧が開ける', () => {
  const p = page();
  const hint = p.id(p.id('city').getAttribute('aria-describedby'));
  assert.ok(hint && hint.textContent.includes('東京都中央区') && hint.textContent.includes('福岡市中央区'));
  for (const href of ['https://www.j-lis.go.jp/spd/map-search/cms_1069.html','https://minna-tunagaru.jp/ichiran/']) {
    assert.ok([...p.document.querySelectorAll('a')].some(a => a.getAttribute('href') === href && !a.closest('[hidden]')));
  }
});

// 2026-11-30 外部レビュー 2：ページを開いたまま日付が変わったら、残りの日数と今日やることを出し直す
test('開いたまま日付が変わると、期限の残り日数を出し直す（入力はそのまま）', () => {
  let now = '2026-12-19T15:00:00Z'; // 日本時間 12月20日 0:00
  const p = page(() => now);
  p.choose('kenpo', 'company');
  p.id('leave').value = '2026-11-30';
  p.id('leave').dispatchEvent(new p.Event('input', {bubbles:true}));
  // 任意継続：20日目 12月20日（日）→ 翌営業日 12月21日（月）。協会けんぽ
  assert.match(p.id('datesOut').textContent, /2026年12月21日（月）まで.*あと1日/s);
  now = '2026-12-21T15:00:00Z'; // 日本時間 12月22日 0:00
  p.fire('pageshow');
  assert.match(p.id('datesOut').textContent, /2026年12月21日（月）まで.*過ぎています/s);
  assert.match(p.id('todayOut').textContent, /20日は過ぎています/);
  assert.equal(p.id('leave').value, '2026-11-30');
  assert.ok(p.document.querySelector('input[name="kenpo"][value="company"]').hasAttribute('checked'));
});
