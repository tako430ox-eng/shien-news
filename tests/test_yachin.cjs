// No browser, network, or package dependency: execute the real inline app functions.
// The minimal DOM below supports rendering assertions only, not layout/accessibility.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {test} = require('node:test');
const html = fs.readFileSync(path.join(__dirname, '../pages/yachin/index.html'), 'utf8');
const inline = html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
const hooks = `globalThis.app={niniDeadline,niniText,HOLIDAYS,timeState,refreshIfTimeChanged,renderAll,freshState,decide,renderFirst,renderUrgent,renderCandidates,renderFind,renderPlan,renderAfter,memoText,callScript,landlordScript,checkList,officeOpen,nextWeekdayLabel,yearEndNow,kodokuPhase,kodokuLine,daysLeft,calLink,load,save,clearAll,copyText,setMemo,getState:()=>state,setState:s=>{state=Object.assign(freshState(),s)}};`;
const source = inline.slice(0, inline.lastIndexOf('  renderQuestions();')) + hooks + '\n})();';
function appAt(when='2026-11-16T01:00:00Z', saved=null, extra={}) {  // extra：保存場所に先に置く値（mem）、window に足すもの、差し替える Math、足す部品（globals）
  const elements = new Map(); const handlers = {};
  function el(id) { if (!elements.has(id)) elements.set(id,{id,innerHTML:'',textContent:'',value:'',hidden:false,checked:false,style:{},scrollHeight:100,children:[],classList:{toggle(){},add(){},remove(){}},querySelectorAll(){return []},addEventListener(){}}); return elements.get(id); }
  const at=()=>typeof when==='function'?when():when; // 関数を渡すと、テストの途中で時計を進められる
  class Clock extends Date { constructor(...a) { super(...(a.length?a:[at()])); } static now(){return new Date(at()).getTime();} }
  const mem = new Map(saved===null?[]:[['yachin-tsugi-no-ippo-v1',saved]]);
  for (const [k,v] of extra.mem||[]) mem.set(k,v);
  const context = {Date:Clock,console,setTimeout:()=>0,clearTimeout(){},navigator:{},document:{getElementById:el,querySelectorAll:()=>[],addEventListener:(type,fn)=>{handlers[type]=fn}},window:{addEventListener(){},...(extra.window||{})},localStorage:{getItem:k=>mem.get(k)||null,setItem:(k,v)=>mem.set(k,v),removeItem:k=>mem.delete(k)}};
  if (extra.Math) context.Math = extra.Math;
  Object.assign(context, extra.globals||{});
  vm.createContext(context); vm.runInContext(source,context);
  return {a:context.app,el,mem,handlers};
}
function ids(a){return Array.from(a.decide().c,x=>x.id);}
test('income reduction over two years remains a consultation candidate',()=>{const {a}=appAt(); a.setState({a:{reason:'cut',when:'over2'}}); assert.ok(ids(a).includes('jukyo'));});
test('job loss over two years stays a candidate and explains the 30-day / 4-year extension (2026-11-26 review 4)',()=>{const {a}=appAt(); a.setState({a:{reason:'jobloss',when:'over2'}}); const d=a.decide(); const j=d.c.filter(x=>x.id==='jukyo')[0]; assert.ok(j); assert.match(j.why,/30日以上/); assert.match(j.why,/最長4年/); assert.equal(d.ex.join(''),''); assert.match(a.memoText(d),/仕事を探せなかった期間/);});
test('pension household can ask about relocation independently of rent subsidy',()=>{const {a}=appAt(); a.setState({a:{reason:'pension',work:'retired',move:'ok'}}); assert.ok(ids(a).includes('tenkyo')); assert.ok(!ids(a).includes('jukyo'));});
test('no pension/retirement exclusion from temporary loan with repayment prospect',()=>{const {a}=appAt(); a.setState({a:{reason:'pension',work:'retired',outlook:'back'}}); assert.ok(ids(a).includes('koguchi'));});
test('life emergency overrides eviction and food in first action',()=>{const {a,el}=appAt(); a.setState({a:{rent:'evict'},safety:{life:true,food:true}});a.renderFirst(); assert.match(el('firstOut').innerHTML,/安全|命/); assert.doesNotMatch(el('firstOut').innerHTML,/法テラスに電話/);});
test('life-only first action does not give ordinary rent script',()=>{const {a,el}=appAt();a.setState({safety:{life:true}});a.renderFirst();assert.doesNotMatch(el('firstOut').innerHTML,/say_first_call/);});
test('emergency contacts precede welfare office in mixed urgent panel',()=>{const {a,el}=appAt();a.setState({safety:{life:true,night:true}});a.renderUrgent();const s=el('urgentOut').innerHTML;assert.ok(s.indexOf('tel:119')<s.indexOf('福祉事務所'));});
test('welfare recipient first action is existing caseworker',()=>{const {a,el}=appAt();a.setState({a:{welfare:'yes'}});a.renderFirst();assert.match(el('firstOut').innerHTML,/ケースワーカー/);});
test('holiday is closed and next day skips it',()=>{const {a}=appAt('2026-11-23T01:00:00Z');assert.equal(a.officeOpen(),false);assert.match(a.nextWeekdayLabel(),/11月24日/);});
test('substitute holiday and consecutive holidays skipped',()=>{const {a}=appAt('2026-05-01T10:00:00Z');assert.match(a.nextWeekdayLabel(),/5月7日/);});
test('year end skips through next year opening day',()=>{const {a}=appAt('2026-12-28T10:00:00Z');assert.match(a.nextWeekdayLabel(),/1月4日/);});
test('urgent year-end guidance puts local holiday help before the ordinary reopening estimate',()=>{
  for(const clock of ['2026-12-29T01:00:00Z','2026-12-31T01:00:00Z','2027-01-02T01:00:00Z']) {
    for(const key of ['food','night']) {
      const {a,el}=appAt(clock);
      a.setState({safety:{[key]:true}}); a.renderUrgent();
      const out=el('urgentOut').innerHTML;
      assert.equal(a.officeOpen(),false);
      assert.match(out,/1月4日（月）の朝/);
      assert.match(out,/年末年始 生活相談.*今年の日付・時間と連絡先/);
      assert.ok(out.indexOf('代表番号')<out.indexOf('年末年始 生活相談'));
      assert.ok(out.indexOf('年末年始 生活相談')<out.indexOf('1月4日（月）の朝'));
      assert.match(out,/この日まで待たず/);
      assert.match(out,/tel:0120279338/);
      assert.match(out,/tel:119/);
      assert.match(out,key==='food'?/seikatsuhi\/#shokuhi/:/今夜寝る場所/);
    }
  }
});

test('year-end line is shown only around the year end; the do-not-wait line is always there',()=>{
  // 2026-11-21 は土曜（閉庁）。年末年始の行は出さない
  const {a,el}=appAt('2026-11-21T10:00:00Z');
  a.setState({safety:{food:true}}); a.renderUrgent();
  const out=el('urgentOut').innerHTML;
  assert.equal(a.officeOpen(),false);
  assert.doesNotMatch(out,/年末年始 生活相談/);
  assert.match(out,/この日まで待たず/);
  for(const [clock,want] of [['2026-12-19T03:00:00Z',false],['2026-12-20T03:00:00Z',true],['2027-01-03T03:00:00Z',true],['2027-01-04T12:00:00Z',false]]) {
    assert.equal(appAt(clock).a.yearEndNow(),want,clock);
  }
});
test('#9999: phone/mail end 2027-01-04 10:00 JST, chat ends 22:00 JST, judged separately (内閣府の案内 2026-12-23 確認)',()=>{
  // 時刻は UTC で書く（日本時間は +9時間）
  const cases=[
    ['2026-12-19T14:59:00Z',''],     // 12/19 23:59 まだ出さない
    ['2026-12-19T15:00:00Z','all'],  // 12/20 0:00
    ['2027-01-03T14:59:00Z','all'],  // 1/3 23:59
    ['2027-01-03T15:00:00Z','all'],  // 1/4 0:00（前はここで消えていた）
    ['2027-01-04T00:59:00Z','all'],  // 1/4 9:59
    ['2027-01-04T01:00:00Z','chat'], // 1/4 10:00 電話とメールは終わり
    ['2027-01-04T12:59:00Z','chat'], // 1/4 21:59
    ['2027-01-04T13:00:00Z',''],     // 1/4 22:00 チャットも終わり
    ['2027-12-25T03:00:00Z',''],     // 翌年の年末には出さない
  ];
  for(const [clock,want] of cases){
    const {a}=appAt(clock);
    assert.equal(a.kodokuPhase(),want,clock);
    const line=a.kodokuLine();
    if(want==='all'){assert.match(line,/#9999/);assert.match(line,/電話で相談できます/);assert.match(line,/午前10時から午後10時/);}
    else if(want==='chat'){assert.match(line,/チャット/);assert.match(line,/終わりました/);assert.doesNotMatch(line,/電話で相談できます/);}
    else assert.equal(line,'');
  }
  // 画面：1月4日 0:30（役所は閉まっている）にも行が出る。同じ日の 19:00 はチャットだけ、23:00 は出ない
  const shown=clock=>{const {a,el}=appAt(clock);a.setState({safety:{food:true}});a.renderUrgent();return el('urgentOut').innerHTML;};
  assert.match(shown('2027-01-03T15:30:00Z'),/#9999、通話料無料/);
  assert.doesNotMatch(shown('2027-01-03T15:30:00Z'),/年末年始 生活相談/);
  assert.match(shown('2027-01-04T10:00:00Z'),/午後10時まで使えます/);
  assert.doesNotMatch(shown('2027-01-04T10:00:00Z'),/通話料無料/);
  assert.doesNotMatch(shown('2027-01-04T14:00:00Z'),/孤独・孤立相談ダイヤル/);
  // 境目をまたぐと、開いたままの画面も描き直しの対象になる
  assert.notEqual(appAt('2027-01-04T12:59:00Z').a.timeState(),appAt('2027-01-04T13:00:00Z').a.timeState());
});
test('unknown holiday year does not assert precise next opening date',()=>{const {a}=appAt('2028-01-04T01:00:00Z');assert.equal(a.officeOpen(),false);assert.match(a.nextWeekdayLabel(),/開く|確認/);});
test('Japanese opening hours independent of host timezone',()=>{const {a}=appAt('2026-11-16T00:00:00Z');assert.equal(a.officeOpen(),true);});
test('memo includes urgent living needs and existing welfare status',()=>{const {a}=appAt();a.setState({a:{welfare:'yes'},safety:{night:true,food:true}});const s=a.memoText(a.decide());assert.match(s,/今夜.*寝る/);assert.match(s,/食べ物/);assert.match(s,/生活保護を受け/);});
test('unchecked consultation is not claimed already done to landlord',()=>{const {a}=appAt();a.setState({a:{rent:'now'}});assert.doesNotMatch(a.landlordScript(),/相談しています/);});
test('checklist completion stays attached to content after reordering',()=>{const {a}=appAt();let first=a.checkList('bring',['通帳','契約書']);let key=first.match(/data-chk="([^"]+)"/)[1];a.getState().checks[key]=true;const second=a.checkList('bring',['新しい持ち物','通帳','契約書']);assert.match(second.split('</li>')[1],/ checked/);assert.doesNotMatch(second.split('</li>')[0],/ checked/);});
test('tampered saved nested fields cannot crash app on load',()=>{const {a}=appAt(undefined,JSON.stringify({a:{},safety:null,log:'broken',name:42,after:'unknown'}));a.load();assert.doesNotThrow(()=>{a.decide();a.renderFirst();a.renderAfter();a.memoText(a.decide());});});
test('input is escaped in scripts and search, and calendar disclosure is adjacent',()=>{const {a,el}=appAt();a.setState({city:'<img src=x>',name:'<script>x</script>'});a.renderFirst();a.renderFind();assert.doesNotMatch(el('firstOut').innerHTML,/<script>/);assert.match(el('findOut').innerHTML,/%3Cimg/);assert.match(a.calLink('2026-11-20','相談'),/Google.*送|送.*Google/);});
test('saving is opt in and clear removes the saved app record',()=>{const {a,mem}=appAt();assert.equal(mem.size,0);a.save();assert.equal(mem.size,1);a.clearAll();assert.deepEqual([...mem.keys()],['yachin-tsugi-no-ippo-epoch-v1'],'残るのは削除の世代だけ（中身はない）');});
test('manual memo survives changing answers',()=>{const {a,el}=appAt();a.setState({memoCustom:'自分の言葉',memoBase:'以前',a:{rent:'now'}});a.setMemo();assert.equal(el('memoOut').value,'自分の言葉');assert.equal(el('memoStale').hidden,false);});
test('DV and housing emergency both remain available with safety first',()=>{const {a,el}=appAt();a.setState({safety:{dv:true,night:true}});a.renderFirst();a.renderUrgent();assert.match(el('firstOut').innerHTML,/DV/);assert.match(el('urgentOut').innerHTML,/福祉事務所/);});
test('safety first across all 16 emergency combinations and 6 rent states',()=>{const {a,el}=appAt();for(let bits=0;bits<16;bits++)for(const rent of ['', 'soon','now','late1','late2','evict']){const safety=Object.fromEntries(['night','food','life','dv'].map((k,i)=>[k,!!(bits&(1<<i))]));a.setState({a:{rent},safety});a.renderFirst();a.renderPlan(a.decide());if(safety.life){assert.match(el('firstOut').innerHTML,/まず命と体/);assert.match(el('planOut').innerHTML.split('</li>')[0],/命と体/);}else if(safety.dv)assert.match(el('firstOut').innerHTML,/DV/);else if(safety.night||safety.food)assert.match(el('firstOut').innerHTML,/福祉事務所/);}});
test('all nine consultation outcomes render and escape malicious text',()=>{const {a,el}=appAt();for(const after of ['applied','nocall','notice','next','docs','other','refused','crisis','notyet']){a.setState({after,name:'<img onerror=bad>',a:{nat:'foreign'}});a.renderAfter();assert.ok(el('afterOut').innerHTML.length>100);assert.doesNotMatch(el('afterOut').innerHTML,/<img/);}});
test('calendar end date crosses year without sending name or notes',()=>{const {a}=appAt();a.setState({name:'private-name',afterNote:'private-note'});const s=a.calLink('2026-12-31','相談の予約・期限');assert.match(s,/20261231\/20270101/);assert.doesNotMatch(s,/private/);});
test('deadline count follows Japanese date near midnight',()=>{const {a}=appAt('2026-11-15T16:00:00Z');a.setState({payday:'2026-11-17'});assert.equal(a.daysLeft(),1);});
test('failed storage erasure is not reported as success',()=>{const {a,el,mem}=appAt();a.save();mem.delete=()=>{throw Error('blocked')};a.clearAll();assert.match(el('status').textContent,/削除できません/);});
test('copy failure gives phone number fallback',()=>{const {a,el}=appAt();a.copyText('0570-078374',{textContent:'番号をコピー'});assert.match(el('status').textContent,/コピーできません/);});
test('prerender fills the first screen for readers without JavaScript and leaves the rest of the page as is',()=>{
  const {prerender,render,TARGETS}=require('../scripts/prerender_yachin.cjs');
  const out=prerender(html);
  for(const id of ['firstOut','planOut','candOut','questions','srcList']) assert.doesNotMatch(out,new RegExp('id="'+id+'"[^>]*></'),id);
  assert.match(out,/id="say_first_call">家賃のことで相談したくて電話しました/);
  assert.doesNotMatch(out.slice(out.indexOf('id="firstOut"'),out.indexOf('id="city"')),/閉まっている時間/);
  // 書き込んだ中身を取り除くと、元の HTML（正本）に戻る＝ほかの場所は変えていない
  const parts=render(html); let rest=out.replace(/^<!doctype html>\n<!--[^\n]*-->/,'<!doctype html>');
  for(const id of TARGETS) if(parts[id]) rest=rest.replace(parts[id],'');
  assert.equal(rest,html);
});
test('landlord script states only the chosen reason (pension is not "income decreased")',()=>{const {a}=appAt();
  for (const rent of ['now','late1','soon']) {
    a.setState({a:{rent,reason:'pension'}});const s=a.landlordScript();assert.doesNotMatch(s,/収入が減/,rent);assert.match(s,/年金だけでは/,rent);
    a.setState({a:{rent,reason:'jobloss'}});assert.match(a.landlordScript(),/収入が減/,rent);
    a.setState({a:{rent}});assert.doesNotMatch(a.landlordScript(),/収入が減|年金/,rent);
  }});
test('supporter tip does not present the SNAP study as evidence for family support',()=>{assert.doesNotMatch(html,/研究では、制度の情報を見せるだけより/);assert.match(html,/本人の了解を得たうえで/);});
test('Yorisoi distinguishes main and foreign-language hours wherever offered',()=>{
  const cases=[
    ['2026-11-23T01:00:00Z',{safety:{life:true,night:true}},'renderUrgent','urgentOut'],
    ['2026-11-23T01:00:00Z',{safety:{night:true}},'renderUrgent','urgentOut'],
    ['2026-11-24T01:00:00Z',{safety:{food:true}},'renderUrgent','urgentOut'],
    ['2026-11-23T01:00:00Z',{},'renderFirst','firstOut'],
    ['2026-11-23T01:00:00Z',{after:'notyet'},'renderAfter','afterOut'],
  ];
  for(const [time,state,method,id] of cases){
    const {a,el}=appAt(time);a.setState(state);a[method]();const out=el(id).innerHTML+(id==='firstOut'?el('firstSay').innerHTML:'');
    assert.match(out,/一般の電話相談は24時間.*外国語の電話相談は毎日10時〜22時.*対応する言語/);
    assert.match(out,/href="https:\/\/www\.since2011\.net\/yorisoi\/n2\//);
    assert.equal((out.match(/href="tel:0120279338"/g)||[]).length,1);
  }
});
test('DV Plus shows current channels and no discontinued email in all DV paths',()=>{
  const {a,el}=appAt('2026-11-23T01:00:00Z');
  a.setState({safety:{dv:true,night:true}});a.renderUrgent();
  a.setState({safety:{dv:true}});a.renderFirst();
  const check=out=>{
    assert.match(out,/電話相談は24時間.*チャット相談は12時〜22時.*外国語.*24時間.*プラス相談箱.*1週間をめどに返信/);
    assert.match(out,/href="https:\/\/soudanplus\.jp\//);
    assert.doesNotMatch(out,/メールの相談|soudanplus\.jp\/mail/);
  };
  check(el('urgentOut').innerHTML);check(el('firstOut').innerHTML);
  a.setState({a:{move:'flee'}});a.renderFirst();check(el('firstOut').innerHTML);
});
test('eviction keeps two independent opening windows and an official closed-hours fallback',()=>{
  for(const time of ['2026-11-21T01:00:00Z','2026-11-22T01:00:00Z','2026-11-23T01:00:00Z','2026-11-24T01:00:00Z']){
    const {a,el}=appAt(time);a.setState({a:{rent:'evict'}});a.renderFirst();a.renderPlan(a.decide());
    for(const id of ['firstOut','planOut']){
      const out=el(id).innerHTML;
      assert.match(out,/平日9時〜21時、土曜9時〜17時.*祝日・年末年始を除く/);
      assert.match(out,/sumai-kaiyakukoushin-001\.html/);
      assert.match(out,/裁判所.*期限や期日/);
      assert.doesNotMatch(out,/今日か明日|同じ日に/);
    }
    assert.match(el('planOut').innerHTML,/生活の困りごとの相談窓口の受付時間内に早めに/);
  }
});
test('Yorisoi shows the Fukushima and IP-phone numbers wherever offered (recheck 2026-11-21)',()=>{
  for(const [time,state,method,id] of [['2026-11-23T01:00:00Z',{safety:{life:true}},'renderUrgent','urgentOut'],['2026-11-23T01:00:00Z',{},'renderFirst','firstOut'],['2026-11-23T01:00:00Z',{after:'notyet'},'renderAfter','afterOut']]){
    const {a,el}=appAt(time);a.setState(state);a[method]();const out=el(id).innerHTML+(id==='firstOut'?el('firstSay').innerHTML:'');
    assert.match(out,/福島県からは 0120-279-226/);assert.match(out,/IP電話からは 050-3655-0279/);
  }
  assert.match(html,/第6\.(?:[2-9]|1\d)版、2026年1[12]月\d{1,2}日更新/);
});

// ---- 2026-11-26 外部レビューの反映 ----
test('eviction notice alone: landlord script does not apologise for arrears or give a reason (review 2)',()=>{const {a}=appAt();
  for (const reason of [undefined,'pension','jobloss']) { a.setState({a:reason?{rent:'evict',reason}:{rent:'evict'}}); const s=a.landlordScript();
    assert.doesNotMatch(s,/遅れ|申し訳|収入が減|年金|生活費/,String(reason)); assert.match(s,/退去について連絡を受けました/); }});
test('late rent without a chosen reason does not invent one (review 2)',()=>{const {a}=appAt(); a.setState({a:{rent:'late1'}}); assert.doesNotMatch(a.landlordScript(),/生活費が足りなく|ためです/);});
test('night block and representative-number script use only what was chosen (review 2, 3)',()=>{
  const {a,el}=appAt('2026-11-16T12:00:00Z'); // 21時、役所は閉まっている
  a.setState({safety:{food:true}}); a.renderUrgent(); const u=el('urgentOut').innerHTML;
  assert.doesNotMatch(u,/寝る場所がありません|泊まる場所がありません/); assert.match(u,/食べ物やお金がありません/);
  a.setState({safety:{night:true},city:'〇〇市'}); a.renderFind(); const f=el('findOut').innerHTML;
  assert.match(f,/今、〇〇市にいます。今夜泊まる場所がありません。今日対応できる福祉事務所/); assert.doesNotMatch(f,/自立相談支援機関」や/); assert.doesNotMatch(f,/minna-tunagaru/);
  a.setState({}); a.renderFind(); assert.match(el('findOut').innerHTML,/minna-tunagaru/);});
test('DV memo line does not disclose violence (review 2)',()=>{const {a}=appAt(); a.setState({safety:{dv:true},dvNote:true}); const m=a.memoText(a.decide());
  assert.match(m,/居場所を伝えないでください/); assert.doesNotMatch(m,/暴力/);});
test('110 and 119 are tappable whenever danger or violence is chosen (review 1)',()=>{const {a,el}=appAt();
  for (const k of ['life','dv']) { a.setState({safety:{[k]:true}}); a.renderUrgent(); const u=el('urgentOut').innerHTML; assert.match(u,/href="tel:110"/,k); assert.match(u,/href="tel:119"/,k); }
  const {a:b,el:e2}=appAt('2026-11-16T12:00:00Z'); b.setState({safety:{night:true}}); b.renderUrgent(); assert.match(e2('urgentOut').innerHTML,/href="tel:110"/);});
test('emergency contacts and quick exit work without JavaScript (review 1)',()=>{
  const ns=html.match(/<noscript>([\s\S]*?)<\/noscript>/)[1];
  for (const n of ['tel:110','tel:119','tel:0120279338','tel:0120279889','tel:%238008']) assert.ok(ns.includes(n),n);
  assert.match(ns,/福祉事務所/); assert.match(ns,/閲覧履歴に残ります/);
  assert.match(html,/<a class="quick-exit" id="quickExit" href="https:\/\/tenki\.jp\/"/);});
test('rent arrears are not covered by the housing benefit, and that is said (review 5)',()=>{const {a,el}=appAt();
  a.setState({a:{rent:'late2'}}); const d=a.decide(); a.renderCandidates(d); assert.match(el('candOut').innerHTML,/滞納分）にはあてられません/);
  a.renderPlan(d); assert.match(el('planOut').innerHTML,/滞納分）にはあてられません/);});

test('ordinary first step: action, then city search, then the script to say (external review 2026-11-28 #2)',()=>{
  const {a,el}=appAt('2026-11-23T01:00:00Z');a.setState({});a.renderFirst();
  assert.doesNotMatch(el('firstOut').innerHTML,/say_first_call/);
  assert.match(el('firstOut').innerHTML,/閉まっている時間/);
  assert.match(el('firstSay').innerHTML,/say_first_call/);
  assert.match(el('firstSay').innerHTML,/スクリーンショット/);
  const i=html.indexOf('id="city"'), j=html.indexOf('id="firstSay"');
  assert.ok(i>0 && j>i,'言う文の欄は市区町村の欄より後');
  // 退去・DV・緊急では、選んだ状況の文と連絡先を先頭にまとめる
  a.setState({a:{rent:'evict'}});a.renderFirst();assert.equal(el('firstSay').innerHTML,'');assert.match(el('firstOut').innerHTML,/法テラス/);
});
test('passing a saved payday does not turn future rent worries into arrears on reload', () => {
  const before = appAt('2026-11-30T03:00:00Z');
  before.a.setState({a:{rent:'soon'},payday:'2026-11-30'});
  before.a.save();
  const {a,el} = appAt('2026-12-01T03:00:00Z',before.mem.get('yachin-tsugi-no-ippo-v1'));
  assert.equal(a.load(),true);
  assert.equal(a.daysLeft(),-1);
  a.renderPlan(a.decide());
  assert.match(el('daysOut').innerHTML,/現在の支払い状況を確認/);
  assert.match(a.memoText(a.decide()),/保存した家賃の支払日/);
  for (const text of [a.memoText(a.decide()),a.landlordScript(),el('planOut').innerHTML]) {
    assert.doesNotMatch(text,/まだ払えていません|申し訳ありません|滞納しています/);
  }
  assert.doesNotMatch(el('planOut').innerHTML,/id="say_landlord"/);
  a.setState({a:{rent:'late1'},payday:'2026-11-30'});
  assert.match(a.memoText(a.decide()),/1か月分滞納/);
  assert.match(a.landlordScript(),/支払いが遅れて/);
});
test('welfare recipients find their caseworker, with urgent intake still taking priority', () => {
  const {a,el}=appAt();
  a.setState({a:{welfare:'yes'},city:'例市'});
  a.renderFirst(); a.renderFind();
  assert.match(el('firstOut').innerHTML,/担当のケースワーカー/);
  let found=el('findOut').innerHTML;
  assert.match(found,/検索：例市 福祉事務所 生活保護/);
  assert.match(found,/fukusijimusyo\/index\.html/);
  assert.match(found,/生活保護を受けています。担当のケースワーカーにつないでください/);
  assert.doesNotMatch(found,/minna-tunagaru|自立相談支援機関/);
  a.setState({a:{welfare:'yes'},supporter:true});
  a.renderFind();
  assert.match(el('findOut').innerHTML,/生活保護を受けている方の相談を手伝っています/);
  a.setState({a:{welfare:'yes'},safety:{night:true}});
  a.renderFind(); found=el('findOut').innerHTML;
  assert.match(found,/今夜泊まる場所がありません。今日対応できる福祉事務所/);
});

// 2026-11-30 外部レビュー 1：「家を出たい（暴力などの事情）」と「命の危険」を一緒に選ぶと、DV の番号がどこにも出なかった
test('DV numbers stay on the page for every emergency combination with "flee", and the plan step points to where they are',()=>{const {a,el}=appAt();
  for(let bits=0;bits<16;bits++)for(const move of ['','flee','ok']){const safety=Object.fromEntries(['night','food','life','dv'].map((k,i)=>[k,!!(bits&(1<<i))]));
    a.setState({a:{move},safety});a.renderFirst();a.renderUrgent();a.renderPlan(a.decide());
    const need=safety.dv||move==='flee'; const first=el('firstOut').innerHTML, urgent=el('urgentOut').innerHTML, plan=el('planOut').innerHTML;
    const name=JSON.stringify({move,safety});
    if(!need){assert.doesNotMatch(first+urgent,/0120-279-889/,name);continue;}
    assert.match(first+urgent,/0120-279-889/,name); assert.match(first+urgent,/#8008/,name);
    if(safety.life) assert.match(first,/まず命と体/,name); // 命の安全がいちばん上のまま
    const target=(plan.match(/番号は<a href="#(\w+)">/)||[])[1]; assert.ok(target,name);
    const where=target==='safety'?urgent:first; assert.match(where,/0120-279-889/,name+' -> #'+target);
  }});
// 2026-11-30 外部レビュー 7：支える人と使っているとき、だれが読む文かをそろえる
test('supporter mode: caseworker script is in the supporter voice, and person-voice scripts say who reads them',()=>{const {a,el}=appAt();
  a.setState({supporter:true,a:{welfare:'yes'}});a.renderFirst();a.renderFind();
  const say=el('firstSay').innerHTML; assert.match(say,/手伝/); assert.match(say,/本人は生活保護を受けています/); assert.match(say,/支える人が話すときの文/);
  assert.match(el('findOut').innerHTML,/生活保護を受けている方の相談を手伝っています/);
  a.setState({supporter:true,a:{rent:'evict'}});a.renderFirst();assert.match(el('firstOut').innerHTML,/本人が話すときの文です/);
  a.setState({supporter:true,safety:{night:true}});a.renderUrgent();assert.match(el('urgentOut').innerHTML,/本人が話すときの文です/);
  a.setState({supporter:true,a:{rent:'now'}});a.renderFirst();assert.match(el('firstSay').innerHTML,/支える人が話すときの文/);assert.doesNotMatch(el('firstSay').innerHTML,/本人が話すときの文/);
  a.setState({a:{welfare:'yes'}});a.renderFirst();assert.doesNotMatch(el('firstSay').innerHTML,/話すときの文/); // 一人で使うときは書き添えない
});
// 2026-11-30 外部レビュー 2：開いたまま受付時間や日付をまたいだら、案内を出し直す
test('crossing office hours or midnight with the page open re-renders the guidance',()=>{let now='2026-11-30T07:59:00Z';const {a,el}=appAt(()=>now);
  a.setState({payday:'2026-12-02'});a.renderAll();assert.match(el('daysOut').innerHTML,/あと 2 日/);
  assert.equal(a.refreshIfTimeChanged(),false); // 時刻で変わるものが同じなら出し直さない
  now='2026-11-30T08:00:00Z'; // 日本時間 17:00：窓口が閉まる
  assert.equal(a.refreshIfTimeChanged(),true);assert.match(el('firstOut').innerHTML+el('firstSay').innerHTML,/閉まっている時間/);
  now='2026-11-30T15:00:00Z'; // 日本時間 0:00：日付が変わる
  assert.equal(a.refreshIfTimeChanged(),true);assert.match(el('daysOut').innerHTML,/あと 1 日/);
});
test('notyet offers sumakoma by mail without promising a reply time',()=>{const {a,el}=appAt();a.setState({after:'notyet'});a.renderAfter();const h=el('afterOut').innerHTML;assert.match(h,/sumakoma\.mhlw\.go\.jp\/first-time_users\//);assert.match(h,/sumakoma\.mhlw\.go\.jp\/contact\//);assert.match(h,/返事がいつ来るかは、案内に書かれていません/);assert.doesNotMatch(h,/ケースワーカーへつなぎ戻す/);a.setState({after:'notyet',a:{welfare:'yes'}});a.renderAfter();assert.match(el('afterOut').innerHTML,/ケースワーカーへつなぎ戻す/);});
test('after-application branches separate a spoken refusal from a formal notice and cite only checked rules',()=>{const {a,el}=appAt();
  a.setState({after:'refused'});a.renderAfter();let h=el('afterOut').innerHTML;assert.match(h,/まだ申請していないなら、結果（決定）はまだ出ていません/);assert.doesNotMatch(h,/3か月/);
  a.setState({after:'notice'});a.renderAfter();h=el('afterOut').innerHTML;assert.match(h,/決定を知った日の翌日から3か月以内/);assert.match(h,/通知に書かれた期限/);assert.match(h,/soumu\.go\.jp\/main_sosiki\/gyoukan\/kanri\/fufuku\/gaiyou02\.html/);assert.match(h,/0570-078374/);assert.match(h,/sumakoma\.mhlw\.go\.jp\/first-time_users\//);
  a.setState({after:'nocall'});a.renderAfter();h=el('afterOut').innerHTML;assert.match(h,/原則14日以内/);assert.match(h,/30日たっても通知がない/);assert.match(h,/国の資料では確かめられませんでした/);
  a.setState({after:'docs'});a.renderAfter();h=el('afterOut').innerHTML;assert.match(h,/書類がそろっていなくても申請できます/);
  a.setState({after:'crisis'});a.renderAfter();h=el('afterOut').innerHTML;assert.match(h,/href="#safety"/);assert.match(h,/生活保護法第25条/);
});

// 2026-12-02 見つけやすさの改修：今日やることの枠を「相談先を探す → 相談で伝える → 相談前に準備する」に分ける
test('今日やることの枠は行動ごとの小見出しで分け、入力例は欄の近く、Googleに送ることは検索ボタンの近く', () => {
  const first = html.slice(html.indexOf('<section id="first"'), html.indexOf('<section id="plan"'));
  const f = first.indexOf('id="find-h"'), c = first.indexOf('id="city"'), s = first.indexOf('id="say-h"'), say = first.indexOf('id="firstSay"'), p = first.indexOf('id="prep-h"');
  assert.ok(f > 0 && f < c && c < s && s < say && say < p, '探す→欄→伝える→言う文→準備');
  assert.match(first, /<label for="city">市区町村名<\/label>/);
  assert.match(first, /aria-describedby="cityHint"/);
  const {a, el} = appAt('2026-12-02T01:00:00Z');
  a.setState({city: '八王子市'}); a.renderFind();
  const out = el('findOut').innerHTML;
  assert.ok(out.indexOf('find-links') < out.indexOf('Google に送られ'), '送ることの説明は検索ボタンのすぐ後');
  assert.match(out, /番号が見つからないとき/);
  // 緊急の場面では言う文の段を空にし（CSS で段ごと隠す）、緊急の案内を先に出す
  a.setState({safety: {night: true}}); a.renderFirst();
  assert.equal(el('firstSay').innerHTML, '');
  assert.match(html, /\.first-step:has\(> #firstSay:empty\) \{ display: none; \}/);
});

// 2026-12-02 公開後レビュー1・2：相談後の「まだ食べ物や寝る場所がない」で、選んでいない事情を本人の事実として出さない。
// 緊急の相談先へのリンクは説明の前。つなぎ資金は対象の条件（住居のない離職者・申請の受理・本人名義の口座）を添える。
test('crisis branch tells only the hardships the person chose, links to emergency contacts first, and states loan conditions',()=>{
  const {a,el}=appAt();
  const run=safety=>{a.setState({after:'crisis',safety});a.renderAfter();return el('afterOut').innerHTML;};
  const tellLine=h=>(h.match(/<li>福祉事務所（役所の生活保護の担当）に、[^<]*<\/li>/)||[''])[0];
  let h=run({food:true});
  assert.match(tellLine(h),/「今日・明日の食べ物やお金がない」と、はっきり伝えます/);assert.doesNotMatch(tellLine(h),/寝る場所/);
  h=run({night:true});
  assert.match(tellLine(h),/「今夜寝る場所がない」と、はっきり伝えます/);assert.doesNotMatch(tellLine(h),/食べ物/);
  h=run({night:true,food:true});
  assert.match(tellLine(h),/「今日・明日の食べ物やお金がない」「今夜寝る場所がない」と、はっきり伝えます/);
  h=run({});
  assert.match(tellLine(h),/たとえば/);assert.match(tellLine(h),/当てはまることだけ/);assert.doesNotMatch(tellLine(h),/と、はっきり伝えます/);
  assert.match(h,/「いま、こんなことはありますか」で、当てはまるものを選んでください/);
  for(const s of [{food:true},{night:true},{night:true,food:true},{}]){
    h=run(s);
    assert.ok(h.indexOf('href="#safety"')>=0&&h.indexOf('href="#safety"')<h.indexOf('<ul>'),'緊急の相談先へのリンクが説明の前にある');
    assert.match(h,/住まいのない離職者/);assert.match(h,/申請が受理されている/);assert.match(h,/本人名義/);assert.match(h,/返す必要があります/);
  }
  a.setState({after:'crisis',safety:null});assert.doesNotThrow(()=>a.renderAfter());
});

// 2026-12-02 公開後レビュー4：審査請求の期限は原則3か月。行政不服審査法の1年の上限と、正当な理由による例外も書く
test('notice branch states the 1-year limit and the good-reason exception for administrative appeals',()=>{
  const {a,el}=appAt();a.setState({after:'notice'});a.renderAfter();const h=el('afterOut').innerHTML;
  assert.match(h,/決定の日の翌日から1年/);assert.match(h,/正当な理由があるときは例外/);assert.match(h,/行政不服審査法第18条/);assert.match(h,/期限を過ぎてしまっても/);
});
// 2026-12-05 生活再建の流れ（docs/flow-20261205.md）
test('job loss within two years adds the parallel retirement procedures step with the 14-day deadline and a link to the job-loss page',()=>{const {a,el}=appAt();for(const when of ['within2','unknown',undefined]){a.setState({a:{reason:'jobloss',when,rent:'now'}});a.renderPlan(a.decide());const h=el('planOut').innerHTML;assert.match(h,/data-step="taishoku"/,String(when));assert.match(h,/並行/);assert.match(h,/14日/);assert.match(h,/href="\.\.\/shitsugyo\/#tool"/);}});
test('parallel retirement step is not shown when job loss was over two years ago or the reason is not job loss',()=>{const {a,el}=appAt();for(const s of [{reason:'jobloss',when:'over2'},{reason:'cut'},{reason:'pension'},{reason:'sick'},{}]){a.setState({a:s});a.renderPlan(a.decide());assert.doesNotMatch(el('planOut').innerHTML,/data-step="taishoku"/,JSON.stringify(s));}});
test('parallel retirement step keeps safety first and stays after the urgent welfare office step',()=>{const {a,el}=appAt();a.setState({a:{reason:'jobloss',when:'within2'},safety:{life:true,food:true}});a.renderPlan(a.decide());const h=el('planOut').innerHTML;assert.match(h.split('</li>')[0],/命と体/);assert.ok(h.indexOf('data-step="fukushi"')<h.indexOf('data-step="taishoku"'));});
test('memo request names what to ask after a stalled consultation, only for the chosen outcome',()=>{const {a}=appAt();const base=()=>a.memoText(a.decide());a.setState({});const plain=base();assert.doesNotMatch(plain,/そろえられません|案内されました|使えない/);
  const exp={docs:/書類を、自分ではそろえられません/,nocall:/予定の日を過ぎても/,notice:/申し立て先と期限/,other:/別の窓口を案内されました/,refused:/どの条件に当てはまらなかった/,crisis:/食べ物や寝る場所/,notyet:/相談の進め方/};
  for(const [after,re] of Object.entries(exp)){a.setState({after});const s=base();assert.match(s,re,after);assert.ok(s.indexOf('【お願い】')<s.search(re),after);}
  for(const after of ['applied','next']){a.setState({after});assert.equal(base(),plain,after);}});
test('a rewritten memo is not overwritten when the consultation outcome changes',()=>{const {a,el}=appAt();a.setState({memoCustom:'自分で書いたメモ',memoBase:a.memoText(a.decide())});a.getState().after='docs';a.setMemo();assert.equal(el('memoOut').value,'自分で書いたメモ');assert.equal(el('memoStale').hidden,false);});
test('rent page links to the job-loss and living-cost pages without JavaScript',()=>{const body=html.slice(0,html.indexOf('<script>'));assert.match(body,/href="\.\.\/shitsugyo\/"/);assert.match(body,/href="\.\.\/seikatsuhi\/"/);});
test('retirement step says to choose one of three health insurances and splits pension by dependency (rereview M4)',()=>{const {a,el}=appAt();a.setState({a:{reason:'jobloss',when:'within2',rent:'now'}});a.renderPlan(a.decide());const h=el('planOut').innerHTML;const step=h.slice(h.indexOf('data-step="taishoku"'));
  assert.match(step,/国民健康保険・任意継続・家族の健康保険の扶養から、条件と保険料を比べて1つを選びます/);assert.match(step,/全部の手続きをするのではありません/);
  assert.match(step,/任意継続は条件があり/);assert.match(step,/期限内に届くように/);
  assert.match(step,/第1号/);assert.match(step,/第3号/);assert.match(step,/あなたが扶養していた配偶者/);
  assert.match(step,/href="\.\.\/shitsugyo\/#kenpo-company"/);assert.match(step,/href="\.\.\/shitsugyo\/#nenkin"/);assert.match(step,/家賃の相談の結果を待たずに/);});

// 2026-12-06 公開版の追加点検：任意継続の期限は、暦の20日目と実際に届ける期限を分け、失業編と同じ扱いにする。
{
  const iso = x => x.getFullYear() + '-' + String(x.getMonth() + 1).padStart(2, '0') + '-' + String(x.getDate()).padStart(2, '0');
  const plus = (x, n) => { const y = new Date(x.getTime()); y.setDate(y.getDate() + n); return y; };
  const d20 = leave => plus(new Date(leave + 'T00:00:00'), 20);
  const text = leave => { const {a} = appAt(); return a.niniText(d20(leave), iso, plus); };
  const dl = leave => { const {a} = appAt(); const r = a.niniDeadline(d20(leave)); return [iso(r.date), r.known, r.yearEnd, r.moved]; };
  test('nini deadline: Dec 11 leave falls in the year-end closure, shows Jan 4 only as a guide and says to check the branch', () => {
    assert.deepEqual(dl('2026-12-11'), ['2027-01-04', true, true, true]);
    const s = text('2026-12-11');
    assert.match(s, /20日目は12月31日（木）/); assert.match(s, /年末年始の休み（通常12月29日〜1月3日）/);
    assert.match(s, /休み明けの目安は1月4日（月）ですが、確定した期限ではありません/); assert.match(s, /担当支部<\/a>に締め切りを確かめ/);
    assert.match(s, /必着。消印ではありません/);
    assert.doesNotMatch(s, /12月31日[^。]*までに届くように/);
  });
  test('nini deadline: a weekend 20th day moves to the next business day; a weekday stays', () => {
    assert.deepEqual(dl('2026-11-01'), ['2026-11-24', true, false, true]);   // 20日目 11/21（土）→ 11/23 は祝日 → 11/24（火）
    assert.match(text('2026-11-01'), /20日目の11月21日（土）が土日・祝日のため、翌営業日の<strong>11月24日（火）/);
    assert.deepEqual(dl('2026-11-05'), ['2026-11-25', true, false, false]);
    assert.match(text('2026-11-05'), /<strong>11月25日（水）<\/strong>（20日目）までに届くように/);
  });
  test('nini deadline: a year without a holiday table is not shown as a firm date', () => {
    const r = dl('2028-03-01'); assert.equal(r[1], false);
    assert.match(text('2028-03-01'), /祝日はまだ公表されていない/);
  });
  test('nini deadline: the holiday table is the same as the job-loss page', () => {
    const sh = fs.readFileSync(path.join(__dirname, '../scripts/make_shitsugyo.py'), 'utf8').match(/var HOLIDAYS = \{[\s\S]*?\n  \};/)[0];
    const {a} = appAt();
    for (const y of [2026, 2027]) {
      const want = sh.match(new RegExp(y + ': \\[([^\\]]*)\\]'))[1].replace(/[" ]/g, '').split(',');
      assert.deepEqual(Array.from(a.HOLIDAYS[y]), want);
    }
    assert.deepEqual(Object.keys(a.HOLIDAYS), ['2026', '2027']);
  });
}
test('every source in the list has a check date, so the page never shows 確認：undefined (2026-12-07)',()=>{
  const {prerender}=require('../scripts/prerender_yachin.cjs');
  const out=prerender(html);
  assert.doesNotMatch(out,/確認：(undefined|null|）)/);
  assert.match(out,/確認：\d{4}-\d{2}/);
});

// 2026-12-07 コタローさんの依頼で、「今日やること」は「1 今の状況を選ぶ」の下、「2 やること」の上に置く
test('今日やることは状況選びのすぐ下にあり、場所を指す言葉が並びと合っている', () => {
  const at = (id) => { const i = html.indexOf('<section id="' + id + '"'); assert.ok(i > 0, id); return i; };
  assert.ok(at('safety') < at('evict') && at('evict') < at('situation') && at('situation') < at('first') && at('first') < at('plan'), '緊急 → 退去 → 状況を選ぶ → 今日やること → 手順');
  const situation = html.slice(at('situation'), at('first'));
  assert.match(situation, /下の「今日やること」と手順が変わります/);
  assert.match(situation, /id="questions"><\/div>\s*<p><a class="more" href="#first">/, '質問のすぐ下に、今日やることへ進むリンク');
  assert.doesNotMatch(html, /上の「今日やること」と下の手順/);
  assert.doesNotMatch(html, /いちばん上の「今日やること」/);
  assert.doesNotMatch(html, /すぐ上の<a href="#first">/);
  const first = html.slice(at('first'), at('plan'));
  assert.match(first, /<a class="more" href="#plan">/, '準備の段は、すぐ下の手順へ送る');
  assert.doesNotMatch(first, /href="#situation"/);
});

// 2026-12-08 外部パッチ（家賃と在留の点検）の照合：受けている・受けていた人のメモと次の一歩（docs/review-20261207-rent-followup.md）
test('rent support follow-up memo does not assert which benefit is currently paid', () => {
  const {a,el}=appAt();
  // 受け終わった人も、別の家賃の支援を受けている人も、同じ選択肢を選ぶ
  for (const note of ['6か月前に家賃の補助が終わった','別の家賃支援を受けている','']) {
    a.setState({after:'during',afterNote:note});
    a.setMemo();
    const memo=el('memoOut').value;
    assert.match(memo,/【お願い】\n家賃の支援について相談したいです/);
    assert.doesNotMatch(memo,/住居確保給付金を受けています/);
    if (note) assert.ok(memo.includes(note));
  }
});

test('rent grant follow-up separates interruption, welfare application, and emergency support', () => {
  const {a,el}=appAt();
  a.setState({after:'during'});
  a.renderAfter();
  const out=el('afterOut').innerHTML;
  assert.match(out,/病気やけがで仕事を探せなくなった/);
  assert.match(out,/中断.*再開/);
  assert.match(out,/メールなどで連絡できるか/);
  assert.match(out,/終わるのを待たず、福祉事務所に生活保護を申請できます/);
  assert.match(out,/どの月の家賃に支給されたか/);
  assert.match(out,/href="\.\.\/seikatsuhogo\/"/);
  assert.match(out,/href="\.\.\/byouki\/"/);
  assert.match(out,/href="#safety"/);
  assert.ok(out.indexOf('href="#safety"')<out.indexOf('<ul>'));
  assert.match(out,/001472178\.pdf#page=24/);
  assert.match(out,/001506373\.pdf#page=76/);
});

// ---- 削除の世代の値（2026-12-28：時刻を入れず、乱数だけで作る。確かめ方は tests/epoch_helpers.js） ----
const {NEW_FORM, READABLE, OLD_FORM_SAMPLE, STUCK_BYTES, EPOCH_CASES, assertNoClock, assertAdvances, expectedEpoch, countingMath, seqMath, stuckMath, zeroCrypto, fixedCrypto, fixedPerformance} = require('./epoch_helpers.js');
const {webcrypto} = require('node:crypto');
const Y_KEY='yachin-tsugi-no-ippo-v1', Y_EPOCH='yachin-tsugi-no-ippo-epoch-v1', FIXED='2026-11-16T01:00:00Z';
// 「入れ物」＝ブラウザを使わずに、ページのスクリプトをそのまま動かす、テスト用の小さな実行環境（上の appAt）。時計・乱数・保存場所を差し替えられる
const PERF={globals:{performance:fixedPerformance(Date.parse(FIXED))}};  // もう1つの時計（performance）も止める
test('削除の世代の値に時刻が入らない。時計が止まっていても、消すたびに違う値になる（2026-12-28）',()=>{
  // このテストの入れ物には crypto がない＝Math.random で作る道
  const plain=appAt(FIXED,null,PERF), v1=[];
  for(let i=0;i<60;i++){plain.a.clearAll();v1.push(plain.mem.get(Y_EPOCH));}
  assertNoClock(v1,Date.parse(FIXED),'家賃編・crypto なし');
  // ブラウザと同じく crypto があるときは crypto で作り、Math.random は使わない
  const m=countingMath(), real=appAt(FIXED,null,{window:{crypto:webcrypto},Math:m.Math,...PERF}), v2=[];
  m.used=0;
  for(let i=0;i<60;i++){real.a.clearAll();v2.push(real.mem.get(Y_EPOCH));}
  assert.equal(m.used,0,'crypto があるのに Math.random を使った');
  assertNoClock(v2,Date.parse(FIXED),'家賃編・crypto あり');
});
test('前の形の世代（時刻入り）が端末に残っていても、保存はそのまま使える。消すと、新しい形に替わる（2026-12-28）',()=>{
  const first=appAt(FIXED,null,{mem:[[Y_EPOCH,OLD_FORM_SAMPLE]]});
  first.a.setState({city:'架空市'});first.a.save();
  const raw=first.mem.get(Y_KEY);
  assert.equal(JSON.parse(raw).ep,OLD_FORM_SAMPLE);
  const next=appAt(FIXED,raw,{mem:[[Y_EPOCH,OLD_FORM_SAMPLE]]});
  assert.equal(next.a.load(),true);assert.equal(next.a.getState().city,'架空市');
  assert.equal(next.mem.get(Y_EPOCH),OLD_FORM_SAMPLE,'読んだだけでは世代を書き換えない（書き換えると、この保存が古い世代として捨てられる）');
  next.a.clearAll();
  assert.match(next.mem.get(Y_EPOCH),NEW_FORM);
  next.mem.set(Y_KEY,raw);  // 前の世代で書かれた保存が書き戻された
  assert.equal(next.a.load(),false);assert.equal(next.mem.has(Y_KEY),false,'使わずに消す');
});
test('乱数が壊れていて、いつも同じ値しか返さなくても、消すたびに世代が前と違う値に進む（消す前の保存の書き戻しを使わない）',()=>{
  // 前は、時刻の部分が違うので世代が変わった。いまは、いまの世代に乱数を足す（素数で割った余り）ので、乱数がどんな同じ値でも、値が進む
  for(const [label,extra] of [['Math.random がいつも同じ',{Math:stuckMath()}],['crypto が何も書かない（全部0）',{window:{crypto:zeroCrypto()}}],['crypto がいつも同じ8バイト（先頭だけ 0x80）',{window:{crypto:fixedCrypto(STUCK_BYTES)}}]]){
    const {a,el,mem}=appAt(FIXED,null,extra), vals=[];
    let stale=null;
    for(let i=0;i<40;i++){
      a.clearAll();vals.push(mem.get(Y_EPOCH));
      assert.doesNotMatch(el('status').textContent,/防ぐ印を残せません/,label+' '+i);
      if(i===0){a.setState({city:'架空市'});a.save();stale=mem.get(Y_KEY);}  // 1回消したあとの世代で書いた保存
    }
    assertAdvances(vals,'家賃編・'+label);
    assert.equal(JSON.parse(stale).ep,vals[0]);
    mem.set(Y_KEY,stale);  // 2回目に消す前の内容を知っていた画面が、あとから書き戻した
    assert.equal(a.load(),false,label);assert.equal(mem.has(Y_KEY),false,label+'：使わずに消す');
  }
});
test('世代の足し算：いまの世代が16進の16文字のときだけ足す。前の形の値には足さない。前半・後半を別々に、素数で割った余りで足し、いまの値と同じにならない',()=>{
  const bytes=[1,2,3,4,5,6,7,8];
  const next=(prev,b=bytes)=>{const {a,mem}=appAt(FIXED,null,{mem:prev===null?[]:[[Y_EPOCH,prev]],window:{crypto:fixedCrypto(b)}});a.clearAll();return mem.get(Y_EPOCH);};
  assert.equal(next(null),'0102030505060709','世代なし：乱数から作った数そのまま（前半・後半とも、乱数に1を足した数）');
  assert.equal(next(OLD_FORM_SAMPLE),'0102030505060709','前の形：足さない（前の形の中身を持ち越さない）');
  assert.equal(next('0123456789abcdef0123456789abcdef'),'0102030505060709','32文字の値：足さない');
  assert.equal(next('00000000000000ff'),'0102030505060808','後半の繰り上がりは、前半に持ち込まない');
  assert.equal(next('ffffffffffffffff'),'010203090506070d','P 以上の数は、P で割った余り（4）にしてから足す');
  assert.equal(next('fffffffafffffffa',[0,0,0,0,0,0,0,0]),'0000000000000000','P-1 に1を足すと、0に戻る');
  assert.equal(next('0000000700000007',[0,0,0,0,0,0,0,0]),'0000000800000008','乱数が全部0のときは、前半・後半に1ずつ足す');
  assert.equal(next('8000000000000001',STUCK_BYTES),'0000000600000002');
  // 端の値の組み合わせを、別の書き方（BigInt）の計算と照らす。どれも、いまの値と同じにならない
  for(const [prev,b] of EPOCH_CASES){const v=next(prev,b);assert.equal(v,expectedEpoch(prev,b),`${prev} ${b}`);assert.notEqual(v,prev);assert.match(v,NEW_FORM);}
});

test('crypto がない道（Math.random）で作る値は、Math.random の返した値と、いまの世代だけで決まる（時計が違っても同じ値）。端末ごとに1回だけ消した値にも、そろった位置がない',()=>{
  // 2回目の点検（2026-12-28）で分かった穴：同じ端末で続けて消した値を集めても、足す前の値は最初の1個だけなので、
  // Math.random の道だけに時刻を混ぜる変更を見逃していた（crypto の道は、上の「世代の足し算」が値そのものを照らしている）
  const bytes=[1,2,3,4,5,6,7,8];
  for(const when of [FIXED,'2027-03-04T05:06:07Z'])for(const prev of [null,OLD_FORM_SAMPLE,'00000000000000ff']){
    const m=seqMath(bytes), t=appAt(when,null,{mem:prev===null?[]:[[Y_EPOCH,prev]],Math:m.Math,globals:{performance:fixedPerformance(Date.parse(when))}});
    m.used=0;t.a.clearAll();
    assert.equal(t.mem.get(Y_EPOCH),expectedEpoch(prev,bytes),`${when} ${prev}`);
    assert.equal(m.used,8,'Math.random を呼ぶのは、値1つにつき8回');
  }
  for(const [label,memInit] of [['世代がない端末',[]],['前の形の値がある端末',[[Y_EPOCH,OLD_FORM_SAMPLE]]]]){
    const vals=[];
    for(let i=0;i<20;i++){const t=appAt(FIXED,null,{mem:memInit,...PERF});t.a.clearAll();vals.push(t.mem.get(Y_EPOCH));}
    assertNoClock(vals,Date.parse(FIXED),'家賃編・crypto なし・'+label);
  }
});
test('いまの世代を読めなくても（読むと例外を出す保存場所）、消すときは新しい世代を書く',()=>{
  // 2回目の点検（2026-12-28）で分かった穴：読めないときに書かずに戻る形にしても、落ちるテストがなかった。
  // 書かないと世代が変わらず、消す前の内容を知っていた画面の書き戻しが使われる（前の作りも、読めなくても書いた）
  const before='00000000000000aa', m=new Map([[Y_EPOCH,before]]);let sets=0;
  const ls={getItem(){throw new Error('read');},setItem(k,v){sets++;m.set(k,String(v));},removeItem(k){m.delete(k);}};
  const {a}=appAt(FIXED,null,{globals:{localStorage:ls}});
  a.clearAll();
  assert.ok(sets>=1,'世代を書いていない');
  assert.match(m.get(Y_EPOCH),READABLE);
  assert.notEqual(m.get(Y_EPOCH),before,'世代が変わっていない');
});
test('crypto がなく、Math.random が数でない値や範囲の外の値（NaN・-0.5・Infinity など）を返しても、値は16進の16文字のままで、消すたびに進む',()=>{
  // 3回目の点検（2026-12-28）で分かった穴：乱数の1バイトを 0〜255 に収める所（& 255）を外しても、落ちるテストがなかった。
  // 外すと、値が読めない形（世代なしと読まれる）や、14文字の同じ値のままになり、消す前の内容を知っていた画面の書き戻しが使われる
  for(const [label,v,first] of [['NaN',NaN,'0000000100000001'],['-0.5',-0.5,'8080808180808081'],['Infinity',Infinity,'0000000100000001'],['-Infinity',-Infinity,'0000000100000001'],['-2',-2,'0000000100000001'],['1e300',1e300,'0000000100000001']]){
    const {a,mem}=appAt(FIXED,null,{Math:stuckMath(v)}), vals=[];
    for(let i=0;i<8;i++){a.clearAll();vals.push(mem.get(Y_EPOCH));}
    assert.equal(vals[0],first,'Math.random が '+label);
    assertAdvances(vals,'家賃編・Math.random が '+label);
  }
});
test('「全部消す」は、先に世代を変えてから、保存の本体を消す',()=>{
  // 3回目の点検（2026-12-28）で分かった、前からのテストの穴：この順番を入れ替えても、落ちるテストがなかった。
  // 先に世代を変えておけば、本体を消す所で止まっても、残った保存は古い世代のものとして使われない
  const ops=[], m=new Map();
  const ls={getItem:k=>m.has(k)?m.get(k):null,setItem(k,v){ops.push('set '+k);m.set(k,String(v));},removeItem(k){ops.push('remove '+k);m.delete(k);}};
  const {a}=appAt(FIXED,null,{globals:{localStorage:ls}});
  a.setState({city:'架空市'});a.save();
  assert.ok(m.has(Y_KEY),'保存がある');
  ops.length=0;a.clearAll();
  assert.deepEqual(ops.slice(0,2),['set '+Y_EPOCH,'remove '+Y_KEY]);
  assert.equal(m.has(Y_KEY),false);
});

// 2026-12-28：暴力を選んだときの案内に、「すぐ閉じる」のあとの履歴の説明が、画面に出ること。
// 文は、開く行の中の段落（#exitRireki）の頭と同じ（文の正本は scripts/quick_exit.py の history_after_exit。
// 文字がそろっていることは tests/test_history_after_exit_20261228.py が見る。ここは、選んだときに出ることを見る）。
test('暴力を選んだときの案内に、履歴の説明の段落が出る。選んでいないときは出ない',()=>{
  // #exitRireki は、正本の4つの文のあとに、TAIL で始まる文が続く
  const TAIL='履歴の消し方は、ブラウザによって違います。';
  const m=html.match(/<p class="small" id="exitRireki">([^<]*)<\/p>/);
  assert.ok(m,'#exitRireki の段落が見つからない。段落の形を変えたら、このテストの読み方と tests/test_history_after_exit_20261228.py も直す');
  const k=m[1].indexOf(TAIL);
  assert.ok(k>0,'#exitRireki に、続きの文の頭（'+TAIL+'）が見つからない。続きの文を直したら、このテストの TAIL も直す');
  const text=m[1].slice(0,k);
  assert.match(text,/^履歴を消すときは、履歴の一覧から、このサイトの行と、天気予報のページの行を、残さず消してください。/,
    '正本の文を直したら、このテストの頭の文も直す（scripts/quick_exit.py の history_after_exit）');
  const para='<span class="small">このページを開いたことは、ブラウザの閲覧履歴に残ります。'+text+'</span>';
  const shown=safety=>{const {a,el}=appAt();a.setState({safety});a.renderUrgent();return el('urgentOut').innerHTML;};
  // 暴力を選んだときは、ほかに何を選んでいても出る（今夜の寝る場所、食べ物、命の危険の、8通り）
  for(const night of [false,true]) for(const food of [false,true]) for(const life of [false,true]){
    const safety={dv:true,night,food,life};
    const s=shown(safety);
    const i=s.indexOf('「この端末に保存」は押さないでください。</span>'), j=s.indexOf(para);
    assert.ok(i>0&&j>i, JSON.stringify(safety)+'：履歴の説明の段落が、保存を押さない、という段落のあとに出ていない');
    assert.equal(s.split(text).length-1,1, JSON.stringify(safety)+'：履歴の説明が、ちょうど1回出る');
  }
  // 暴力を選んでいないときは、出ない（7通り）
  for(const night of [false,true]) for(const food of [false,true]) for(const life of [false,true]){
    if(!night&&!food&&!life) continue;
    assert.doesNotMatch(shown({night,food,life}),/天気予報のページの行/, JSON.stringify({night,food,life})+'：暴力を選んでいないのに、履歴の説明が出ている');
  }
});
