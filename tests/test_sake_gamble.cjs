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
const {NEW_FORM, READABLE, OLD_FORM_SAMPLE, STUCK_BYTES, EPOCH_CASES, assertNoClock, assertAdvances, expectedEpoch, countingMath, seqMath, stuckMath, zeroCrypto, fixedCrypto, fixedDate, fixedPerformance} = require('./epoch_helpers.js');
const {webcrypto} = require('node:crypto');
// 「入れ物」＝ブラウザを使わずに、ページのスクリプトをそのまま動かす、テスト用の小さな実行環境。時計や乱数を差し替えて、同じスクリプトを動かす
function coreWith(extra) {
  const sb = {module: {exports: {}}, Date, Math, String, Array, Object, Set, JSON, Number, Error, ...extra};
  vm.runInNewContext(scripts[0], sb);
  return sb.module.exports;
}
const FIXED = Date.UTC(2026, 10, 16, 1, 0, 0);

test('削除の世代の値に時刻が入らない。時計が止まっていても、作るたびに違う値になる（2026-12-28）', () => {
  // 上の入れ物には crypto がない＝Math.random で作る道
  // もう1つの時計（performance）も止める
  const plain = coreWith({Date: fixedDate(FIXED), performance: fixedPerformance(FIXED)}), s1 = memStore(), v1 = [];
  for (let i = 0; i < 200; i++) { const v = plain.newEpoch(s1); assert.equal(v, s1.getItem(plain.EPOCH_KEY)); v1.push(v); }
  assertNoClock(v1, FIXED, 'お酒・ギャンブル・crypto なし');
  // ブラウザと同じく crypto があるときは crypto で作り、Math.random は使わない
  const m = countingMath(), real = coreWith({Date: fixedDate(FIXED), performance: fixedPerformance(FIXED), Math: m.Math, crypto: webcrypto}), s2 = memStore(), v2 = [];
  m.used = 0;
  for (let i = 0; i < 200; i++) v2.push(real.newEpoch(s2));
  assert.equal(m.used, 0, 'crypto があるのに Math.random を使った');
  assertNoClock(v2, FIXED, 'お酒・ギャンブル・crypto あり');
});

test('前の形の世代（時刻入り）が端末に残っていても、保存はそのまま使える。消すと、新しい形に替わる（2026-12-28）', () => {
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

test('乱数が壊れていて、いつも同じ値しか返さなくても、作るたびに世代が前と違う値に進む（消す前の保存の書き戻しを使わない）', () => {
  // 前は、時刻の部分が違うので世代が変わった。いまは、いまの世代に乱数を足す（素数で割った余り）ので、乱数がどんな同じ値でも、値が進む
  for (const [label, extra] of [['Math.random がいつも同じ', {Math: stuckMath()}], ['crypto が何も書かない（全部0）', {crypto: zeroCrypto()}], ['crypto がいつも同じ8バイト（先頭だけ 0x80）', {crypto: fixedCrypto(STUCK_BYTES)}]]) {
    const stuck = coreWith(extra), s = memStore(), vals = [];
    let stale = null;
    for (let i = 0; i < 200; i++) {
      const v = stuck.newEpoch(s);
      assert.equal(v, s.getItem(stuck.EPOCH_KEY), label + ' ' + i);
      vals.push(v);
      if (i === 0) { stuck.writeSaved(s, [rec()], v); stale = s.getItem(stuck.KEY); s.removeItem(stuck.KEY); }  // 1回消したあとの世代で書いた保存
    }
    assertAdvances(vals, 'お酒・ギャンブル・' + label);
    assert.equal(stuck.liveRecords(s, stale), null, label + '：2回目に消す前の保存は使わない');
  }
});

test('世代の足し算：いまの世代が16進の16文字のときだけ足す。前の形の値には足さない。前半・後半を別々に、素数で割った余りで足し、いまの値と同じにならない', () => {
  const next = (prev, bytes = [1, 2, 3, 4, 5, 6, 7, 8]) => {
    const c = coreWith({crypto: fixedCrypto(bytes)}), s = memStore();
    if (prev !== null) s.setItem(c.EPOCH_KEY, prev);
    const v = c.newEpoch(s);
    assert.equal(v, s.getItem(c.EPOCH_KEY));
    return v;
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

test('crypto がない道（Math.random）で作る値は、Math.random の返した値と、いまの世代だけで決まる（時計が違っても同じ値）。端末ごとに1回だけ作った値にも、そろった位置がない', () => {
  // 2回目の点検（2026-12-28）で分かった穴：同じ端末で続けて作った値を集めても、足す前の値は最初の1個だけなので、
  // Math.random の道だけに時刻を混ぜる変更を見逃していた（crypto の道は、上の「世代の足し算」が値そのものを照らしている）
  const bytes = [1, 2, 3, 4, 5, 6, 7, 8];
  for (const when of [FIXED, Date.UTC(2027, 2, 4, 5, 6, 7)]) for (const prev of [null, OLD_FORM_SAMPLE, '00000000000000ff']) {
    const m = seqMath(bytes), c = coreWith({Date: fixedDate(when), performance: fixedPerformance(when), Math: m.Math}), s = memStore();
    if (prev !== null) s.setItem(c.EPOCH_KEY, prev);
    m.used = 0;
    assert.equal(c.newEpoch(s), expectedEpoch(prev, bytes), `${when} ${prev}`);
    assert.equal(m.used, 8, 'Math.random を呼ぶのは、値1つにつき8回');
  }
  const plain = coreWith({Date: fixedDate(FIXED), performance: fixedPerformance(FIXED)});
  for (const [label, old] of [['世代がない端末', null], ['前の形の値がある端末', OLD_FORM_SAMPLE]]) {
    const vals = [];
    for (let i = 0; i < 20; i++) { const s = memStore(); if (old) s.setItem(plain.EPOCH_KEY, old); vals.push(plain.newEpoch(s)); }
    assertNoClock(vals, FIXED, 'お酒・ギャンブル・crypto なし・' + label);
  }
});

test('いまの世代を読めなくても（読むと例外を出す保存場所）、新しい世代を書く', () => {
  // 2回目の点検（2026-12-28）で分かった穴：読めないときに書かずに戻る形にしても、落ちるテストがなかった。
  // 書かないと世代が変わらず、消す前の記録を知っていた画面の書き戻しが使われる（前の作りも、読めなくても書いた）
  const before = '00000000000000aa', m = new Map([[core.EPOCH_KEY, before]]);
  let sets = 0;
  const s = {getItem() { throw new Error('read'); }, setItem(k, v) { sets++; m.set(k, String(v)); }, removeItem(k) { m.delete(k); }};
  core.newEpoch(s);
  assert.ok(sets >= 1, '世代を書いていない');
  assert.match(m.get(core.EPOCH_KEY), READABLE);
  assert.notEqual(m.get(core.EPOCH_KEY), before, '世代が変わっていない');
});

test('crypto がなく、Math.random が数でない値や範囲の外の値（NaN・-0.5・Infinity など）を返しても、値は16進の16文字のままで、作るたびに進む', () => {
  // 3回目の点検（2026-12-28）で分かった穴：乱数の1バイトを 0〜255 に収める所（& 255）を外しても、落ちるテストがなかった。
  // 外すと、値が読めない形（世代なしと読まれる）や、14文字の同じ値のままになり、消す前の記録を知っていた画面の書き戻しが使われる
  for (const [label, v, first] of [['NaN', NaN, '0000000100000001'], ['-0.5', -0.5, '8080808180808081'], ['Infinity', Infinity, '0000000100000001'], ['-Infinity', -Infinity, '0000000100000001'], ['-2', -2, '0000000100000001'], ['1e300', 1e300, '0000000100000001']]) {
    const odd = coreWith({Math: stuckMath(v)}), s = memStore(), vals = [];
    for (let i = 0; i < 8; i++) vals.push(odd.newEpoch(s));
    assert.equal(vals[0], first, 'Math.random が ' + label);
    assert.equal(s.getItem(odd.EPOCH_KEY), vals[7]);
    assertAdvances(vals, 'お酒・ギャンブル・Math.random が ' + label);
  }
});

test('確かめの道具（tests/epoch_helpers.js）は、時刻の入った値・そろった位置・同じ値・読めない形を見つける', () => {
  const hex = n => Array.from({length: n}, () => Math.floor(Math.random() * 16).toString(16)).join('');
  const many = make => Array.from({length: 20}, make);
  assertNoClock(many(() => hex(16)), FIXED, '乱数だけ');
  const bad = {
    '前の形（36進の時刻＋乱数）': many(() => FIXED.toString(36) + Math.random().toString(36).slice(2, 10)),
    '16進の時刻が先頭': many(() => FIXED.toString(16) + hex(5)),
    '10進の秒が途中': many(() => hex(3) + String(FIXED / 1000) + hex(3)),
    '決まった文字が1つ': many(() => hex(10) + '7' + hex(5)),
    '同じ値が2つ': (v => [...many(() => hex(16)), v, v])(hex(16)),
    '大文字': many(() => hex(16).toUpperCase().replace(/^\d/, 'A')),
    '41文字': many(() => hex(41)),
    '前の変更の途中の形（32文字）': many(() => hex(32)),
    '値がない': [...many(() => hex(16)), null],
    '少なすぎる': [hex(16), hex(16)],
  };
  for (const [label, vals] of Object.entries(bad)) assert.throws(() => assertNoClock(vals, FIXED, label), {name: 'AssertionError'}, label);
});
