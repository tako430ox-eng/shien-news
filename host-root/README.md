# host-root：https://tako430ox-eng.github.io/ に置くファイル

Google 検索のアイコンとサイト名は、ホストのトップ（https://tako430ox-eng.github.io/ ）から読まれる（docs/site-icon.md）。
このフォルダの中身は、`tako430ox-eng.github.io` という名前の公開リポジトリの一番上に置くためのもの。shien-news の公開（scripts/build.py）では使わない。

- index.html：サイト名「くらしの助け舟」の WebSite 構造化データ、アイコン、本サイトのトップと同じ3つのまとまりの入口（2026-12-10 作り直し。docs/host-root.md）。3つ目のまとまりの最後に、運営者が作っている別のサイト「ミチサキ」へ移る行が1つある（2026-12-29 から直接移る。開く前に知っておくことと消し方は、本サイトの /shigoto/#kuraberu で、押すと開く質問の欄からそこへ行ける。docs/michisaki.md）。外の画像・書体・解析は読み込まない。スクリプトは、近道で畳んだ行を開く数行だけ（CSP はそのハッシュ1つだけを許す）。このページでは開かれた回数を数えていない。
- favicon.ico・icon-192.png・apple-touch-icon.png：`assets/icons/` と同じ画像（tests/test_site_icon_20261204.py が一致を確かめる）。ロゴを変えたら両方を作り直す。
- Search Console の確認タグ：shien-news と同じもの（config/site.json）を入れてある。https://tako430ox-eng.github.io/ のプロパティで別の値が出たら差し替える。消すと所有確認が外れる。
- robots.txt：すべて読んでよい。サイトマップの場所を示す。
- .nojekyll：GitHub Pages に Jekyll の処理をさせない。

ホストのトップのリポジトリを作っても、https://tako430ox-eng.github.io/shien-news/ はそのまま（GitHub Pages ではプロジェクトのサイトはユーザーのサイトの下の道として出る）。
