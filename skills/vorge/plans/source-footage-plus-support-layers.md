# plan:自己的素材當主角,加上輔助的圖與字

- **標籤**:#plan #footage #overlay #layering #subtitles #mixed-sources #learned
- **使用者可能會這樣講**:「我有訪談,想加圖解」「螢幕錄影加上品牌的圖卡」「實拍加一點生成的畫面」
- **適合**:手上有真的素材,而且它值得當主角。沒有主角、什麼都想混一點的,先回頭問哪一種是主角;答不出來就不是這一份。
- **順序**:(每一段:段名卡,只有一段就跳過 → 素材帶著走,需要時疊最多兩層輔助;素材講不到的地方換成整頁的數字卡、圖解、或旁白配畫面)→ 片尾卡。
- **用到的成員**:
  - 新寫的:`source-footage-with-at-most-two-overlays`、`one-visual-per-spoken-point`、`main-cut-first-then-layers`、`speech-taken-from-the-footage`、`low-music-under-recorded-speech`;要補鏡頭時 `generated-shot-five-aspect-brief`。
  - Vorge 現有的:`full-page-chapter-card`、`big-number-card`、`one-cutaway-diagram-all-film`、`end-card-with-credits`、`subtitles-burned-in`、`gentle-crossfade`。
- **開工前先定的幾件事**:
  1. 主角是哪一種素材:講話的人、實拍片段、螢幕錄影、一串靜態圖、或旁白帶的圖。
  2. 手上到底有哪些素材(列清單);缺什麼、做不到什麼,現在就講。
  3. 要哪幾種輔助,每一種在補什麼。
  4. 要交哪幾個版本:主版本、直式短版、方形短版、分章的、廣告用的。
- **這一種片特有的規則**:
  - 輔助的整頁畫面只用在:換章、把看不到的東西畫出來、強調一個數字、行動呼籲或總結、補缺的鏡頭。
  - 素材裡的話夠好就用素材裡的,不另外配旁白蓋掉。
  - 生成的鏡頭不是每個轉場都用一個;也不能當成一定做得出來。
  - 交片時主版本與衍生版本分開放、分開標;說明裡照實寫主角是實拍的素材。
- **檢查**:`overlay-density`、`before-render-files-and-lengths`;每個版本各抽幾格看裁切、字有沒有出界、字幕讀不讀得到;實拍的段落與另外做的段落之間音量沒有忽大忽小。
- **跟 Vorge 定過的事**:收工檢查只查有門檻的;上面「各抽幾格看」與「音量沒有忽大忽小」來源沒有給門檻,不算收工檢查,要用就先定門檻。
- **這份 plan 要的 content**:現有格式的 `sections`、`shots` 可以用;每個 shot 要多記「這一格是誰在帶」(素材的人聲或畫面、旁白、圖解與疊字、只有字)與「疊哪些」。這兩個鍵現有格式沒有。
- **成色**:學過(一套開源的 AI 做片流程;學過,沒做過)。來源這一條寫得最薄,幾乎只有原則;可以量的只有「同時最多 2 層」;「主角與輔助七比三」來源只當例子寫,不是規定。響度 −16 是借講話那一條流程的值,這一條自己沒寫;預設的換場來源也沒指定。
- 資料:`source-footage-plus-support-layers.json`。
