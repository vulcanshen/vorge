# 講話的短片:上面一行鉤子字、中間是人、下面字幕

- **標籤**:#footage #speech #clips #hook #subtitles #attribution #vertical #focus #learned
- **使用者可能會這樣講**:「剪成短影音」「有字幕、一開始有一行大字的那種」
- **樣子**:第一格就是講者(臉、動作、或他要給人看的結果),上面一行鉤子字已經在,他開口的同時字幕開始跑。角落有標誌,有人名條。講到重點落地就結束,沒有片頭、沒有片尾卡。
- **組成**:screen = `short-clip-fixed-zones-across-batch`(比例由 `frame-shape-by-what-must-stay-visible` 定);element = `hook-line-on-first-frame`、`speaker-name-card`、字幕(現有的 `subtitles-burned-in`)、標誌;source = `clips-mined-from-long-recording` 的一段;sound = `speech-taken-from-the-footage`。
- **定義**(管零件之間的事;來源寫的值,Vorge 沒驗過):
  1. 第一格不是黑的,也不是標誌;是人、動作或結果。
  2. 鉤子在 2 到 3 秒內到位;字幕從第一個說出口的字開始。
  3. 鉤子字、字幕、標誌、人名條四樣不同時擠在畫面上(見 screen 的第 4 條);鉤子字收掉之後人名條才需要顯眼。
  4. 每一支自己成立:不靠同一批的另一支才看得懂,也不接成一支精華集錦。
  5. 開頭與結尾照 `plans/beats/open-on-the-point-no-intro.md`、`plans/beats/end-when-the-point-lands.md`。
- **參數**:plan 給用在哪、哪個比例;content 給每支的起訖、鉤子字、講者;theme 用 `themes/batch-is-one-series.md` 那一套。
- **做法**:先定整批的模板(字幕樣式、鉤子什麼時候出現與收掉、人名條的時間、標誌、聲音淡入淡出),再一支一支套,例外才另寫。
- **檢查**:`checks/hook-within-first-seconds.md`、`checks/clip-boundaries-clean.md`、`checks/every-output-probed-separately.md`。
- **弱點**:Vorge 現有的做法都是「自己錄產品畫面」;拿別人已經錄好的長片來剪,取景、裁切都沒做過。
- **成色**:學過(一套開源的 AI 做片流程;學過,沒做過)。
