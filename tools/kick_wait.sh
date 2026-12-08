#!/usr/bin/env bash
# 「更新技術面」用：推 kick/intraday.txt 觸發盤中 workflow，等 bot 的 intraday commit（最多 4 分鐘），
# 再用 git show 取出三個資料檔到 OUT 目錄（不用 raw.githubusercontent.com，它有 5 分鐘快取）。
# 整段在一次 Bash 呼叫裡跑完，排程任務不用自己一輪一輪輪詢（省 token）。
# 用法：在 repo clone 目錄裡執行 bash tools/kick_wait.sh [OUT目錄，預設 /tmp]
# 最後一行輸出 KICK=ok|nochange|fail，fail 時照樣嘗試取檔。
OUT=${1:-/tmp}
kick=fail
if TZ=Asia/Taipei date -Iseconds > kick/intraday.txt && git add kick/intraday.txt \
   && git -c user.name=claude -c user.email=noreply@anthropic.com commit -qm "kick: 更新技術面"; then
  if git -c push.negotiate=true push -q origin HEAD:main 2>/dev/null \
     || (git pull -q --rebase origin main && git -c push.negotiate=true push -q origin HEAD:main); then
    kt=$(git log -1 --format=%ct HEAD)
    kick=nochange
    for i in $(seq 1 16); do
      sleep 15
      git fetch -q --depth=5 origin main || continue
      if git log -1 --format=%s origin/main | grep -q '^intraday:' && [ "$(git log -1 --format=%ct origin/main)" -ge "$kt" ]; then
        kick=ok; break
      fi
    done
  fi
fi
git fetch -q --depth=5 origin main 2>/dev/null
ok=1
for f in latest intraday nq; do
  git show origin/main:data/$f.json > "$OUT/$f.json" 2>/dev/null || { rm -f "$OUT/$f.json"; ok=0; }
done
echo "FILES=$([ $ok = 1 ] && echo ok || echo partial) HEAD=$(git log -1 --format='%h %s' origin/main)"
echo "KICK=$kick"
