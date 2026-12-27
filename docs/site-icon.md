# 検索結果のアイコンとサイト名（2026-12-04）

## きっかけ

コタローさんの依頼（2026-12-04）：検索結果にアイコンが出るようにする。サイト名の欄も、github で始まる表示ではなく、このサイトの名前が出るようにする。
スマホの Google 検索で「くらしの助け舟」を検索すると、1件目はトップ（題名は新しいもの）だが、アイコンは汎用の地球儀、サイト名の欄は「GitHub Pages documentation」、URL は https://tako430ox-eng.github.io と出ていた。

## Google の決まり（公式資料で確かめたこと）

- アイコン：「Google Search only supports one favicon per site, where a site is defined by the hostname.」サブディレクトリ（例 https://example.com/news）は対象外で、ホストのトップに置いたものがサブディレクトリにも使われる。正方形・8px 以上（48px より大きいものを勧める）、形式は BMP・GIF・ICO・PNG・JPEG・PPM・TIFF（SVG は挙がっていない）。Googlebot がトップを、Googlebot-Image がアイコンのファイルを読めること。反映には数日から数週間。条件を満たしても出るとは限らない。
  出典：https://developers.google.com/search/docs/appearance/favicon-in-search （2026-10-27 更新）
- サイト名：「Google Search does not support site names at the subdirectory level.」サイトはドメインかサブドメイン単位。WebSite の構造化データ（name と url）は、ドメインまたはサブドメインの一番上の URL に置く。
  出典：https://developers.google.com/search/docs/appearance/site-names （2025-12-10 更新）

このサイトは https://tako430ox-eng.github.io/shien-news/ というサブディレクトリにあるので、Google が読むのは https://tako430ox-eng.github.io/ のほう。2026-12-04 に開くと「Site not found · GitHub Pages」（404、/favicon.ico と /robots.txt も 404）。404 の画面に「GitHub Pages」「documentation」の文字があり、サイト名の欄の「GitHub Pages documentation」はこの画面から作られたと推測している（Google は理由を示していない）。

## したこと

1. このサイトの全ページにアイコンを指定した（`scripts/build.py` の `add_icons`、画像は `assets/icons/`、作り方は `scripts/make_icons.cjs`）。ブラウザのタブ・ブックマーク・ホーム画面への追加（iPhone は apple-touch-icon、Android は `assets/site.webmanifest`）に効く。manifest の display は browser（アプリのように開かず、家賃編の「すぐ閉じる」などブラウザの動きを保つ）。**これだけでは検索結果は変わらない**（上の決まりのため）。
2. ホストのトップに置くページを `host-root/` に用意した（サイト名の WebSite 構造化データ、同じアイコン、/shien-news/ への案内、robots.txt）。公開するには、GitHub に `tako430ox-eng.github.io` という名前の公開リポジトリが要る。2026-12-04 にコタローさんが作り（カードで「ホストのトップを作る」を選択）、同日 host-root/ の中身を置いて公開した（Pages は名前の決まりで自動で有効になった）。https://tako430ox-eng.github.io/ で、題名・構造化データ・アイコン3つ・robots.txt を確認。/shien-news/ 以下は変わらず表示される。
3. 残り：Search Console に https://tako430ox-eng.github.io/ （URL プレフィックス）を足し、トップの登録リクエストを送る（コタローさんの操作）。確認タグは shien-news と同じものを入れてある。

## 変わり得ること

- 独自ドメインに移すと、ホストのトップはこのサイトそのものになり、`host-root/` は要らなくなる（URL が変わる、Search Console の登録し直し、費用と更新の手間）。

- 2026-12-10：ホストのトップを、3つのまとまりの入口が並ぶページに作り直した（題名・構造化データ・アイコン・確認用タグはそのまま）。記録は [host-root.md](host-root.md)。
