# 人在講話,講到重點旁邊跳出補充卡,下面逐詞亮的字幕

- **標籤**:#person-speaking #footage #focus #subtitles #overlay #evidence #learned
- **使用者可能會這樣講**:「把我拍的這段講話加上字幕和重點」
- **樣子**:整個畫面是講話的人。下面一直有逐詞亮的字幕。他講到數字、名詞、比較的那一刻,不擋臉的地方淡入一張卡,幾秒後淡出。
- **組成**:screen = `speaker-with-safe-zones`(綠幕拍的要先摳像換背景,這個做法來源沒給數值,Vorge 沒有成員);element = `info-card-over-speaker`、`word-by-word-highlight-captions`;motion = 要改長寬比時 `crop-follows-the-face`;source = `existing-speaker-footage-cleaned`;聲音 = `speech-taken-from-the-footage`。
- **定義**(管的是零件之間;單一零件的規則在各自的檔):
  1. 三層由下到上固定:影片、補充卡、字幕。字幕永遠看得到。
  2. 補充卡在他講出對應的詞的時候出現,不早不晚(見 `speech-is-fixed-cards-follow-the-words`)。
  3. 全片的卡每分鐘 3 到 6 張;同一種卡不連續出現一整排(來源舉的壞例子是連續 5 張同一種)。
  4. 卡放下方三分之一時,在字幕區的上方,兩者不重疊。
  5. 變速之後,卡與字幕的時間 = 原本的時間 ÷ 倍率。
  6. 要放哪些卡,先列成一張表(時間、種類、內容、為什麼),連同「去掉多少空白、幾倍速、預估成品多長」。來源要使用者看過這張表、同意才做;Vorge 的做法相反:有根據就直接做,不是每個階段都停下來等使用者點頭,以 Vorge 的為準。
  - 來源寫的值,Vorge 沒驗過。
- **參數**:plan 給這個 combination 用在哪個 beat;content 給每張卡的種類、字、對到哪個詞;theme 給顏色字級。
- **做法**:卡優先放在他停下來強調的空檔。
- **檢查**:見 checks 的 `overlay-density`、`captions-and-cards-off-the-face`、`subtitle-lines-and-reading-speed`。
- **弱點**:畫面窄(直式)時側欄沒了,圖表只剩上下可放。
- **成色**:學過(一套開源的 AI 做片流程;學過,沒做過)。
