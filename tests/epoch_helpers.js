// 削除の世代の値（…-epoch-v1 のキーの中身）に、時刻から作った部分がないことを確かめる道具（2026-12-28）。
// tests/test_yachin.cjs・test_sake_gamble.cjs・test_shigoto.cjs・multitab.browser.cjs が使う。
// これ自体はテストではない（名前が .cjs でも test_*.py でもないので、単独では走らない）。
//
// 経緯：2026-12-28 の公開より前は、値が「作った時刻を36進にした8文字＋乱数8文字」で、
// 「すぐ閉じる」「記録を消して閉じる」「保存した内容を消す」などを押した時刻が、端末に残る値から読めた。
// いまは乱数だけ（16進の16文字。長さは前の形と同じ）。ここに時刻を戻すと、このファイルの確かめが落ちる。
const assert = require('node:assert/strict');

// 新しい形：16進の16文字
const NEW_FORM = /^[0-9a-f]{16}$/;
// ページが読むときの確かめ（3ページとも同じ）。外れる値は「世代なし」と読まれ、消す前の保存がまた使われてしまう
const READABLE = /^[a-z0-9]{1,40}$/;
// 前の形の値の例。先頭8文字を36進で読むと 2026-12-27T18:31:03.200Z になる
const OLD_FORM_SAMPLE = 'my66p9nkxjo3gtwb';

// 時刻 ms（ミリ秒）を、値に入りそうな形に直したもの（ミリ秒と秒を、36・32・16・10進で）
function clockForms(ms) {
  const out = new Set();
  for (const n of [ms, Math.floor(ms / 1000)]) for (const radix of [36, 32, 16, 10]) out.add(n.toString(radix));
  return [...out];
}

// 時計を ms に止めたまま作った値の集まり vals に、時刻から作った部分がないことを確かめる。
// ・どの値も、新しい形で、ページが読める形の中にある
// ・時刻を文字にしたものが入っていない
// ・時計が同じでも、毎回違う値になる
// ・同じ位置の文字が、どの値でも同じになる所がない（時刻など、乱数でない部分が決まった位置に入っていれば、そこがそろう。
//   乱数だけの値でたまたまそろうのは、8個で約1700万回に1回、20個ならまず起きない）
function assertNoClock(vals, ms, label = '') {
  assert.ok(vals.length >= 8, `${label}：確かめる値が少なすぎる（${vals.length}個）`);
  const forms = clockForms(ms);
  for (const v of vals) {
    assert.equal(typeof v, 'string', `${label}：値がない`);
    assert.match(v, NEW_FORM, `${label}：16進の16文字でない`);
    assert.match(v, READABLE, `${label}：ページが読める形でない`);
    for (const f of forms) assert.ok(!v.includes(f), `${label}：値に、時刻から作った文字（${f}）が入っている: ${v}`);
  }
  assert.equal(new Set(vals).size, vals.length, `${label}：時計が同じだと、同じ値になることがある`);
  for (let i = 0; i < 16; i++) {
    assert.ok(new Set(vals.map(v => v[i])).size > 1, `${label}：${i + 1}文字目が、どの値でも同じ（乱数でない部分がある）: ${vals.slice(0, 3).join(' ')}`);
  }
}

// Math.random を使った回数を数える Math（crypto があるときに Math.random を使っていないことを確かめる）
function countingMath() {
  const box = {used: 0};
  box.Math = new Proxy(Math, {get: (t, k) => (k === 'random' ? () => { box.used++; return t.random(); } : t[k])});
  return box;
}
// 決まった並びのバイトを返す Math.random（crypto がない道で作る値を、数で確かめるため）。used は呼ばれた回数
function seqMath(bytes) {
  const box = {used: 0};
  box.Math = new Proxy(Math, {get: (t, k) => (k === 'random' ? () => (bytes[box.used++ % bytes.length] + 0.5) / 256 : t[k])});
  return box;
}
// いつも同じ値 v を返す Math.random（乱数が壊れた環境）。v には、数でない値（NaN）や、範囲の外の値（-0.5、Infinity）も渡せる
const stuckMath = (v = 0.5) => new Proxy(Math, {get: (t, k) => (k === 'random' ? () => v : t[k])});
// 何も書き込まずに返る crypto（乱数が壊れた環境。作られる乱数は全部0になる）
const zeroCrypto = () => ({getRandomValues: a => a});
// 決まった8バイトを返す crypto（足し算の結果を、数で確かめるため）
const fixedCrypto = bytes => ({getRandomValues: a => { for (let i = 0; i < a.length; i++) a[i] = bytes[i]; return a; }});
// 乱数が壊れた環境の3つ目の模型：crypto がいつも同じ8バイト（先頭だけ 0x80）を返す。
// 2026-12-28 の2回目の点検で、いまの世代にそのまま足す作り（2の64乗で一回り）では、この値のとき世代が2回でくり返すと分かった
const STUCK_BYTES = [0x80, 0, 0, 0, 0, 0, 0, 0];

// 世代の値の作り方を、ページとは別の書き方（BigInt）で計算したもの。ページが作った値と照らす。
// 前半・後半の8文字ずつを別々の数として、乱数4バイトから 1〜P-1 の数を作り、prev が16進の16文字のときだけ、同じ側の数に足して P で割った余りにする。
// P は 4294967291（2の32乗より小さい、いちばん大きい素数）。素数なので、足す数が毎回同じでも、P 回足すまで同じ値に戻らない
const EPOCH_P = 4294967291n;
function expectedEpoch(prev, bytes) {
  const add = typeof prev === 'string' && NEW_FORM.test(prev);
  let out = '';
  for (let h = 0; h < 2; h++) {
    let r = 0n;
    for (let i = 0; i < 4; i++) r = (r << 8n) | BigInt(bytes[h * 4 + i]);
    r = r % (EPOCH_P - 1n) + 1n;
    if (add) r = (BigInt('0x' + prev.slice(h * 8, h * 8 + 8)) % EPOCH_P + r) % EPOCH_P;
    out += r.toString(16).padStart(8, '0');
  }
  return out;
}
// 足し算を確かめる組み合わせ（いまの世代, 乱数8バイト）。端の値（0、P の前後、2の32乗の手前）を前半・後半に入れてある
const EPOCH_CASES = (() => {
  const halves = [0, 1, 255, 0x80000000, 4294967289, 4294967290, 4294967291, 4294967295];
  const hex8 = n => n.toString(16).padStart(8, '0');
  const bytesOf = (hi, lo) => [hi >>> 24, (hi >>> 16) & 255, (hi >>> 8) & 255, hi & 255, lo >>> 24, (lo >>> 16) & 255, (lo >>> 8) & 255, lo & 255];
  const out = [];
  for (let i = 0; i < halves.length; i++) {
    const a = halves[i], b = halves[(i + 3) % halves.length], c = halves[(i + 5) % halves.length], d = halves[(i + 6) % halves.length];
    out.push([hex8(a) + hex8(b), bytesOf(c, d)], [hex8(c) + hex8(a), bytesOf(b, a)], [null, bytesOf(a, d)]);
  }
  return out;
})();

// 乱数が壊れた環境でも、消すたびに世代が前と違う値に進むことを確かめる。vals は、同じ端末で続けて作った値を順に並べたもの。
// 値が1つでもくり返すと、その間ずっと古いままだった画面の書き戻しが、また使われてしまう
function assertAdvances(vals, label = '') {
  assert.ok(vals.length >= 8, `${label}：確かめる値が少なすぎる（${vals.length}個）`);
  for (const v of vals) { assert.equal(typeof v, 'string', `${label}：値がない`); assert.match(v, NEW_FORM, `${label}：16進の16文字でない`); }
  assert.equal(new Set(vals).size, vals.length, `${label}：世代が前と同じ値に戻った（消す前の内容を知っていた画面の保存が使われてしまう）: ${vals.slice(0, 4).join(' ')}`);
}

// 時計を ms に止めた Date（new Date() も Date.now() も同じ時刻を返す）
function fixedDate(ms) {
  return class Clock extends Date {
    constructor(...a) { super(...(a.length ? a : [ms])); }
    static now() { return ms; }
  };
}
// 時計を ms に止めた performance（ブラウザのもう1つの時計。Date を止めただけでは、こちらから時刻が読める）
const fixedPerformance = ms => ({timeOrigin: ms, now: () => 0});

module.exports = {NEW_FORM, READABLE, OLD_FORM_SAMPLE, STUCK_BYTES, EPOCH_CASES, clockForms, assertNoClock, assertAdvances, expectedEpoch, countingMath, seqMath, stuckMath, zeroCrypto, fixedCrypto, fixedDate, fixedPerformance};
