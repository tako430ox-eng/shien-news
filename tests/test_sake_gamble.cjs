// お酒・ギャンブルの困りごと（pages/sake-gamble/）の中心の関数を、実際のインラインスクリプトで確かめる。
// ブラウザ・ネットワーク・追加のパッケージは使わない。document が無いと画面を作らず、関数だけを module.exports に出す。
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {test} = require('node:test');
const html = fs.readFileSync(path.join(__dirname, '../pages/sake-gamble/index.html'), 'utf8');
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
assert.equal(scripts.length, 1);
const sandbox = {module: {exports: {}}, Date, Math, String, Array, Object, Set, JSON, Number, Error};
vm.runInNewContext(scripts[0], sandbox);
const core = sandbox.module.exports;

function memStore(opts = {}) {
  const m = new Map();
  return {
    getItem: k => (m.has(k) ? m.get(k) : null),
    setItem: (k, v) => { if (opts.setThrows) throw new Error('quota'); m.set(k, v); },
    removeItem: k => { if (opts.removeThrows) throw new Error('blocked'); if (!opts.removeSilentlyFails) m.delete(k); },
    m,
  };
}
const rec = (o = {}) => ({id: 'r-1', date: '2026-12-04', role: 'self', domain: 'alcohol', feeling: 'tired', trigger: 'alone', urge: 'strong', action: 'contact', result: 'helped', behavior: 'none', ...o});

test('体調の確認：救急は urgent、アルコールの離脱の心配は medical、続けるときだけ対処へ', () => {
  assert.equal(core.safetyRoute('emergency', 'gambling'), 'urgent');
  assert.equal(core.safetyRoute('withdrawal', 'alcohol'), 'medical');
  assert.equal(core.safetyRoute('withdrawal', 'both'), 'medical');
  assert.equal(core.safetyRoute('withdrawal', 'gambling'), 'check');
  assert.equal(core.safetyRoute('', 'alcohol'), 'check');
  assert.equal(core.safetyRoute('continue', 'alcohol'), 'coping');
});

test('相談メモ：選んだ項目だけ、選ばなければ空', () => {
  const items = [{id: 'a', text: 'A の文'}, {id: 'b', text: 'B の文'}];
  assert.equal(core.buildMemo({role: 'self', domain: 'alcohol', items, selected: []}), '');
  const memo = core.buildMemo({role: 'self', domain: 'alcohol', items, selected: ['b']});
  assert.match(memo, /B の文/);
  assert.doesNotMatch(memo, /A の文/);
  assert.match(memo, /診断・治療の指示ではありません/);
});

test('記録の検査：知らない値は「答えない」に、家族の記録には本人の欲求・行動を残さない', () => {
  const r = core.sanitizeRecord(rec({feeling: '<script>'}));
  assert.equal(r.feeling, 'skip');
  const f = core.sanitizeRecord(rec({role: 'family'}));
  assert.equal(f.urge, 'skip');
  assert.equal(f.behavior, 'skip');
  assert.equal(core.sanitizeRecord(rec({date: '2026-02-30'})), null);
  assert.equal(core.sanitizeRecord(rec({id: 'X Y'})), null);
});

test('保存と読み込み：往復でき、壊れた形は受け付けない', () => {
  const s = memStore();
  assert.deepEqual({...core.writeSaved(s, [rec()])}, {ok: true});
  assert.equal(core.parseSaved(s.getItem(core.KEY)).length, 1);
  assert.throws(() => core.parseSaved('{"version":2,"records":[]}'));
  assert.throws(() => core.parseSaved(JSON.stringify({version: 1, records: [rec(), rec()]})));  // id の重複
  assert.equal(core.writeSaved(memStore({setThrows: true}), [rec()]).ok, false);
});

test('削除：失敗したら「残っている可能性」を返す', () => {
  const ok = memStore(); ok.setItem(core.KEY, 'x'); ok.setItem('other', 'y');
  assert.equal(core.removeSaved(ok).ok, true);
  assert.equal(ok.getItem('other'), 'y');
  for (const opt of [{removeThrows: true}, {removeSilentlyFails: true}]) {
    const s = memStore(opt); s.setItem(core.KEY, 'x');
    const r = core.removeSaved(s);
    assert.equal(r.ok, false);
    assert.match(r.error, /残っている可能性/);
  }
});

test('esc：HTML に使う文字を変える', () => {
  assert.equal(core.esc('<a href="x">\'&'), '&lt;a href=&quot;x&quot;&gt;&#39;&amp;');
});

test('削除の世代と目印（再レビュー M1）：古い世代の保存は使わず、1件ずつ消した記録は除く。目印に id や日付は残さない', () => {
  const s = memStore();
  // 世代のない以前の保存は、世代がまだ作られていない間だけ使える
  s.setItem(core.KEY, JSON.stringify({version: 1, records: [rec()]}));
  assert.equal(core.liveRecords(s, s.getItem(core.KEY)).length, 1);
  const before = core.readEpoch(s);
  assert.equal(before, '0');
  core.writeSaved(s, [rec(), rec({id: 'r-2'})], before);
  const stale = s.getItem(core.KEY);
  const next = core.newEpoch(s);
  assert.notEqual(next, before);
  assert.equal(core.liveRecords(s, stale), null, '消す前の世代で書かれた保存は使わない');
  core.writeSaved(s, [rec(), rec({id: 'r-2'})], next);
  core.addTombs(s, ['r-1']);
  assert.deepEqual(core.liveRecords(s, s.getItem(core.KEY)).map(r => r.id), ['r-2']);
  const tombs = s.getItem(core.TOMB_KEY);
  assert.doesNotMatch(tombs, /r-1|2026/, '目印は id そのものではない');
  assert.equal(core.tombOf('r-1'), core.tombOf('r-1'));
  assert.notEqual(core.tombOf('r-1'), core.tombOf('r-2'));
  for (let i = 0; i < 450; i++) core.addTombs(s, ['x-' + i]);
  assert.equal(JSON.parse(s.getItem(core.TOMB_KEY)).length, 400, '目印は直近400件まで');
  assert.throws(() => core.parseStore(JSON.stringify({version: 1, epoch: '<x>', records: []})));
});

// ---- 削除の世代の値（2026-12-28：時刻を入れず、乱数だけで作る。確かめ方は tests/epoch_helpers.js） ----
const {NEW_FORM, OLD_FORM_SAMPLE, assertNoClock, countingMath, stuckMath, fixedDate} = require('./epoch_helpers.js');
const {webcrypto} = require('node:crypto');
// 時計や乱数を差し替えた入れ物で、同じスクリプトを動かす
function coreWith(extra) {
  const sb = {module: {exports: {}}, Date, Math, String, Array, Object, Set, JSON, Number, Error, ...extra};
  vm.runInNewContext(scripts[0], sb);
  return sb.module.exports;
}
const FIXED = Date.UTC(2026, 10, 16, 1, 0, 0);

test('削除の世代の値に時刻が入らない。時計が止まっていても、作るたびに違う値になる（2026-12-28）', () => {
  // 上の入れ物には crypto がない＝Math.random で作る道
  const plain = coreWith({Date: fixedDate(FIXED)}), s1 = memStore(), v1 = [];
  for (let i = 0; i < 200; i++) { const v = plain.newEpoch(s1); assert.equal(v, s1.getItem(plain.EPOCH_KEY)); v1.push(v); }
  assertNoClock(v1, FIXED, 'お酒・ギャンブル・crypto なし');
  // ブラウザと同じく crypto があるときは crypto で作り、Math.random は使わない
  const m = countingMath(), real = coreWith({Date: fixedDate(FIXED), Math: m.Math, crypto: webcrypto}), s2 = memStore(), v2 = [];
  m.used = 0;
  for (let i = 0; i < 200; i++) v2.push(real.newEpoch(s2));
  assert.equal(m.used, 0, 'crypto があるのに Math.random を使った');
  assertNoClock(v2, FIXED, 'お酒・ギャンブル・crypto あり');
});

test('前の形の世代（時刻入り）が端末に残っていても、保存はそのまま使える。消すと、いまの形に替わる（2026-12-28）', () => {
  const s = memStore();
  s.setItem(core.EPOCH_KEY, OLD_FORM_SAMPLE);
  assert.equal(core.readEpoch(s), OLD_FORM_SAMPLE);
  core.writeSaved(s, [rec()], OLD_FORM_SAMPLE);
  const stale = s.getItem(core.KEY);
  assert.equal(core.liveRecords(s, stale).length, 1);
  assert.equal(s.getItem(core.EPOCH_KEY), OLD_FORM_SAMPLE, '読んだだけでは世代を書き換えない');
  const next = core.newEpoch(s);
  assert.match(next, NEW_FORM);
  assert.equal(core.liveRecords(s, stale), null, '前の世代で書かれた保存は使わない');
});

test('乱数が壊れていて同じ値しか作れないときは、書けたことにしない（世代が変わらないため）', () => {
  const stuck = coreWith({Math: stuckMath()}), s = memStore();
  const v = stuck.newEpoch(s);
  assert.match(v, NEW_FORM);
  assert.equal(stuck.newEpoch(s), null);
  assert.equal(s.getItem(stuck.EPOCH_KEY), v);
});

test('確かめの道具（tests/epoch_helpers.js）は、時刻の入った値・そろった位置・同じ値・読めない形を見つける', () => {
  const hex = n => Array.from({length: n}, () => Math.floor(Math.random() * 16).toString(16)).join('');
  const many = make => Array.from({length: 20}, make);
  assertNoClock(many(() => hex(32)), FIXED, '乱数だけ');
  const bad = {
    '前の形（36進の時刻＋乱数）': many(() => FIXED.toString(36) + Math.random().toString(36).slice(2, 10)),
    '16進の時刻が先頭': many(() => FIXED.toString(16) + hex(21)),
    '10進の秒が途中': many(() => hex(8) + String(FIXED / 1000) + hex(14)),
    '決まった文字が1つ': many(() => hex(10) + '7' + hex(21)),
    '同じ値が2つ': (v => [...many(() => hex(32)), v, v])(hex(32)),
    '大文字': many(() => hex(32).toUpperCase().replace(/^\d/, 'A')),
    '41文字': many(() => hex(41)),
    '値がない': [...many(() => hex(32)), null],
    '少なすぎる': [hex(32), hex(32)],
  };
  for (const [label, vals] of Object.entries(bad)) assert.throws(() => assertNoClock(vals, FIXED, label), {name: 'AssertionError'}, label);
});
