# 不是成員的做法與檢查放在哪

組裝廠裡,呈現方式都是成員(`members.md`),檢查在 `checks/` 與 `build.md` 的收工清單,機器在 `tools/`。這個檔只留兩樣:**誰擁有什麼**,以及還沒搬進成員或 `checks/` 的幾個做法,免得找不到。

## 三層:誰擁有

往 plugin 收東西之前先問:拿掉產品名、系列名、業務內容之後,還剩下什麼?剩下的才是 Vorge 的。

| 層 | 放什麼 | 放哪裡 |
|---|---|---|
| 通用 | 成員、檢查、機器,不含任何產品或系列的內容 | 這個 plugin |
| 品牌(一個系列) | theme、它自己的幾份 plan、產品錄影的注意事項 | 那個系列自己的 harness。它每支片給一份 content,帶著 plan 與 theme 來叫 Vorge |
| 單一產品 | content:稿子、假資料的故事、要示範哪幾件事 | 那個產品 repo 的 `.vorge/` |

Vorge 不認識任何系列。有人帶著 plan 來,就照做;沒有人帶,就照 SKILL.md 自己談。

## 還沒搬進成員或 checks/ 的

「—」是不需要那一部分;「沒有」是需要但還沒做。之後每用到一個,就把它寫成成員檔或 `checks/` 的一個檔,從這張表拿掉。

| 名字 | 標籤 | 是什麼 | 在型錄哪裡 | 做法與檢查 | 程式 | 樣圖 | 出處 |
|---|---|---|---|---|---|---|---|
| `narration-timed-keys` | #tui #keyboard | 先有旁白,每個按鍵排在它對應的那個字上;錄完量每個鍵實際的時間,再對回時間表 | catalog 位置 5 | 清單 04 | `tools/tui-film/`(2026-12-11 拆出來,比對過) | — | 案例 03 |
| `item-walkthrough` | #itemshow #tui | 開場預告幾件事、每件事前一張大卡與常駐的膠囊、最後回顧 | catalog 位置 2 | 清單 04 | `tools/tui-film/` | 沒有 | 案例 03;一支內部影片(不能當範例) |
| `keycap-strip` | #tui #keyboard | 畫面下方一條,按過的鍵排成鍵帽,最新的亮、舊的淡出 | catalog 位置 5 | 清單 04 | `tools/tui-film/` | 沒有 | 案例 03、09 |
| `series-outro` | #series #outro | 同系列共用的片尾,分兩層:共用層定時機、旁白、卡片與規則;成員層定按哪個鍵、用哪個畫面 | catalog 位置 10 | 清單 04(片尾留給平台的時段不必靜止) | 接片尾在 `tools/tui-film/join.py`;共用層屬於系列,不進 plugin | 沒有 | 案例 03 |
| `append-segment` | #series #outro | 把一段接到另一段後面:章節、字幕位移、響度、接點沒有黑格與截斷的尾音 | — | 只在案例 03 的紀錄裡(做過 1 次:前一段留尾音疊到後一段開頭、前一段不淡到黑、先比對出混音的延遲再接、抽格照畫格編號驗),還沒寫進清單 | 沒有 | — | 案例 03 |
| `frame-teardown` | #learn | 逐格拆別人的片:量每一格的變化、每次大變化後抽一格、每張板換掉前抽一格 | — | catalog 第 3 節;分析影片一律逐格 | `tools/teardown/`(四支,跑過約 60 支片) | — | 案例 10、11 |
| `record-with-log` | #screen-recording #footage | 錄瀏覽器或終端機時同時留一份紀錄(點擊、游標、要標註的區塊、每個指令的時間與列),合成時靠它畫框與排時間 | catalog 位置 6 | 清單 01 | `tools/record/`、`tools/screen-film/`(做過 1 支;搬進來後在假網頁上跑過一次) | — | 案例 01 |
| `side-by-side-check` | #check | 跟參考片並排比對:先確認兩邊對到同一步;同一個元件出現幾次每次都抽 | — | `talk.md`、清單 04 | — | — | 案例 03 |
| `idle-gap-check` | #check | 沒有旁白、沒有按鍵、沒有換卡的時間不超過 4 秒 | — | 清單 04 | 沒有 | — | 案例 03 |
| `real-data-scan` | #check | 交出去之前,掃畫面上的字、字幕、卡片有沒有真的路徑、帳號、機器名、信箱與本機另存的私人字 | — | `guard.md` | `tools/tui-film/realdata.py`、`uploadcheck.py` | — | 案例 03 |
| `offer-spec-items` | #talk #series | 產品或系列的規格裡明列「每個都有」的東西,列給使用者選,不替他省掉 | — | 沒有(要寫進 `talk.md`) | — | — | 案例 03 |

