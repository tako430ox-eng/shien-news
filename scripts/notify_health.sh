#!/usr/bin/env bash
# 情報源の不調を Issue で知らせる（update.yml から呼ぶ）。
#
# 知らせ方：開いている「情報源の不調」の Issue がなければ作る。あれば本文を今の状態に書き替え（通知は出ない）、
# 本文に載っていない情報源が新しく3回つづけて失敗したときだけ、コメントを足して知らせる。
# 全部直ったときは、本文を「今は失敗している情報源はない」に書き替える（Issue は人が確かめて閉じる）。
#
# 報告の作成（health_report.py）や GitHub への操作が失敗したときは、そこで止め、Issue をそれ以上さわらない。
# 特に「報告が空＝不調なし」と取り違えて、開いている Issue を正常扱いに書き替えることはしない
# （2026-12-03 公開後レビュー 2。以前は `|| true` で失敗を無視し、空の報告と区別できなかった）。
# 失敗したときは notify_failed=true を GITHUB_OUTPUT に書いて 0 で終わる。サイトの作成と公開は続け、
# 公開の仕事の最後で run を異常終了にする（知らせの不具合で、新着の公開まで止めないため）。
set -uo pipefail

fail() {
  echo "::error::情報源の不調の知らせを作れませんでした（$1）。開いている Issue は書き替えていません。"
  printf 'notify_failed=true\n' >> "${GITHUB_OUTPUT:?}"
  exit 0
}

python scripts/health_report.py > health_report.md || fail "報告の作成に失敗"
n=$(gh issue list --state open --label "情報源の不調" --json number --jq '.[0].number') || fail "Issue の一覧の取得に失敗"
if [ -s health_report.md ]; then
  if [ -z "$n" ]; then
    gh label create "情報源の不調" --color B42318 --force >/dev/null 2>&1 || true
    gh issue create --title "情報源から新着が取れていません" --label "情報源の不調" --body-file health_report.md \
      || fail "Issue の作成に失敗"
  else
    gh issue view "$n" --json body --jq .body > health_issue_old.md || fail "Issue の本文の取得に失敗"
    python scripts/health_report.py --new-since health_issue_old.md > health_new.md || fail "新しい不調の報告の作成に失敗"
    gh issue edit "$n" --body-file health_report.md || fail "Issue の書き替えに失敗"
    if [ -s health_new.md ]; then
      gh issue comment "$n" --body-file health_new.md || fail "コメントの追加に失敗"
    fi
  fi
elif [ -n "$n" ]; then
  printf '%s\n' "今は、3回以上つづけて取れていない情報源はありません（$(TZ=Asia/Tokyo date '+%Y-%m-%d %H:%M') の取得）。" "原因と直し方を確かめたら、この Issue を閉じてください。" > health_ok.md
  gh issue edit "$n" --body-file health_ok.md || fail "Issue の書き替えに失敗"
fi
printf 'notify_failed=false\n' >> "${GITHUB_OUTPUT:?}"
