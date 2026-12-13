# plan:合成的主持人講一件事

- **標籤**:#plan #person-speaking #synthetic-presenter #script-driven #call-to-action #subtitles #learned
- **使用者可能會這樣講**:「做一個數位人幫我介紹產品」「我不入鏡,但要有人講」
- **適合**:一支片只有一個任務、主持人從頭到尾是畫面的主角。
- **順序**:勾住 → 好處 → 證明或功能(幾個就幾段)→ 行動呼籲(只一次,停住)。走法見 `hook-value-proof-ask`。
- **用到的成員**:
  - 新寫的:`synthetic-presenter-from-script`、`presenter-with-one-support-layer`、`one-visual-per-spoken-point`(做不出主持人時的退路)、`main-cut-first-then-layers`、`hook-value-proof-ask`。
  - Vorge 現有的:`stock-synth-voice-audition`(預設的聲音;實際用誰的聲音寫在 content)、`no-music-only-narration-and-cues`、`subtitles-burned-in`、`gentle-crossfade`。
- **開工前先定的幾件事**:
  1. 主持人走哪一條路、現在做不做得到。**做不到的話在這裡就決定退路**,不是做到一半才發現。
  2. 觀眾是誰、要他做什麼、片長、放哪裡;是銷售、上手、客服、還是公告。
  3. 聲音:使用者給的、合成的、或原片就有的。能不能用合成的要他同意。
  4. 有沒有品牌的背景與圖;要不要字幕;要不要別的語言的版本。
- **這一種片特有的規則**:
  - 行動呼籲等主持人與聲音的路確定了才寫。
  - 背景全片最多 2 到 3 種;輔助的圖越少越好。
  - 先交一個主版本;別的長寬比之後才做。
  - 交片時分清楚主版本、直式、方形、各語言版、帶浮水印的審閱版;嘴型有風險的註記跟著走。
- **檢查**:`script-length-against-target`(每分鐘 140 到 160 個英文詞)、`overlay-density`、`captions-and-cards-off-the-face`、`before-render-files-and-lengths`;另外看嘴型、臉有沒有破、長段落後面有沒有越對越偏。
- **跟 Vorge 定過的事**:來源每個階段都停下來等使用者點頭,主持人走哪一條路也拿去問他。Vorge 的做法相反,以 Vorge 的為準:有根據就直接做,工具怎麼選不問使用者;只有一定要他本人明講的事(用誰的聲音、能不能用合成的)才停下來問。收工檢查只查有門檻的;上面「另外看」的那幾項沒有門檻,不算收工檢查。
- **這份 plan 要的 content 清單**(現有格式沒有,要用得先補):`hook`、`value`、`proofs`、`ask`(每一筆:念的稿、這一段的輔助層是哪一種、輔助層的字)、`presenter`(走哪條路、同意)。每個 shot 的形狀是 `no-presenter` 時整支片都要是,不能一段有人一段沒人。
- **成色**:學過(一套開源的 AI 做片流程;學過,沒做過)。來源沒寫這一種片要不要配樂,只說「有配樂的話講話時要壓低」;這份 plan 先寫不放配樂。
- 資料:`scripted-presenter-one-message.json`。
