// 削除の世代の値（…-epoch-v1 のキーの中身）に、時刻から作った部分がないことを確かめる道具（2026-12-28）。
// tests/test_yachin.cjs・test_sake_gamble.cjs・test_shigoto.cjs・multitab.browser.cjs が使う。
// これ自体はテストではない（名前が .cjs でも test_*.py でもないので、単独では走らない）。
//
// 経緯：2026-12-28 より前は、値が「作った時刻を36進にした8文字＋乱数8文字」で、
// 「すぐ閉じる」「記録を消して閉じる」「保存した内容を消す」などを押した時刻が、端末に残る値から読めた。
// いまは乱数だけ（16進の32文字）。ここに時刻を戻すと、このファイルの確かめが落ちる。
const assert = require('node:assert/strict');

// いまの形：16進の32文字
const NEW_FORM = /^[0-9a-f]{32}$/;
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
//   乱数だけの値でたまたまそろうのは、8個で約800万回に1回、20個ならまず起きない）
function assertNoClock(vals, ms, label = '') {
  assert.ok(vals.length >= 8, `${label}：確かめる値が少なすぎる（${vals.length}個）`);
  const forms = clockForms(ms);
  for (const v of vals) {
    assert.equal(typeof v, 'string', `${label}：値がない`);
    assert.match(v, NEW_FORM, `${label}：16進の32文字でない`);
    assert.match(v, READABLE, `${label}：ページが読める形でない`);
    for (const f of forms) assert.ok(!v.includes(f), `${label}：値に、時刻から作った文字（${f}）が入っている: ${v}`);
  }
  assert.equal(new Set(vals).size, vals.length, `${label}：時計が同じだと、同じ値になることがある`);
  for (let i = 0; i < 32; i++) {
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

// 時計を ms に止めた Date（new Date() も Date.now() も同じ時刻を返す）
function fixedDate(ms) {
  return class Clock extends Date {
    constructor(...a) { super(...(a.length ? a : [ms])); }
    static now() { return ms; }
  };
}

module.exports = {NEW_FORM, READABLE, OLD_FORM_SAMPLE, clockForms, assertNoClock, countingMath, stuckMath, fixedDate};
