# plan:短的功能更新說明片(五件事以內)

- **適合**:網頁或終端機產品的一次更新;要說明的事五件以內;三分鐘上下;有旁白、有配樂。超過五件用 `sectioned-feature-walkthrough`(切成幾段,每段自己列項目、自己回顧)。
- **順序**:片名卡 → 以前與現在各一行 → 預告這幾件事(旁白念到哪一項、那一項才出現)→ 實際操作,一項一項(產品畫面加角落的進度、框、推近、字幕;一項做完在角落打勾)→ 逐項回顧 → 片尾卡加一行製作說明。
- **用到的成員**:`title-card-open`、`before-now-two-line-card`、`preview-items-as-narrated`、`product-footage-with-corner-progress`、`recap-list-one-row-per-section`、`end-card-with-credits`、`making-of-note-at-the-end`;對時 `footage-waits-for-anchor-words`;聲音 `own-voice-local-synth`(用誰的聲音寫在 content,每支片都要本人明講同意;沒有就換 `stock-synth-voice-audition`)、`computed-score-under-narration`;換場 `gentle-crossfade`。
- **content 要給**:片名;`compare`(以前、現在各一行與旁白);`items`(每一件事:名字、要錄的操作、每句旁白、要讓觀眾看的詞);製作說明那一行。
- **劇本的規矩**(做法清單 01 第 1 節):每一段操作說得出是在說明哪一件事,說不出來的拿掉;每個標題講這一段要做什麼,不是描述現在的狀況;每一段要讓觀眾看哪裡,寫劇本時就講定。
- **機器**:錄影 `tools/record/`,合成的零件 `tools/screen-film/`。把整支片組起來的通用程式還沒有,照 `build.md` 第 4 步一個 combination 寫一個函式。
- **弱點**:`items` 當成不分段的清單,現在的預覽工具只認 `sections`;用之前要補,或把這幾件事包成一段。
- **成色**:做過 1 支(改了 15 版)。這份 plan 是 2026-12-12 從那支片的做法清單整理的;**還沒有一支片是從這份 plan 開始做的**。
