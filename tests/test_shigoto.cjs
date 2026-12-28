// 仕事を探す・学び直す（pages/shigoto/）の画面の中の動き。linkedom で動かす（`npm ci --ignore-scripts` で入る）。
// 相談メモ：書いた欄だけを出す・選んでいない質問を埋めない・送らない保存しない・消せる。入口を選ぶとその段だけを出す。
const {test, before} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

// SHIGOTO_PAGE を渡すと、そのページ（公開用に作ったもの）で走らせる（update.yml）
const html = readFileSync(process.env.SHIGOTO_PAGE || path.join(__dirname, '../pages/shigoto/index.html'), 'utf8');
let parseHTML;
before(async () => {
  try { ({parseHTML} = await import('linkedom')); } catch (e) {
    if (e.code !== 'ERR_MODULE_NOT_FOUND') throw e;
    throw new Error('テスト用の部品 linkedom が入っていません。`npm ci --ignore-scripts` を実行してから走らせてください。（ページの不具合ではありません）');
  }
});

function makeStore() {
  const m = new Map();
  return {m, writes: 0, getItem(k) { return m.has(k) ? m.get(k) : null; }, setItem(k, v) { this.writes++; m.set(k, String(v)); }, removeItem(k) { m.delete(k); }};
}
function page(hash = '', clip = null, store = makeStore(), extra = {}) {  // extra：window に足すもの、差し替える Date・Math など（globals）
  const {document, Event} = parseHTML(html);
  // 画面の配置はないので、移る・フォーカスの動きは何もしない形にする
  for (const s of document.querySelectorAll('.situation')) { s.scrollIntoView = () => {}; s.focus = () => {}; }
  const script = [...document.querySelectorAll('script')].find(el => el.textContent.includes('buildMemo'));
  assert.ok(script);
  let api = null;
  const stored = [];
  const winHandlers = {};
  const window = {
    __SHIGOTO_TEST__: x => { api = x; },
    addEventListener(t, fn) { (winHandlers[t] = winHandlers[t] || []).push(fn); },
    print() { stored.push('print:' + document.documentElement.classList.contains('print-memo')); },
    ...(extra.window || {}),
  };
  // 保存や送信に使う道具は、触ったら失敗するようにして渡す
  const trap = name => new Proxy({}, {get() { throw new Error(name + ' を使った'); }});
  vm.runInNewContext(script.textContent, {
    window, document, location: {hash}, history: {replaceState() {}}, navigator: {clipboard: clip || {writeText: t => { stored.push(t); return Promise.resolve(); }}},
    localStorage: store, sessionStorage: trap('sessionStorage'), fetch: () => { throw new Error('fetch を使った'); },
    setTimeout: fn => fn(), console, Array, JSON, Date, Math, Object, isNaN, Number, String,
    ...(extra.globals || {}),
  });
  const id = k => document.getElementById(k);
  const type = (k, v) => { id(k).value = v; id('memoForm').dispatchEvent(new Event('input', {bubbles: true})); };
  const choose = (name, v) => {
    // ブラウザの同じ名前のラジオと同じく、1つだけを選んだ状態にする（linkedom は自動でほかを外さない）
    let target = id('memoForm');
    for (const r of document.querySelectorAll(`input[name="${name}"]`)) { r.checked = r.value === v; if (r.checked) target = r; }
    target.dispatchEvent(new Event('change', {bubbles: true}));  // 本人が押したときと同じく、そのラジオから知らせる
  };
  const click = k => id(k).dispatchEvent(new Event('click', {bubbles: true}));
  return {document, id, type, choose, api, stored, Event, store, click};
}

const checkedOf = (p, name) => ([...p.document.querySelectorAll(`input[name="${name}"]`)].find(r => r.checked) || {value: ''}).value;

test('スクリプトが動くと書く欄が出て、一覧は隠れる。最初は何も書かれていない', () => {
  const p = page();
  assert.equal(p.id('memoForm').hidden, false);
  assert.equal(p.id('memoPlain').hidden, true);
  assert.equal(p.id('memoText').getAttribute('data-empty'), '1');
  assert.equal(p.api.buildMemo(), '');
});

test('書いた欄だけがメモに出て、書いていない欄や選んでいない質問は出ない', () => {
  const p = page();
  p.type('m_sagyo', '接客、レジ');
  const memo = p.id('memoText').textContent;
  assert.match(memo, /【これまでしてきた作業（職業名でなくてかまいません）】\n接客、レジ/);
  assert.doesNotMatch(memo, /収入が必要な時期|今、相談したいこと|学ぶ場合|相談で確かめたいこと/);
  assert.match(memo, /【相談したあとで（書き足す）】/);
});

test('相談したいことを選ぶと、その確かめたいことだけが出る（訓練）', () => {
  const p = page();
  p.choose('m_want', 'kunren');
  p.choose('m_income', 'kongetsu');
  const memo = p.id('memoText').textContent;
  assert.match(memo, /【今、相談したいこと】職業訓練や学び直しを考えたい/);
  assert.match(memo, /【収入が必要な時期】今月が厳しい/);
  assert.match(memo, /受講と給付は別に決まる/);
  assert.doesNotMatch(memo, /応募書類と面接/);
});

const pick = (p, k) => p.document.querySelector(`[data-pick="${k}"]`).dispatchEvent(new p.Event('click', {bubbles: true}));

test('入口を選ぶとその段だけが出て、メモの相談したいことが空なら合わせる。入口を選び直すと、自動で入れた値もついてくる（R3）', () => {
  const p = page();
  pick(p, 'heikou');
  const shown = [...p.document.querySelectorAll('.situation')].filter(s => !s.hidden).map(s => s.id);
  assert.deepEqual(shown, ['heikou']);
  assert.equal(checkedOf(p, 'm_want'), 'heikou');
  pick(p, 'kunren');
  assert.equal(checkedOf(p, 'm_want'), 'kunren');
  assert.match(p.id('memoText').textContent, /職業訓練や学び直しを考えたい/);
  assert.equal(p.id('wantDiff').hidden, true);
});

test('メモで本人が選んだ希望は、入口を選び直しても変えず、合わせるかを聞く（R3）', () => {
  const p = page();
  pick(p, 'heikou');
  p.choose('m_want', 'hatarakikata');
  pick(p, 'kunren');
  assert.equal(checkedOf(p, 'm_want'), 'hatarakikata');
  assert.equal(p.id('wantDiff').hidden, false);
  assert.match(p.id('wantDiffMsg').textContent, /職業訓練や学び直しを考えたい.*働き方/);
  p.click('wantDiffYes');
  assert.equal(checkedOf(p, 'm_want'), 'kunren');
  assert.equal(p.id('wantDiff').hidden, true);
  pick(p, 'mada');  // 本人が合わせると決めた値も、勝手には変えない
  assert.equal(checkedOf(p, 'm_want'), 'kunren');
  assert.equal(p.id('wantDiff').hidden, false);
});

test('保存から戻した希望は、入口を選んでも変えない（R3）', () => {
  const store = makeStore();
  store.m.set('shigoto-memo-v1', JSON.stringify({v: 1, rev: 'r1', savedAt: '2026-12-05T00:00:00Z', radios: {m_want: 'keiken'}, texts: {m_sagyo: '接客'}}));
  const p = page('', null, store);
  p.click('resumeOpen');
  pick(p, 'kunren');
  assert.equal(checkedOf(p, 'm_want'), 'keiken');
  assert.equal(p.id('wantDiff').hidden, false);
  assert.equal(p.id('m_sagyo').value, '接客');
});

test('選んだ項目だけを未選択に戻せる。ほかの欄は残り、メモからも消え、保存して開き直しても未選択（R4）', () => {
  const store = makeStore();
  const p = page('', null, store);
  const btn = () => p.document.querySelector('[data-unset="m_income"]');
  assert.equal(btn().hidden, true, '選ぶ前は出さない');
  p.choose('m_income', 'kongetsu');
  p.type('m_sagyo', '接客');
  assert.equal(btn().hidden, false);
  assert.match(p.id('memoText').textContent, /収入が必要な時期/);
  btn().dispatchEvent(new p.Event('click', {bubbles: true}));
  assert.equal(checkedOf(p, 'm_income'), '');
  assert.doesNotMatch(p.id('memoText').textContent, /収入が必要な時期/);
  assert.equal(p.id('m_sagyo').value, '接客');
  p.click('saveBtn');
  const p2 = page('', null, store);
  p2.click('resumeOpen');
  assert.equal(checkedOf(p2, 'm_income'), '');
  assert.equal(p2.id('m_sagyo').value, '接客');
  for (const n of ['m_want', 'm_income', 'a_status', 'a_kind']) assert.ok(p.document.querySelector(`[data-unset="${n}"]`), n + ' にも外すボタン');
});

test('長すぎる欄は保存せず理由を出し、画面の内容は残す。20000字ちょうどは保存して戻せる（R2）', () => {
  const store = makeStore();
  const p = page('', null, store);
  p.type('a_heard', 'あ'.repeat(20000));
  p.click('saveBtn');
  const p2 = page('', null, store);
  p2.click('resumeOpen');
  assert.equal(p2.id('a_heard').value.length, 20000);
  p2.type('a_heard', 'あ'.repeat(20001));
  assert.match(p2.id('saveState').textContent, /「聞いたこと」が20001字/);
  p2.click('saveBtn');
  assert.match(p2.id('saveState').textContent, /保存しませんでした/);
  assert.equal(p2.id('a_heard').value.length, 20001);
  assert.equal(JSON.parse(store.getItem('shigoto-memo-v1')).texts.a_heard.length, 20000, '前に保存した内容はそのまま');
});

test('前の版で保存した2万字を超える記録も、欄を落とさず開き、そのままでは保存し直さない（R2）', () => {
  const store = makeStore();
  store.m.set('shigoto-memo-v1', JSON.stringify({v: 1, rev: 'r1', savedAt: '2026-12-05T00:00:00Z', radios: {}, texts: {a_heard: 'い'.repeat(25000), a_next: '短い'}}));
  const p = page('', null, store);
  p.click('resumeOpen');
  assert.equal(p.id('a_heard').value.length, 25000);
  assert.equal(p.id('a_next').value, '短い');
  assert.match(p.id('status').textContent, /保存し直せません/);
  const writes = store.writes;
  p.click('saveBtn');
  assert.equal(store.writes, writes);
  assert.equal(JSON.parse(store.getItem('shigoto-memo-v1')).texts.a_heard.length, 25000);
});

test('アドレスの #kunren で開くと、その段だけを出す', () => {
  const p = page('#kunren');
  const shown = [...p.document.querySelectorAll('.situation')].filter(s => !s.hidden).map(s => s.id);
  assert.deepEqual(shown, ['kunren']);
});

test('消すと全部の欄と選択が空になる', () => {
  const p = page();
  p.type('m_joken', '夕方まで');
  p.choose('m_income', 'isoganai');
  p.id('memoClear').dispatchEvent(new p.Event('click', {bubbles: true}));
  assert.equal(p.id('m_joken').value, '');
  assert.equal(checkedOf(p, 'm_income'), '');
  assert.equal(p.id('memoText').getAttribute('data-empty'), '1');
});

test('メモだけを印刷：空のときは印刷しない。書いてあれば印刷の間だけ印を付け、終わったら外す', () => {
  const p = page();
  p.id('memoPrint').dispatchEvent(new p.Event('click', {bubbles: true}));
  assert.deepEqual(p.stored, []);
  p.type('m_ki', '介護職の求人');
  p.id('memoPrint').dispatchEvent(new p.Event('click', {bubbles: true}));
  assert.deepEqual(p.stored, ['print:true']);
  assert.equal(p.document.documentElement.classList.contains('print-memo'), false);
});

test('メモのコピー：書いた内容をコピーする。空のときはコピーしない', async () => {
  const p = page();
  const btn = p.document.querySelector('[data-copy="memoText"]');
  btn.dispatchEvent(new p.Event('click', {bubbles: true}));
  assert.deepEqual(p.stored, []);
  p.type('m_tetsudai', '応募書類');
  btn.dispatchEvent(new p.Event('click', {bubbles: true}));
  assert.equal(p.stored.length, 1);
  assert.match(p.stored[0], /応募書類/);
});

test('コピーに失敗したら、成功と出さずに長押しでの選び方を示す', async () => {
  const p = page('', {writeText: () => Promise.reject(new Error('denied'))});
  p.type('m_ki', '事務の求人');
  const btn = p.document.querySelector('[data-copy="memoText"]');
  btn.dispatchEvent(new p.Event('click', {bubbles: true}));
  await new Promise(r => setImmediate(r));
  const msg = btn.parentNode.querySelector('.copy-msg').textContent;
  assert.doesNotMatch(msg, /コピーしました/);
  assert.match(msg, /長押し/);
});

test('書いた文字はそのまま文字として出し、タグとして動かさない', () => {
  const p = page();
  p.type('m_sagyo', '<script>alert(1)</script><b>太字</b>');
  const out = p.id('memoText');
  assert.equal(out.querySelectorAll('script,b').length, 0);
  assert.match(out.textContent, /<script>alert\(1\)<\/script><b>太字<\/b>/);
});

// ---- 端末への保存（2026-12-05 コタローさんが「ボタンで保存を足す」を選んだ）
const KEY = 'shigoto-memo-v1';

test('開いただけ・書いただけでは保存しない。押したときだけ保存する', () => {
  const p = page();
  p.type('m_sagyo', '接客');
  p.choose('a_status', 'matsu');
  assert.equal(p.store.writes, 0);
  assert.match(p.id('saveState').textContent, /まだ保存していません/);
  p.click('saveBtn');
  assert.equal(p.store.writes, 1);
  const rec = JSON.parse(p.store.getItem(KEY));
  assert.equal(rec.v, 1);
  assert.equal(rec.texts.m_sagyo, '接客');
  assert.equal(rec.radios.a_status, 'matsu');
  assert.match(p.id('saveState').textContent, /に保存した内容です/);
  p.type('m_sagyo', '接客と発注');
  assert.match(p.id('saveState').textContent, /まだ保存していません/);
});

test('次に開いたときは自動で読み込まず、「続きを開く」を押したときだけ戻す', () => {
  const store = makeStore();
  const a = page('', null, store);
  a.type('m_joken', '17時まで');
  a.click('saveBtn');
  const b = page('', null, store);
  assert.equal(b.id('m_joken').value, '');
  assert.equal(b.id('resumeBox').hidden, false);
  assert.equal(b.id('resumeTop').hidden, false);
  b.click('resumeOpen');
  assert.equal(b.id('m_joken').value, '17時まで');
  assert.equal(b.id('resumeBox').hidden, true);
});

test('壊れた保存データは開かず、黙って上書きもしない', () => {
  const store = makeStore();
  store.setItem(KEY, '{"v":1,"rev":');
  const p = page('', null, store);
  assert.equal(p.id('resumeBox').hidden, false);
  assert.equal(p.id('resumeOpen').hidden, true);
  p.type('m_ki', '事務');
  p.click('saveBtn');
  assert.equal(store.getItem(KEY), '{"v":1,"rev":');
  assert.equal(p.id('overwriteRow').hidden, false);
  p.click('overwriteYes');
  assert.equal(JSON.parse(store.getItem(KEY)).texts.m_ki, '事務');
});

test('保存データの値は確かめてから使う：知らない選択肢・不正な日付・タグは使わない／文字として扱う', () => {
  const store = makeStore();
  store.setItem(KEY, JSON.stringify({v: 1, rev: 'x', savedAt: new Date().toISOString(),
    radios: {a_status: 'hacked', m_want: 'kunren', __proto__: {}}, texts: {a_date: '2026-13-45', m_sagyo: '<img src=x onerror=alert(1)>', evil: 'x'}}));
  const p = page('', null, store);
  p.click('resumeOpen');
  assert.equal(checkedOf(p, 'a_status'), '');
  assert.equal(checkedOf(p, 'm_want'), 'kunren');
  assert.equal(p.id('a_date').value, '');
  assert.equal(p.id('m_sagyo').value, '<img src=x onerror=alert(1)>');
  assert.equal(p.id('memoText').querySelectorAll('img').length, 0);
});

test('別のタブで消されたら、この画面の内容も消し、保存し直さない', () => {
  const store = makeStore();
  const a = page('', null, store);
  a.type('m_sagyo', '清掃');
  a.click('saveBtn');
  store.removeItem(KEY);           // 別のタブで「保存した内容を消す」
  a.type('m_sagyo', '清掃と受付');
  a.click('saveBtn');              // 知らせが届かなかった画面で保存を押す
  assert.equal(store.getItem(KEY), null);
  assert.equal(a.id('m_sagyo').value, '');
  assert.match(a.status = a.id('saveState').textContent, /別の画面で/);
});

test('別のタブの新しい保存を、古い画面から黙って上書きしない', () => {
  const store = makeStore();
  const a = page('', null, store);
  a.type('m_sagyo', 'A');
  a.click('saveBtn');
  const b = page('', null, store);
  b.click('resumeOpen');
  b.type('m_sagyo', 'B');
  b.click('saveBtn');
  a.type('m_sagyo', 'A2');
  a.click('saveBtn');
  assert.equal(JSON.parse(store.getItem(KEY)).texts.m_sagyo, 'B');
  assert.equal(a.id('overwriteRow').hidden, false);
  a.click('overwriteNo');
  assert.equal(JSON.parse(store.getItem(KEY)).texts.m_sagyo, 'B');
});

test('保存した内容を消すと、保存データと画面の内容が消える。ほかのキーは消さない', () => {
  const store = makeStore();
  store.setItem('yachin-tsugi-no-ippo-v1', '{"keep":1}');
  const p = page('', null, store);
  p.type('m_ki', '介護');
  p.click('saveBtn');
  p.click('saveDelete');
  assert.equal(store.getItem(KEY), null);
  assert.equal(store.getItem('yachin-tsugi-no-ippo-v1'), '{"keep":1}');
  assert.equal(p.id('m_ki').value, '');
  assert.match(p.id('saveState').textContent, /消しました/);
});

test('保存に失敗したら、保存したと出さない', () => {
  const store = makeStore();
  store.setItem = () => { throw new Error('QuotaExceededError'); };
  const p = page('', null, store);
  p.type('m_ki', '介護');
  p.click('saveBtn');
  assert.match(p.id('saveState').textContent, /保存できませんでした/);
  assert.doesNotMatch(p.id('saveState').textContent, /に保存した内容です/);
});

test('相談したあと：日付は本人が書いた日だけ、種類を選んでいなければそう書く', () => {
  const p = page();
  p.type('a_date', '2026-12-10');
  assert.match(p.id('memoText').textContent, /次の日付：2026年12月10日（何の日かはまだ選んでいません）/);
  p.choose('a_kind', 'henji');
  assert.match(p.id('memoText').textContent, /次の日付：2026年12月10日（窓口が言った返事の予定）/);
  p.type('a_date', '');
  assert.match(p.id('memoText').textContent, /次の日付：まだ分かっていない（窓口が言った返事の予定）/);
  p.choose('a_status', 'komaru');
  assert.match(p.id('aHint').innerHTML, /ato-shorui/);
});

test('形の合わない項目があれば、黙って捨てず知らせ、保存し直す前に確かめる（再レビュー M2）', () => {
  const store = makeStore();
  const raw = JSON.stringify({v: 1, rev: 'r1', savedAt: '2026-12-05T00:00:00Z', radios: {m_want: 'nai-sentakushi'}, texts: {a_next: '短い', a_date: 'kinou', a_heard: 123}});
  store.m.set('shigoto-memo-v1', raw);
  const p = page('', null, store);
  p.click('resumeOpen');
  assert.equal(p.id('a_next').value, '短い');
  assert.match(p.id('status').textContent, /3つの項目は形が合わず開けませんでした/);
  assert.doesNotMatch(p.id('status').textContent, /日付や相談先が今も合っているか/);
  p.click('saveBtn');
  assert.equal(store.getItem('shigoto-memo-v1'), raw, '確かめる前は書かない');
  assert.match(p.id('overwriteMsg').textContent, /形が合わず開けなかった項目/);
  p.click('overwriteYes');
  assert.equal(JSON.parse(store.getItem('shigoto-memo-v1')).texts.a_next, '短い');
});

// ---- 削除の世代の値（2026-12-28：時刻を入れず、乱数だけで作る。確かめ方は tests/epoch_helpers.js） ----
const {NEW_FORM, READABLE, OLD_FORM_SAMPLE, STUCK_BYTES, EPOCH_CASES, assertNoClock, assertAdvances, expectedEpoch, countingMath, seqMath, stuckMath, zeroCrypto, fixedCrypto, fixedDate, fixedPerformance} = require('./epoch_helpers.js');
const {webcrypto} = require('node:crypto');
const EPOCH = 'shigoto-memo-epoch-v1';
const FIXED = Date.UTC(2026, 10, 16, 1, 0, 0);

test('削除の世代の値に時刻が入らない。時計が止まっていても、消すたびに違う値になる（2026-12-28）', () => {
  // 「入れ物」＝ブラウザを使わずに、ページのスクリプトをそのまま動かす、テスト用の小さな実行環境（上の page）。
  // ふだんの入れ物には crypto がない＝Math.random で作る道。もう1つの時計（performance）も止める
  const clocks = {Date: fixedDate(FIXED), performance: fixedPerformance(FIXED)};
  const s1 = makeStore(), plain = page('', null, s1, {globals: clocks}), v1 = [];
  for (let i = 0; i < 40; i++) { plain.click('saveDelete'); v1.push(s1.getItem(EPOCH)); }
  assertNoClock(v1, FIXED, '仕事・crypto なし');
  // ブラウザと同じく crypto があるときは crypto で作り、Math.random は使わない
  const m = countingMath(), s2 = makeStore(), v2 = [];
  const real = page('', null, s2, {globals: {...clocks, Math: m.Math}, window: {crypto: webcrypto}});
  m.used = 0;
  for (let i = 0; i < 40; i++) { real.click('saveDelete'); v2.push(s2.getItem(EPOCH)); }
  assert.equal(m.used, 0, 'crypto があるのに Math.random を使った');
  assertNoClock(v2, FIXED, '仕事・crypto あり');
});

test('前の形の世代（時刻入り）が端末に残っていても、保存はそのまま開ける。消すと、新しい形に替わる（2026-12-28）', () => {
  const store = makeStore();
  store.setItem(EPOCH, OLD_FORM_SAMPLE);
  const a = page('', null, store);
  a.type('m_sagyo', '架空のメモ'); a.click('saveBtn');
  const raw = store.getItem(KEY);
  assert.equal(JSON.parse(raw).ep, OLD_FORM_SAMPLE);
  const writes = store.writes;
  const b = page('', null, store);
  assert.equal(b.id('resumeBox').hidden, false);
  b.click('resumeOpen');
  assert.equal(b.id('m_sagyo').value, '架空のメモ');
  assert.equal(store.getItem(EPOCH), OLD_FORM_SAMPLE);
  assert.equal(store.writes, writes, '開いただけでは何も書かない（世代も書き換えない）');
  b.click('saveDelete');
  assert.match(store.getItem(EPOCH), NEW_FORM);
  store.setItem(KEY, raw);  // 前の世代で書かれた保存が書き戻された
  const c = page('', null, store);
  assert.equal(c.id('resumeBox').hidden, true);
  assert.equal(store.getItem(KEY), null, '使わずに消す');
});

test('乱数が壊れていて、いつも同じ値しか返さなくても、消すたびに世代が前と違う値に進む（消す前の保存の書き戻しを使わない）', () => {
  // 前は、時刻の部分が違うので世代が変わった。いまは、いまの世代に乱数を足す（素数で割った余り）ので、乱数がどんな同じ値でも、値が進む
  for (const [label, extra] of [['Math.random がいつも同じ', {globals: {Math: stuckMath()}}], ['crypto が何も書かない（全部0）', {window: {crypto: zeroCrypto()}}], ['crypto がいつも同じ8バイト（先頭だけ 0x80）', {window: {crypto: fixedCrypto(STUCK_BYTES)}}]]) {
    const store = makeStore(), p = page('', null, store, extra), vals = [];
    let stale = null;
    for (let i = 0; i < 40; i++) {
      p.click('saveDelete');
      vals.push(store.getItem(EPOCH));
      assert.doesNotMatch(p.id('status').textContent, /防ぐ印を残せません/, label + ' ' + i);
      if (i === 0) { p.type('m_sagyo', '架空のメモ'); p.click('saveBtn'); stale = store.getItem(KEY); }  // 1回消したあとの世代で書いた保存
    }
    assertAdvances(vals, '仕事・' + label);
    assert.equal(JSON.parse(stale).ep, vals[0]);
    store.setItem(KEY, stale);  // 2回目に消す前の内容を知っていた画面が、あとから書き戻した
    const c = page('', null, store, extra);
    assert.equal(c.id('resumeBox').hidden, true, label);
    assert.equal(store.getItem(KEY), null, label + '：使わずに消す');
  }
});

test('世代の足し算：いまの世代が16進の16文字のときだけ足す。前の形の値には足さない。前半・後半を別々に、素数で割った余りで足し、いまの値と同じにならない', () => {
  const next = (prev, bytes = [1, 2, 3, 4, 5, 6, 7, 8]) => {
    const store = makeStore();
    if (prev !== null) store.setItem(EPOCH, prev);
    page('', null, store, {window: {crypto: fixedCrypto(bytes)}}).click('saveDelete');
    return store.getItem(EPOCH);
  };
  assert.equal(next(null), '0102030505060709', '世代なし：乱数から作った数そのまま（前半・後半とも、乱数に1を足した数）');
  assert.equal(next(OLD_FORM_SAMPLE), '0102030505060709', '前の形：足さない（前の形の中身を持ち越さない）');
  assert.equal(next('0123456789abcdef0123456789abcdef'), '0102030505060709', '32文字の値：足さない');
  assert.equal(next('00000000000000ff'), '0102030505060808', '後半の繰り上がりは、前半に持ち込まない');
  assert.equal(next('ffffffffffffffff'), '010203090506070d', 'P 以上の数は、P で割った余り（4）にしてから足す');
  assert.equal(next('fffffffafffffffa', [0, 0, 0, 0, 0, 0, 0, 0]), '0000000000000000', 'P-1 に1を足すと、0に戻る');
  assert.equal(next('0000000700000007', [0, 0, 0, 0, 0, 0, 0, 0]), '0000000800000008', '乱数が全部0のときは、前半・後半に1ずつ足す');
  assert.equal(next('8000000000000001', STUCK_BYTES), '0000000600000002');
  // 端の値の組み合わせを、別の書き方（BigInt）の計算と照らす。どれも、いまの値と同じにならない
  for (const [prev, b] of EPOCH_CASES) { const v = next(prev, b); assert.equal(v, expectedEpoch(prev, b), `${prev} ${b}`); assert.notEqual(v, prev); assert.match(v, NEW_FORM); }
});

test('crypto がない道（Math.random）で作る値は、Math.random の返した値と、いまの世代だけで決まる（時計が違っても同じ値）。端末ごとに1回だけ消した値にも、そろった位置がない', () => {
  // 2回目の点検（2026-12-28）で分かった穴：同じ端末で続けて消した値を集めても、足す前の値は最初の1個だけなので、
  // Math.random の道だけに時刻を混ぜる変更を見逃していた（crypto の道は、上の「世代の足し算」が値そのものを照らしている）
  const bytes = [1, 2, 3, 4, 5, 6, 7, 8];
  for (const when of [FIXED, Date.UTC(2027, 2, 4, 5, 6, 7)]) for (const prev of [null, OLD_FORM_SAMPLE, '00000000000000ff']) {
    const m = seqMath(bytes), store = makeStore();
    if (prev !== null) store.setItem(EPOCH, prev);
    const p = page('', null, store, {globals: {Date: fixedDate(when), performance: fixedPerformance(when), Math: m.Math}});
    m.used = 0;
    p.click('saveDelete');
    assert.equal(store.getItem(EPOCH), expectedEpoch(prev, bytes), `${when} ${prev}`);
    assert.equal(m.used, 8, 'Math.random を呼ぶのは、値1つにつき8回');
  }
  const clocks = {Date: fixedDate(FIXED), performance: fixedPerformance(FIXED)};
  for (const [label, old] of [['世代がない端末', null], ['前の形の値がある端末', OLD_FORM_SAMPLE]]) {
    const vals = [];
    for (let i = 0; i < 20; i++) { const store = makeStore(); if (old) store.setItem(EPOCH, old); page('', null, store, {globals: clocks}).click('saveDelete'); vals.push(store.getItem(EPOCH)); }
    assertNoClock(vals, FIXED, '仕事・crypto なし・' + label);
  }
});

test('いまの世代を読めなくても（読むと例外を出す保存場所）、消すときは新しい世代を書く', () => {
  // 2回目の点検（2026-12-28）で分かった穴：読めないときに書かずに戻る形にしても、落ちるテストがなかった。
  // 書かないと世代が変わらず、消す前の相談メモを知っていた画面の書き戻しが使われる（前の作りも、読めなくても書いた）
  const before = '00000000000000aa', m = new Map([[EPOCH, before]]);
  let sets = 0;
  const store = {m, getItem() { throw new Error('read'); }, setItem(k, v) { sets++; m.set(k, String(v)); }, removeItem(k) { m.delete(k); }};
  page('', null, store).click('saveDelete');
  assert.ok(sets >= 1, '世代を書いていない');
  assert.match(m.get(EPOCH), READABLE);
  assert.notEqual(m.get(EPOCH), before, '世代が変わっていない');
});

test('crypto がなく、Math.random が数でない値や範囲の外の値（NaN・-0.5・Infinity など）を返しても、値は16進の16文字のままで、消すたびに進む', () => {
  // 3回目の点検（2026-12-28）で分かった穴：乱数の1バイトを 0〜255 に収める所（& 255）を外しても、落ちるテストがなかった。
  // 外すと、値が読めない形（世代なしと読まれる）や、14文字の同じ値のままになり、消す前の相談メモを知っていた画面の書き戻しが使われる
  for (const [label, v, first] of [['NaN', NaN, '0000000100000001'], ['-0.5', -0.5, '8080808180808081'], ['Infinity', Infinity, '0000000100000001'], ['-Infinity', -Infinity, '0000000100000001'], ['-2', -2, '0000000100000001'], ['1e300', 1e300, '0000000100000001']]) {
    const store = makeStore(), p = page('', null, store, {globals: {Math: stuckMath(v)}}), vals = [];
    for (let i = 0; i < 8; i++) { p.click('saveDelete'); vals.push(store.getItem(EPOCH)); }
    assert.equal(vals[0], first, 'Math.random が ' + label);
    assertAdvances(vals, '仕事・Math.random が ' + label);
  }
});

test('「保存した内容を消す」は、先に世代を変えてから、保存の本体を消す', () => {
  // 3回目の点検（2026-12-28）で分かった、前からのテストの穴：この順番を入れ替えても、落ちるテストがなかった。
  // 先に世代を変えておけば、本体を消す所で止まっても、残った保存は古い世代のものとして使われない
  const ops = [], m = new Map();
  const store = {m, getItem(k) { return m.has(k) ? m.get(k) : null; }, setItem(k, v) { ops.push('set ' + k); m.set(k, String(v)); }, removeItem(k) { ops.push('remove ' + k); m.delete(k); }};
  const p = page('', null, store);
  p.type('m_sagyo', '架空のメモ'); p.click('saveBtn');
  assert.ok(m.has(KEY), '保存がある');
  ops.length = 0; p.click('saveDelete');
  assert.deepEqual(ops.slice(0, 2), ['set ' + EPOCH, 'remove ' + KEY]);
  assert.equal(m.has(KEY), false);
});
