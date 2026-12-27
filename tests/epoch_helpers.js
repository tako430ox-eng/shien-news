// 削除の世代の値（…-epoch-v1 のキーの中身）に、時刻から作った部分がないことを確かめる道具（2026-12-28）。
// tests/test_yachin.cjs・test_sake_gamble.cjs・test_shigoto.cjs・multitab.browser.cjs が使う。
// これ自体はテストではない（名前が .cjs でも test_*.py でもないので、単独では走らない）。
//
// 経緯：2026-12-28 より前は、値が「作った時刻を36進にした8文字＋乱数8文字」で、
// 「すぐ閉じる」「記録を消して閉じる」「保存した内容を消す」などを押した時刻が、端末に残る値から読めた。
// いまは乱数だけ（16進の16文字。長さは前の形と同じ）。ここに時刻を戻すと、このファイルの確かめが落ちる。
const assert = require('node:assert/strict');

// いまの形：16進の16文字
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
// ・どの値も、いまの形で、ページが読める形の中にある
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
// いつも同じ値を返す Math.random（乱数が壊れた環境）
const stuckMath = () => new Proxy(Math, {get: (t, k) => (k === 'random' ? () => 0.5 : t[k])});
// 何も書き込まずに返る crypto（乱数が壊れた環境。作られる乱数は全部0になる）
const zeroCrypto = () => ({getRandomValues: a => a});
// 決まった8バイトを返す crypto（足し算の結果を、数で確かめるため）
const fixedCrypto = bytes => ({getRandomValues: a => { for (let i = 0; i < a.length; i++) a[i] = bytes[i]; return a; }});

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

module.exports = {NEW_FORM, READABLE, OLD_FORM_SAMPLE, clockForms, assertNoClock, assertAdvances, countingMath, stuckMath, zeroCrypto, fixedCrypto, fixedDate, fixedPerformance};
