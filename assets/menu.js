// サイトのメニュー（看板の右上の「メニュー」ボタン）。外部への通信はしない。
// ボタンは HTML では hidden。スクリプトが動いたときだけ出す（動かないときは、ページの下の案内から移れる）。
// 上に出たままの行（.topbar）が、文字を大きくする設定などで高くなったら、上に出したままにしない（2026-12-03）。
// 固定した行が画面の高さの2割（または 112px）を超えるか、下の固定の帯と合わせて25%を超えると、本文を読める高さが減り、キーボードで動かした先も隠れやすいため。
// 判定は行の高さで行い、html に .topbar-free を付ける（assets/menu.css）。外部への通信はしない。
(function () {
  var bar = document.querySelector(".topbar");
  if (!bar || !window.getComputedStyle) return;
  var root = document.documentElement;
  function update() {
    // 開いたメニューの一覧（.site-menu）は行の中に開くので、高さに入れない（開いただけで固定が外れないように）
    var top = bar.getBoundingClientRect().top, bottom = top, kids = bar.children;
    for (var i = 0; i < kids.length; i++) {
      if (kids[i].classList.contains("site-menu") || kids[i].hidden) continue;
      bottom = Math.max(bottom, kids[i].getBoundingClientRect().bottom);
    }
    var pad = parseFloat(window.getComputedStyle(bar).paddingBottom) || 0;
    var h = bottom - top + pad;
    // 家賃編は下にも「すぐ閉じる」の帯が固定されている。上下の固定の合計が画面の高さの25%を超えるときも、上の固定を外す
    var low = 0;
    if (exitBar && window.getComputedStyle(exitBar).position === "fixed") low = exitBar.getBoundingClientRect().height;
    var vh = window.innerHeight;
    root.classList.toggle("topbar-free", h > Math.min(112, vh * 0.2) || h + low > vh * 0.25);
  }
  // 2026-12-07：ほかのページの「すぐ閉じる」の帯（.exit-dock）も同じように数える（全部のページに置いたため）
  var exitBar = document.querySelector(".exit-bar, .exit-dock");
  update();
  window.addEventListener("resize", update);
  if (window.ResizeObserver) { var ro = new ResizeObserver(update); ro.observe(bar); if (exitBar) ro.observe(exitBar); }
})();
(function () {
  var btn = document.querySelector("[data-site-menu]");
  if (!btn) return;
  var nav = document.getElementById(btn.getAttribute("aria-controls"));
  if (!nav) return;
  var label = btn.querySelector(".menu-label");
  function isOpen() { return btn.getAttribute("aria-expanded") === "true"; }
  function set(open, focusBtn) {
    btn.setAttribute("aria-expanded", open ? "true" : "false");
    nav.hidden = !open;
    if (label) label.textContent = open ? "閉じる" : "メニュー";
    if (!open && focusBtn) btn.focus();
  }
  btn.hidden = false;
  btn.addEventListener("click", function () { set(!isOpen()); });
  document.addEventListener("keydown", function (ev) {
    if ((ev.key === "Escape" || ev.key === "Esc") && isOpen()) set(false, true);
  });
  // 開いたまま Tab で本文へ進んだら、本文のフォーカスはそのままにして閉じる。
  // 開いた一覧が本文を押し下げたり覆ったりして、選んだ部品が見えなくならないように（WCAG 2.2 の 2.4.11）
  document.addEventListener("focusin", function (ev) {
    var t = ev.target;
    if (!isOpen() || t === btn || nav.contains(t)) return;
    set(false);
    if (t.scrollIntoView) t.scrollIntoView({ block: "nearest" });
  });
  // 同じページの中へ移るリンク（相談先の一覧など）を押したら閉じる
  nav.addEventListener("click", function (ev) {
    // 別タブで開く操作では、元のタブのメニューとフォーカスを保つ。
    if (ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    if (ev.target.closest && ev.target.closest("a")) set(false);
  });
  // 「戻る」でこのページに戻ったとき、開いたままにしない
  window.addEventListener("pageshow", function () { set(false); });
})();
