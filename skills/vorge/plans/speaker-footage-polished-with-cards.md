# plan:把一段拍好的講話修成可以發的片

- **標籤**:#plan #person-speaking #footage #existing-recording #subtitles #overlay #learned
- **使用者可能會這樣講**:「我錄了一段講話,幫我剪好、上字幕」「加一點重點提示」
- **適合**:素材是一個人對著鏡頭講,而且有聲音。片長由原片決定(剪完之後),不是先定長度再去寫稿。
- **順序**:照原片講的順序一段一段走;每一段是講話的人加字幕,講到重點時跳補充卡。開頭第一張卡通常是人名與頭銜。片子裡要插作品片段時,那一段換成作品卡。
- **做的先後**(來源定的,不能換):量原片 → 轉逐字稿、分段 → 抽格看人的位置與背景、讀完整份稿、列出要放哪些卡給使用者同意 → 去空白 → 修臉、眼、顏色、聲音 → 變速 → 改長寬比 → 字幕與卡一起上 → 混配樂 → 最後壓檔 → 抽格檢查。
- **用到的成員**:
  - 新寫的:`existing-speaker-footage-cleaned`、`speech-taken-from-the-footage`、`speaker-with-safe-zones`、`crop-follows-the-face`(改長寬比時)、`info-card-over-speaker`、`word-by-word-highlight-captions`、`speaker-footage-with-cards-and-captions`、`clip-inside-card-with-title-below`、`low-music-under-recorded-speech`、`speech-is-fixed-cards-follow-the-words`、`fade-through-black-at-major-break`。
  - Vorge 現有的:`gentle-crossfade`。
- **讀稿時要找的**(決定放哪些卡):他講到數字或統計的地方、拿兩樣東西比較的地方、列點的地方(三個訣竅、五個步驟)、第一次講到術語的地方、換題的地方、他停下來強調的地方。
- **全片大量做之前**:先挑最重要的那一段做一個樣子(字幕的樣子、一張卡、或背景)給使用者看,同意了才照這個樣子做其餘的。
- **跟 Vorge 定過的事**:上面寫到「先給使用者看、他同意了才往下做」的地方是來源的做法(它每個階段都停下來等人點頭)。Vorge 的做法相反,以 Vorge 的為準:有根據就直接做,工具怎麼選不問使用者;只有一定要他本人明講的事(例如用誰的聲音)才停下來問。
- **檢查**:`transcript-good-enough-to-build-on`、`before-render-files-and-lengths`、`subtitle-lines-and-reading-speed`、`overlay-density`、`captions-and-cards-off-the-face`、`file-size-fits-the-platform`。
- **這份 plan 要的 content**:`sections`(來自逐字稿,每段有起訖時間)、每段的 `cards`(種類、字、對到哪個詞、位置)、`corrections`(聽錯字對照表)、`speed`、`silence`(剪掉或快轉)、`aspect`。這些鍵現有格式沒有。frame 寫的是橫式;要出直式時是 1080×1920,字幕與卡照直式的規則重排。
- **成色**:學過(一套開源的 AI 做片流程;學過,沒做過)。這一條是來源五條裡寫得最細、數值最多的。
- 資料:`speaker-footage-polished-with-cards.json`。
