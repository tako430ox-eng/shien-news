#!/usr/bin/env bash
# Actions の main チェックアウトで実行する。全取得失敗（終了コード10）は
# 保存して通知に渡すが、それ以外の異常では不完全な結果を保存しない。
set -euo pipefail
git config user.name "shien-news-bot"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

for i in 1 2 3; do
  status=0
  python scripts/update.py || status=$?
  case "$status" in
    0) all_failed=false; git add data/items.json data/health.json ;;
    10)
      all_failed=true
      # 全滅時は health だけ保存し、記事とその更新日時は前回の値を保つ。
      git restore --worktree -- data/items.json
      git add data/health.json
      ;;
    *) exit "$status" ;;
  esac

  if git diff --cached --quiet; then
    break
  fi
  git commit -q -m "新着の取得 $(TZ=Asia/Tokyo date '+%Y-%m-%d %H:%M')"
  if git push -q origin HEAD:main; then
    break
  fi
  if [[ "$i" == 3 ]]; then
    echo "取得結果を main に保存できませんでした。" >&2
    exit 1
  fi
  # main が進んでいたら、最新の障害回数からやり直す。
  git fetch -q origin main
  git reset -q --hard FETCH_HEAD
done

printf 'all_failed=%s\n' "$all_failed" >> "${GITHUB_OUTPUT:?}"
