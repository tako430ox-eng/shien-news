// 仕事を失ったときのページ（pages/shitsugyo/）の「今日やること」と期限の計算を、実際のインラインスクリプトで確かめる。
// ブラウザ・ネットワーク・追加のパッケージは使わない。
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {test} = require('node:test');
const html = fs.readFileSync(path.join(__dirname, '../pages/shitsugyo/index.html'), 'utf8');
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
assert.equal(scripts.length, 2);  // 2つ目は「すぐ閉じる」（scripts/quick_exit.py、2026-12-06）
let api;
vm.runInNewContext(scripts[0], {window: {__SHITSUGYO_TEST__: x => { api = x; }}, document: {}, Date, Math, String, Array, URLSearchParams});
const D = s => api.parseDate(s);

// 任意継続の期待値は、実装からではなく次の規則と暦から決めた（2026-11-19 確認）。
//  協会けんぽ「退職日の翌日から20日以内（20日目が土日、祝日の場合は翌営業日）」。
//  20日目＝退職日の翌日を1日目として数えた20日目＝退職日＋20日。祝日は内閣府「国民の祝日について」の2026・2027年の表。
const nini = (leave, kenpo = 'company') => api.deadlines({kenpo, ins: 'yes'}, D(leave)).find(d => /任意継続/.test(d.what));
test('期限：会社の健康保険なら国保・年金は14日、任意継続は20日（休日なら翌営業日）、受給期間は1年', () => {
  const ds = api.deadlines({kenpo: 'company', ins: 'yes'}, D('2026-11-30'));
  assert.match(api.label(ds[0].date), /2026年12月14日/);
  // 20日目は 2026-12-20（日）→ 翌営業日 12-21（月）
  assert.match(api.label(nini('2026-11-30').date), /2026年12月21日（月）/);
  assert.ok(ds.some(d => /受給期間/.test(d.what) && /2027年11月30日/.test(api.label(d.date))));
});
test('任意継続：20日目が土日・祝日・連休のときは翌営業日', () => {
  // 外部点検の例：2026-10-26 退職 → 20日目 11-15（日）→ 11-16（月）
  assert.match(api.label(nini('2026-10-26').date), /2026年11月16日（月）/);
  // 20日目が平日なら動かさない：2026-11-04 退職 → 11-24（火）
  assert.match(api.label(nini('2026-11-04').date), /2026年11月24日（火）/);
  // 20日目が祝日（2027-01-11 成人の日）→ 01-12（火）
  assert.match(api.label(nini('2026-12-22').date), /2027年1月12日（火）/);
  // 20日目 2026-05-03（日）、5/4・5/5・5/6 も休み → 05-07（木）
  assert.match(api.label(nini('2026-04-13').date), /2026年5月7日（木）/);
  // 20日目 2026-09-19（土）、9/20（日）9/21（敬老の日）9/22（休日）9/23（秋分の日）→ 09-24（木）
  assert.match(api.label(nini('2026-08-30').date), /2026年9月24日（木）/);
  // 動かしたときは、20日目の日付も書く
  assert.match(nini('2026-10-26').note, /20日目の2026年11月15日（日）/);
  assert.ok(nini('2026-10-26').sure);
});
test('任意継続：年末年始や祝日の表がない年は「確かな期限」として出さない', () => {
  // 20日目 2026-12-29（火）。通常休業で計算した翌営業日は 2027-01-04（月）、今年の確定期限とはしない。
  const ye = nini('2026-12-09');
  assert.match(api.label(api.niniDeadline(D('2026-12-09')).day20), /2026年12月29日（火）/);
  assert.match(api.label(ye.date), /2027年1月4日（月）/);
  assert.equal(ye.sure, false);
  assert.match(ye.note, /年末年始/);
  // 2028年の祝日はまだ公表されていない
  const y28 = nini('2027-12-25');
  assert.equal(y28.sure, false);
  assert.match(y28.note, /公表されていない/);
});
test('期限：休日調整後の申出期限までに支部必着。消印ではない', () => {
  assert.match(nini('2026-11-30').note, /申出期限までに支部に届くように（必着・消印ではありません）/);
});
test('期限：健康保険が「分からない」・未回答なら「会社の健康保険だった場合」と断る', () => {
  for (const kenpo of ['unknown', '']) {
    const ds = api.deadlines({kenpo, ins: 'yes'}, D('2026-11-30'));
    assert.ok(ds.filter(d => /国民健康保険|国民年金|任意継続/.test(d.what)).every(d => /会社の健康保険だった場合/.test(d.what)), kenpo);
  }
  assert.ok(!api.deadlines({kenpo: 'company', ins: 'yes'}, D('2026-11-30')).some(d => /だった場合/.test(d.what)));
});
test('期限：もともと国保・家族の扶養の人には健康保険の切り替えの期限を出さず、年金は「厚生年金だった場合」で残す（2026-12-06 点検）', () => {
  for (const kenpo of ['kokuho', 'family']) {
    const ds = api.deadlines({kenpo, ins: 'yes'}, D('2026-11-30'));
    assert.ok(!ds.some(d => /国民健康保険|任意継続/.test(d.what)), kenpo);
    const n = ds.filter(d => /国民年金/.test(d.what));
    assert.equal(n.length, 1, kenpo);
    assert.match(n[0].what, /（厚生年金に入っていた場合）/);
  }
});
test('計画：もともと国保・家族の扶養でも、厚生年金だった人の年金の手続きを出す（建設国保＋厚生年金など。2026-12-06 点検）', () => {
  for (const kenpo of ['kokuho', 'family']) {
    const p = api.plan({why: 'self', kenpo, ins: 'yes', money: 'ok'}, D('2026-11-25'), D('2026-11-26'));
    const line = all(p).find(x => /厚生年金だったなら、年金の手続きをする/.test(x));
    assert.ok(line, kenpo);
    assert.match(line, /国民年金に切り替える/);
  }
  const u = api.plan({why: 'self', kenpo: 'unknown', ins: 'yes', money: 'ok'}, D('2026-11-25'), D('2026-11-26'));
  assert.ok(all(u).some(x => /厚生年金に入っていたかを確かめる/.test(x)));
});
test('期限：雇用保険に入っていなかった人には受給期間を出さない', () => {
  assert.ok(!api.deadlines({kenpo: 'company', ins: 'no'}, D('2026-11-30')).some(d => /受給期間/.test(d.what)));
});
test('期限：月末・うるう年・年をまたぐ日付（14日）', () => {
  assert.match(api.label(api.deadlines({kenpo: 'company', ins: 'yes'}, D('2027-12-25'))[0].date), /2028年1月8日/);
  assert.match(api.label(api.deadlines({kenpo: 'company', ins: 'yes'}, D('2028-02-20'))[0].date), /2028年3月5日/);
});
test('退職日がないとき・形が違うときは期限を出さない', () => {
  assert.equal(api.deadlines({}, null).length, 0);
  assert.equal(api.parseDate('2026/11/30'), null);
  assert.equal(api.parseDate('<img>'), null);
});
test('まだ辞めていない：署名しないことと労働相談が今日やること', () => {
  const p = api.plan({why: 'notyet'}, null, D('2026-11-18'));
  assert.match(p.today, /署名しない/);
  assert.match(p.today, /総合労働相談コーナー/);
});
const all = p => [p.today, ...p.next];
test('お金が足りない：今日やることは自立相談支援機関への電話。健康保険は選ぶ、年金は別に出る', () => {
  const p = api.plan({why: 'self', money: 'short', kenpo: 'company', ins: 'yes'}, D('2026-11-10'), D('2026-11-18'));
  assert.match(p.today, /自立相談支援/);
  assert.ok(p.next.some(x => /国民健康保険・任意継続・家族の扶養から選ぶ/.test(x)));
  assert.ok(p.next.some(x => /年金の手続き/.test(x) && /配偶者の扶養/.test(x)));
});
test('会社の健康保険：国保への切り替えを決めつけず、3つから選ぶことが先。会社都合なら軽減と免除も出る', () => {
  const p = api.plan({why: 'company', kenpo: 'company', ins: 'yes', money: 'ok'}, D('2026-11-10'), D('2026-11-18'));
  assert.match(p.today, /国民健康保険・任意継続・家族の扶養から選ぶ/);
  assert.ok(!all(p).some(x => /国民健康保険と国民年金の切り替えをする/.test(x)));
  assert.ok(p.next.some(x => /軽減/.test(x)));
  assert.ok(p.next.some(x => /免除/.test(x)));
  assert.ok(p.next.some(x => /ハローワーク/.test(x)));
});
test('外部点検の例：「しばらくは暮らせる」だけ選んだとき、加入先を決めつけず「確かめる」', () => {
  const p = api.plan({why: '', ins: '', kenpo: '', money: 'ok'}, null, D('2026-11-18'));
  assert.match(p.today, /確かめる/);
  assert.ok(!all(p).some(x => /切り替えをする|切り替える/.test(x)));
  const u = api.plan({why: 'self', ins: 'yes', kenpo: 'unknown', money: 'ok'}, null, D('2026-11-18'));
  assert.match(u.today, /確かめる/);
});
test('もともと国保・家族の扶養でも、お金が足りないなら年金の免除の案内は残す', () => {
  for (const kenpo of ['kokuho', 'family']) {
    const p = api.plan({why: 'self', kenpo, ins: 'yes', money: 'short'}, D('2026-11-10'), D('2026-11-18'));
    assert.ok(all(p).some(x => /免除/.test(x)), kenpo);
    assert.ok(!all(p).some(x => /健康保険を、国民健康保険/.test(x)), kenpo);
  }
});
test('年金の免除は14日の期限とは別と書く', () => {
  const p = api.plan({why: 'company', kenpo: 'company', ins: 'yes', money: 'short'}, D('2026-10-01'), D('2026-11-18'));
  assert.ok(all(p).some(x => /免除/.test(x) && /14日の期限とは別/.test(x)));
});
test('任意継続の期限（翌営業日）を過ぎたら、任意継続を選択肢に出さない', () => {
  // 2026-10-26 退職：任意継続の期限は 11-16（月）。11-16 当日はまだ選べる、11-17 は過ぎている
  assert.match(api.plan({kenpo: 'company'}, D('2026-10-26'), D('2026-11-16')).today, /国民健康保険・任意継続・家族の扶養から選ぶ/);
  const p = api.plan({kenpo: 'company'}, D('2026-10-26'), D('2026-11-17'));
  assert.match(p.today, /国民健康保険か家族の扶養から選ぶ/);
  assert.match(p.today, /20日は過ぎています/);
});
test('14日を過ぎたら「過ぎていても早く」と言う', () => {
  const p = api.plan({why: 'self', kenpo: 'company', ins: 'yes'}, D('2026-10-01'), D('2026-11-18'));
  assert.match(p.today, /14日を過ぎていても/);
});
test('雇用保険なし：職業訓練の案内に、テキスト代の自己負担と給付金の条件付きが入る', () => {
  const p = api.plan({why: 'self', kenpo: 'kokuho', ins: 'no'}, D('2026-11-10'), D('2026-11-18'));
  assert.ok(all(p).some(x => /求職者支援制度/.test(x) && /テキスト代は自己負担/.test(x) && /条件に合えば/.test(x)));
});
test('自営業・フリーランス：求職者支援制度を案内し、もともと国保なら役所の切り替えは出さない', () => {
  const p = api.plan({why: 'self', kenpo: 'kokuho', ins: 'self'}, D('2026-11-10'), D('2026-11-18'));
  assert.match(p.today, /求職者支援制度/);
  assert.ok(![p.today, ...p.next].some(x => /切り替え|健康保険を、/.test(x)));
});
test('どの組み合わせでも今日やることが一つ出る', () => {
  for (const why of ['', 'company', 'self', 'notyet', 'unknown'])
    for (const ins of ['', 'yes', 'no', 'unknown'])
      for (const kenpo of ['', 'company', 'kokuho', 'family', 'unknown'])
        for (const money of ['', 'short', 'ok'])
          for (const leave of [null, D('2026-11-10'), D('2026-09-01')]) {
            const p = api.plan({why, ins, kenpo, money}, leave, D('2026-11-18'));
            assert.ok(p.today && p.today.length > 10, JSON.stringify({why, ins, kenpo, money}));
          }
});
test('ページは外のサーバーから読み込まず、入力を送る仕組み（fetch・送信フォーム・保存）を持たない', () => {
  assert.doesNotMatch(html, /<script[^>]+src=/);
  for (const s of scripts) assert.doesNotMatch(s, /fetch\(|XMLHttpRequest|sendBeacon|localStorage|sessionStorage|document\.cookie/);
  assert.doesNotMatch(html, /<form\b/);
});
test('本文：外部点検（2026-11-19）で直した文が残っている', () => {
  assert.match(html, /年金の手続きと、保険料の免除（切り替えは14日以内）/);
  assert.match(html, /期限は14日とは別/);
  assert.match(html, /その月の保険料の納付期限から2年以内/);
  assert.match(html, /世帯主と配偶者の所得も審査されます/);
  assert.match(html, /テキスト代は自己負担/);
  assert.match(html, /配偶者の勤め先を通して/);
  assert.match(html, /高年齢求職者給付金/);
  assert.doesNotMatch(html, /前年の所得にかかわらず/);
  assert.doesNotMatch(html, /今日から2週間/);
  assert.doesNotMatch(html, /やむを得ない欠席を含めて/);
  assert.doesNotMatch(html, /訓練は無料で受けられます/);
});
// ---- 公開版レビュー（2026-11-19）の指摘 1・3・4・5・6・7 ----
test('任意継続：確かでない期限（年末年始）は、一覧で「確かめて」と言い、今日やることでも任意継続を外さない', () => {
  // レビューの再現例：2026-12-09 退職、評価日 2026-12-30。20日目 12-29 は年末年始
  const d = nini('2026-12-09');
  assert.equal(d.sure, false);
  const p = api.plan({kenpo: 'company'}, D('2026-12-09'), D('2026-12-30'));
  assert.match(p.today, /国民健康保険・任意継続・家族の扶養から選ぶ/);
  assert.match(p.today, /確かめる/);
  assert.doesNotMatch(p.today, /20日は過ぎています/);
  // 祝日の表がない年（2028年）も同じ
  const q = api.plan({kenpo: 'company'}, D('2028-03-01'), D('2028-04-01'));
  assert.doesNotMatch(q.today, /20日は過ぎています/);
  // 一覧と今日やることは同じ判定を使う
  assert.equal(api.niniDeadline(D('2026-12-09')).sure, d.sure);
});
test('国保の軽減：自分から辞めた・分からない人にも、やむを得ない事情の軽減の確認を残す', () => {
  for (const why of ['self', 'unknown', '']) {
    const p = api.plan({why, kenpo: 'company', ins: 'yes', money: 'ok'}, D('2026-11-10'), D('2026-11-18'));
    assert.ok(all(p).some(x => /軽くなる場合/.test(x) && /病気/.test(x)), why);
  }
  // 2026-12-07：会社の健康保険だった人の行の中へ、開いたまま移した（畳んだ中に畳んだ欄を入れない）
  assert.match(html, /<h4 id="keigen">解雇・雇止め・病気などで辞めた人は、国民健康保険料が大きく軽くなる場合があります<\/h4>\n<p>離職の時に65歳未満/);
});
test('今日やることの各行から、相談先を探すページと言う文へ直接進める', () => {
  const p = api.plan({why: 'self', money: 'short', kenpo: 'company', ins: 'yes'}, D('2026-11-10'), D('2026-11-18'));
  assert.equal(p.keys.length, 1 + p.next.length);
  assert.match(api.links(p.keys[0], true), /minna-tunagaru\.jp\/ichiran/);
  assert.match(api.links(p.keys[0], true), /href="#say_jiritsu_d"/);
  const hw = p.keys[[p.today, ...p.next].findIndex(x => /ハローワークで求職の申込み/.test(x))];
  assert.match(api.links(hw), /koyou\/hellowork\.html/);
  assert.match(api.links(hw), /#say_hw_d/);
  for (const id of ['say_jiritsu_d', 'say_hw_d', 'say_kaisha_d', 'say_yakusho_d', 'kyushoku', 'hatarakenai']) assert.match(html, new RegExp(`id="${id}"`), id);
});
test('still employed with a shortfall links to a script and copy text that do not assume job loss', () => {
  const p=api.plan({why:'notyet',money:'short'},null,D('2026-11-18'));
  const at=[p.today,...p.next].findIndex(x=>/自立相談支援機関/.test(x));
  assert.notEqual(at,-1);
  const id=api.links(p.keys[at],true).match(/href="#(say_\w+)_d"/)?.[1];
  assert.equal(id,'say_jiritsu');
  const target=html.match(new RegExp(`<details[^>]*id="${id}_d"[^>]*>([\\s\\S]*?)</details>`))[1];
  const copyId=target.match(/data-copy="([^"]+)"/)[1];
  assert.equal(copyId,id);
  const text=target.match(new RegExp(`<p id="${copyId}">([^<]+)</p>`))[1];
  assert.match(text,/家賃や生活費の支払いが難しく/);
  assert.doesNotMatch(text,/仕事を失|退職|離職|辞め/);
});
test('離職票が届かないときは会社だけで止めずハローワークへ。受付時間に16時前を添える', () => {
  const p = api.plan({why: 'self', kenpo: 'kokuho', ins: 'yes'}, D('2026-11-10'), D('2026-11-18'));
  assert.ok(all(p).some(x => /会社にいつ届くか聞き/.test(x) && /ハローワークに相談する/.test(x) && /16時前/.test(x)));
  assert.match(html, /祝日・年末年始を除く）の8時30分〜17時15分で、16時前/);
});
test('職業訓練の出席：育児・介護中や基礎コースの人の例外を書く。すぐ働けないときの延長と傷病手当金も書く', () => {
  assert.match(html, /育児・介護をしている人と、基礎コースを受ける人は、証明できないときも8割以上/);
  assert.match(html, /受給期間の延長/);
  assert.match(html, /傷病手当金/);
  assert.match(html, /2年を過ぎていても相談してください/);
  assert.doesNotMatch(html, /払えないまま放っておかず/);
});

test('窓口への近道は「今日やること」の用件に合わせる（市区町村名があるときは、その用件の検索を主な操作に）', () => {
  const plan = api.plan({kenpo: 'company', money: 'short'}, null, D('2025-11-25'));
  const actions = [plan.today, ...plan.next];
  const city = '埼玉県小川町';
  const linksFor = text => {
    const index = actions.findIndex(action => action.includes(text));
    assert.notEqual(index, -1, text);
    return api.links(plan.keys[index], index === 0, city);
  };
  // 検索の言葉は、市区町村の欄の下のボタン（data-office-query）と同じ
  const q = id => html.match(new RegExp(`id="${id}" data-office-query="([^"]+)"`))[1];
  const url = query => 'https://www.google.com/search?' + new URLSearchParams({q: city + ' ' + query}).toString();
  const esc = s => s.replace(/&/g, '&amp;');
  for (const [k, id] of [['jiritsu', 'officeJiritsu'], ['kokuho', 'officeKokuho'], ['nenkin', 'officeNenkin']]) assert.equal(api.OFFICE[k][0], q(id), k);
  assert.ok(linksFor('自立相談支援機関').includes(esc(url(q('officeJiritsu')))));
  assert.ok(linksFor('健康保険を、').includes(esc(url(q('officeKokuho')))));
  assert.ok(linksFor('年金の手続きをする').includes(esc(url(q('officeNenkin')))));
  assert.ok(!linksFor('失業による免除').includes(esc(url(q('officeKokuho')))));
  assert.ok(!linksFor('健康保険を、').includes(esc(url(q('officeNenkin')))));
  // 今日やることの枠では、主な操作を塗りのボタンにし、Google に送られることをすぐ下に書く
  const big = linksFor('自立相談支援機関');
  assert.match(big, /class="btn primary" href="https:\/\/www\.google\.com\/search\?/);
  assert.match(big, /市区町村名と用件がGoogleに送られ/);
  // 一覧の先頭も残す（補助のリンクへ）
  assert.match(big, /minna-tunagaru\.jp\/ichiran/);
});
test('市区町村名がないときは Google の検索を出さず、一覧か市区町村の欄へ進める', () => {
  for (const k of ['jiritsu', 'kokuho', 'nenkin', 'hw', 'kyu', 'corner', 'check', '']) {
    assert.doesNotMatch(api.links(k, true, ''), /google\.com/, k);
    assert.doesNotMatch(api.links(k, false, ''), /google\.com/, k);
  }
  assert.match(api.links('kokuho', true, ''), /class="btn primary" href="#city"/);
  assert.match(api.links('jiritsu', true, ''), /class="btn primary" href="https:\/\/minna-tunagaru\.jp\/ichiran\/"/);
});
test('項目は「対象・期限・相談先・すること」の順で、ある欄だけを出す。続けてやることは今日やることの枠の外', () => {
  const p = api.plan({why: 'company', kenpo: 'company', ins: 'yes', money: 'short'}, D('2026-11-25'), D('2026-12-02'));
  for (const x of p.items) {
    const f = api.facts(x);
    const order = [...f.matchAll(/<dt>([^<]+)<\/dt>/g)].map(m => m[1]);
    const rank = ['対象', '期限', '相談先', '確かめ方', 'いつ', 'すること'];
    assert.ok(order.length >= 1, x.name);
    assert.ok(order.every((l, i) => i === 0 || ['対象', '期限', 'いつ'].indexOf(order[i - 1]) >= 0 || rank.indexOf(l) >= rank.indexOf(order[i - 1])), order.join());
    assert.equal(order.at(-1), 'すること', x.name);
  }
  // 名前・欄をつないだ文が、テストで見る today・next と同じ
  assert.equal(p.today.split('。')[0], p.items[0].name);
  assert.equal(p.next.length, p.items.length - 1);
  // 続けてやることの置き場所は、今日やることの枠（todayOut）の外
  const tool = html.slice(html.indexOf('id="todayOut"'));
  assert.ok(tool.indexOf('id="nextOut"') > tool.indexOf('</div>'));
  // 未回答の質問を「当てはまらない」として扱わない（健康保険が未回答なら「確かめる」が出る）
  const u = api.plan({why: 'company', money: 'ok'}, null, D('2026-12-02'));
  assert.ok(u.items.some(x => x.name === '辞める前の健康保険と年金を確かめる'));
  assert.ok(u.items.some(x => /ハローワーク/.test(x.name)));
});

// ---- 2026-11-26 外部レビューの反映 ----
test('雇われていたが未加入：まず加入の記録をハローワークで確かめ、求職者支援制度も残す（レビュー6）', () => {
  const p = api.plan({why: 'self', kenpo: 'kokuho', ins: 'no'}, D('2026-11-10'), D('2026-11-18'));
  assert.match(p.today, /給与明細/); assert.match(p.today, /管轄するハローワーク/);
  assert.ok(all(p).some(x => /求職者支援制度/.test(x)));
  assert.ok(!api.deadlines({kenpo: 'company', ins: 'self'}, D('2026-11-30')).some(d => /受給期間/.test(d.what)));
});
test('扶養に入っている人が失業給付を受けるときは、日額が分かった時点で扶養を確かめる（レビュー6）', () => {
  for (const ins of ['yes', 'unknown', '']) {
    const p = api.plan({why: 'self', kenpo: 'family', ins}, D('2026-11-10'), D('2026-11-18'));
    assert.ok(all(p).some(x => /扶養のままでよいか/.test(x)), ins);
  }
  assert.ok(!all(api.plan({why: 'self', kenpo: 'family', ins: 'self'}, D('2026-11-10'), D('2026-11-18'))).some(x => /扶養のままでよいか/.test(x)));
});
test('受給期間は目安として出し、過ぎても「過ぎています」と言い切らない（レビュー4）', () => {
  const d = api.deadlines({kenpo: 'company', ins: 'yes'}, D('2024-01-10')).find(x => /受給期間/.test(x.what));
  assert.equal(d.sure, false); assert.match(d.note, /330日/); assert.match(d.note, /受給資格者証/);
});
test('本文：14日の根拠・給付制限1か月・通所手当のみ・扶養の再確認（レビュー6・7）', () => {
  assert.match(html, /国民健康保険法施行規則第3条/); assert.doesNotMatch(html, /14日以内とする自治体があります/);
  assert.match(html, /原則1か月/); assert.match(html, /通所手当）だけ受けられる/); assert.match(html, /扶養から外れる届出/);
  assert.match(html, /soudan\/sns\//);
});

test('2026–27の年末年始：通常営業日と20日目を区別し、補正候補を確定にしない', () => {
  for (const [leave, raw, candidate, sure] of [
    ['2026-12-08', /12月28日（月）/, /12月28日（月）/, true],
    ['2026-12-09', /12月29日（火）/, /1月4日（月）/, false],
    ['2026-12-12', /1月1日（金）/, /1月4日（月）/, false],
    ['2026-12-14', /1月3日（日）/, /1月4日（月）/, false],
    ['2026-12-15', /1月4日（月）/, /1月4日（月）/, true],
  ]) {
    const n = api.niniDeadline(D(leave));
    assert.match(api.label(n.day20), raw, leave);
    assert.match(api.label(n.date), candidate, leave);
    assert.equal(n.sure, sure, leave);
    if (!sure) {
      assert.match(nini(leave).note, /確定した申出期限ではありません/);
      for (const today of ['2026-12-22', '2026-12-30', '2027-01-05']) {
        const p = api.plan({kenpo: 'company'}, D(leave), D(today));
        assert.match(p.today, /任意継続・家族の扶養/);
        assert.match(p.today, /支部か健康保険組合に確かめる/);
        assert.doesNotMatch(p.today, /20日は過ぎています/);
      }
    }
  }
  const future = api.niniDeadline(D('2027-12-24'));
  assert.equal(future.sure, false);
  assert.equal(future.date.getTime(), future.day20.getTime());
});
test('国保・国民年金：14日目が土休日・年末年始なら期限切れと断定しない', () => {
  for (const [leave, raw, sure] of [
    ['2026-12-09', /2026年12月23日（水）/, true],
    ['2026-12-12', /2026年12月26日（土）/, false],
    ['2026-12-15', /2026年12月29日（火）/, false],
    ['2026-12-18', /2027年1月1日（金）/, false],
    ['2026-12-21', /2027年1月4日（月）/, true],
  ]) {
    const [kokuho, nenkin] = api.deadlines({kenpo:'company'}, D(leave));
    for (const entry of [kokuho, nenkin]) {
      assert.match(api.label(entry.date), raw);
      assert.equal(entry.sure, sure);
      if (!sure) assert.match(entry.note, /市区町村に期限と届け出方法を確かめて/);
    }
    if (!sure) {
      // 2026-12-03：14日目が休日でも、その日を過ぎたら「14日目の目安を過ぎています」を出す（期限切れとは言わず、休日の扱いは市区町村に確かめる）。
      // 前は休日の注意に置き換わり、何日過ぎても過ぎたことが出なかった（第3版のデザイン試作の点検で見つかった現行の問題）
      const p = api.plan({kenpo:'company'}, D(leave), D('2027-01-05'));
      assert.match(p.today, /14日目の目安を過ぎています/);
      assert.match(p.today, /休日の扱いと届け出方法を市区町村に確かめて/);
      assert.doesNotMatch(p.today, /14日を過ぎていても/);
      assert.doesNotMatch(p.today, /期限を過ぎ|期限切れ/);
      // 14日目より前は、過ぎたとは出さない
      const before = api.plan({kenpo:'company'}, D(leave), D(leave));
      assert.doesNotMatch(before.today, /目安を過ぎています/);
    }
  }
});

test('未確定の日付の表示には残日数を付けず、14日目を過ぎたら「目安を過ぎています」の札だけを付ける', () => {
  const today = D('2027-01-05');
  const niniRow = api.deadlineRow(nini('2026-12-09'), today);
  assert.match(niniRow, /休業明けの目安。期限は支部に確認/);
  assert.doesNotMatch(niniRow, /class="tag"|過ぎています|今日まで|あと\d+日/);
  const rows = api.deadlines({kenpo:'company'}, D('2026-12-15')).slice(0, 2);
  for (const d of rows) {
    const htmlRow = api.deadlineRow(d, today);
    assert.match(htmlRow, /14日目の目安。市区町村に確認/);
    assert.match(htmlRow, /class="tag">14日目の目安を過ぎています。できるだけ早く窓口へ確認/);
    assert.doesNotMatch(htmlRow, /class="tag">過ぎています|今日まで|あと\d+日/);
    // 14日目の当日・前日は札を出さない
    for (const t of ['2026-12-28', '2026-12-29']) assert.doesNotMatch(api.deadlineRow(d, D(t)), /class="tag"|過ぎています/);
  }
  assert.match(api.deadlineRow(nini('2026-12-15'), today), /class="tag">過ぎています/);
});
// 2026-11-30 外部レビュー 3：年齢を聞いていないので、「今日やること」の年金の行にも対象年齢を残す（日本年金機構で確認）
test('年金の行：20歳以上60歳未満の条件と、60歳以上は加入の義務がないことを、今日やることの行にも書く', () => {
  const p = api.plan({kenpo: 'company', ins: 'yes', why: 'self'}, D('2026-11-30'), D('2026-12-01'));
  const line = [p.today, ...p.next].find(x => /国民年金に切り替える/.test(x));
  assert.ok(line);
  assert.match(line, /20歳以上60歳未満/);
  assert.match(line, /60歳以上の人は、国民年金に入る義務はありません/);
});
test('section 6 names the verified appeal bodies and deadlines only', () => {
  const html = require('fs').readFileSync(require('path').join(__dirname, '..', 'pages', 'shitsugyo', 'index.html'), 'utf8');
  const sec = html.slice(html.indexOf('<h2 id="tomatta">'), html.indexOf('<h2 id="say">'));
  assert.match(sec, /雇用保険審査官/);
  assert.match(sec, /社会保険審査官/);
  assert.match(sec, /3か月以内/);
  assert.match(sec, /href="\.\.\/yachin\/#after"/);
  assert.doesNotMatch(sec, /国民年金.*審査請求|国民健康保険審査会/);
});
// 2026-12-03 第3版のデザイン試作の点検で見つかった現行の問題：退職日 2026-11-01（14日目は 11/15 日曜）で、12/3 になっても「過ぎています」が出なかった
test('14日目が日曜の退職日 2026-11-01：12/3 には今日やること・期限の行の両方で目安を過ぎたことを出す', () => {
  const p = api.plan({kenpo: 'company'}, D('2026-11-01'), D('2026-12-03'));
  assert.match(p.today, /14日目の目安を過ぎています/);
  const [kokuho] = api.deadlines({kenpo: 'company'}, D('2026-11-01'));
  assert.equal(kokuho.sure, false);
  assert.match(api.deadlineRow(kokuho, D('2026-12-03')), /14日目の目安を過ぎています/);
  assert.doesNotMatch(api.deadlineRow(kokuho, D('2026-11-14')), /目安を過ぎています/);
});
