# 小季：臉型、平常的表情、換裝（2026-12-25）

「日線波段規則」頁面的改動，頁面已更新。原始檔在 `research/swing-compounding-2026-12` 分支的 `research/swing_2026_12/page/`，那邊**還沒改**，這裡存的是差異。

`page.patch` 以那個分支的 `7f853c4` 為基準，**已經包含** `claude/stoic-hawking-4n6020` 的 `research/flat2_2026_12/page/page.patch`（合計停用線），兩份不要重複套：

    git switch research/swing-compounding-2026-12
    git apply page.patch
    cd research/swing_2026_12/page && python build.py && python ../app/build_page.py

Android App 讀的是那個分支的 `page/app.html`，所以套進去、推上去以後 App 才會換成新的。

## 改了什麼
- 臉（cat_art.js、cat_rig.js）：臉頰飽滿、下巴小而圓；右下臉和脖子加暗部、左側加頭髮影子、鼻子加亮點；轉頭時下半臉跟著轉。眼睛、瀏海、線條和上色方式沒動。
- 平常的表情（cat_move.js、cat_talk.js）：沒有點她、沒有跟她說話時一律是 calm 的微笑。小動作 30～75 秒一次（原本 8～21 秒），自己說話 2～4 分鐘一次；23:00～06:00 超過 10 分鐘沒人理才睡。
- 換裝（cat_talk.js、head.html）：搬到「聊天、玩、餵食」旁邊；衣服 5 類、配件 4 類都在同一頁，點了就換、不會離開；下面有「配成一套」「幫我搭」「每天自己換」。矮的螢幕會自動捲到按鈕都看得到。

## 檢查
- 模擬放著 15 分鐘：白天、傍晚、停損那天 100% 是 calm；深夜 95% calm，之後睡著。
- 7 種手機大小（含 App）的 6 個種類，按鈕都沒有被分頁列蓋住；換衣服時按鈕位置不動。
- `talk_chk.py` 5,612 句回答不對 0；`catlab.py monkey 170` 四種日期和螢幕沒有錯誤。
