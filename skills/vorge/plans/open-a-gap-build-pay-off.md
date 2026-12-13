# plan:開一個缺口、一層一層講、補上缺口

- **標籤**:#plan #concept #explain #drawn #generated-image #narration #synth #short-film #learned
- **使用者可能會這樣講**:「幫我做一支講解某個觀念的短片」「沒有畫面,只有題目」
- **適合**:一到三分鐘;講一個觀念或原理;沒有產品畫面可以錄;旁白用合成的。
- **順序**(來源給的時間,Vorge 沒驗過):
  1. **開場**(0 到 5 秒):一個問題、大膽的說法或意外的數字。講法見 `beats/first-five-seconds-open-a-gap.md`。
  2. **鋪陳**(5 到 15 秒):為什麼該在意;把問題演出來,讓人想知道答案。
  3. **中段**(15 秒起):每個重點一段,段與段用「所以、但是」接(`beats/link-parts-with-therefore-or-but.md`)。每一段照內容的形狀換畫面:一個數字、幾個數字、前後對比、圖表、比喻、程式碼、構造圖、插圖;都不是就用「一張板一樣一樣加」。手上主要是數字時照 `beats/cards-and-charts-only-sequence.md` 排。
  4. **高潮**(最後 5 秒之前):補上開場的缺口(`beats/pay-off-the-opening-near-the-end.md`)。
  5. **收尾**(最後 5 秒):重講那一句加一個行動,不放新資訊(`beats/land-on-the-core-line-and-one-action.md`)。
- **哪種材料配哪種講法**(談內容時用;來源列的對應):觀眾有普遍的誤解 → 破迷思;有明確的痛點 → 問題與解法;有幾個意外的數字 → 用數字講;有兩種做法 → 比較;題目有演變 → 照時間講;題目很難、落差大 → 一層一層加;觀眾不是內行 → 打比方;大家在吵 → 正反兩邊;觀眾想動手 → 教做;有真人真事 → 講故事。
- **用到的成員**:
  - 這一批新寫的:`concept-beside-its-everyday-analogy`、`one-chart-fills-the-card`、`still-picture-with-drift-and-particles`;對時 `picture-follows-measured-narration`、`words-budget-from-film-length`(片長被卡住時)、`something-changes-every-few-seconds`;聲音 `narration-with-delivery-cues-per-section`、`speech-on-top-music-well-below`、`music-starts-at-its-loudest-stretch`;字幕 `word-by-word-highlight-captions`;換場的規則 `transition-kinds-few-and-meaningful`;用料的定法 `three-colours-from-the-subject`;分層 `one-main-picture-plus-overlay-layer`。
  - Vorge 現有的:`title-card-open`、`big-number-card`、`number-tiles`、`before-now-two-line-card`、`one-board-adds-every-few-seconds`、`one-cutaway-diagram-all-film`、`code-window-diff-lines`、`hold-on-one-big-line`、`pick-from-licensed-library`、`gentle-crossfade`。
- **檢查**:`checks/script-length-against-target.md` → `checks/scenes-cover-the-script-and-vary.md` → `checks/one-sample-approved-before-the-rest.md` → `checks/before-render-files-and-lengths.md` → `checks/rendered-file-has-sound-and-every-word.md`。
- **要注意**:
  - `by_shape` 裡除了 `diagram` 以外的形狀名(`number`、`numbers`、`compare`、`chart`、`analogy`、`code`、`picture`、`drawn`)是這份 plan 新取的,Vorge 現在的預覽不認得,要用之前先定。
  - `loudness` 是 Vorge 自己的預設,來源沒有給響度的數字。
  - 這份 plan 用到的幾個現有成員(`big-number-card`、`number-tiles`、`one-board-adds-every-few-seconds` 等)還沒有「定義」那一節,照 Vorge 的規矩用之前要補。
  - 這份 plan 原本把換話題的換場寫成 `colour-wipe`(色塊掃過畫面)。這一種使用者否決過,以 Vorge 的為準:已經拿掉,只留預設的 `gentle-crossfade`。換話題要不要另外一種換場還沒定(規則見 `transition-kinds-few-and-meaningful`)。
  - 檢查裡的 `one-sample-approved-before-the-rest` 是來源的做法(它每個階段都停下來等人點頭)。Vorge 的做法相反,以 Vorge 的為準:有根據就直接做,工具怎麼選不問使用者;只有一定要他本人明講的事(例如用誰的聲音)才停下來問。
- **成色**:學過(一套開源的 AI 做片流程;沒做過)。來源把這一條標成正式可用的(不是測試中);找不到它自稱「最成熟」的出處。
- 資料:`open-a-gap-build-pay-off.json`。
