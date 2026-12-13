# 一張圖表佔滿一張卡,上面一條段名

- **標籤**:#evidence #chart #numbers #data #card #leave-product #drawn #learned
- **使用者可能會這樣講**:「用圖表講」「數據要動起來」
- **樣子**:離開別的畫面,一張卡上只有一張圖表(長條、折線、圓餅擇一),圖表自己長出來;最上面一條小字寫這一組數字在講什麼。
- **組成**:screen = 一個底 + 上方一條段名 + 中間圖表區;element = `line-chart-draws-left-to-right`、`donut-fills-clockwise-labels-inside`、Vorge 現有的 `two-bars-compare` 擇一;motion = 圖表各自的進場。
- **定義**:
  1. 一張圖表卡 5 到 7 秒。
  2. 一張卡一張圖表。
  3. 連續的圖表卡用同一種底,整段看起來是一組。
  來源寫的值,Vorge 沒驗過。
- **參數**:content 給資料、段名、用哪一種圖;theme 給顏色與底。
- **做法**:比類別的大小與排名用長條;看隨時間的變化用折線;看一個整體怎麼分用圓餅。底色照片子的調性:深的給技術與戲劇感的題材,淺的給親切、教學的題材。這一種卡完全用程式畫,不需要任何外面的素材。
- **檢查**:抽結尾那一格,每個數字與名稱讀得到;資料有出處。
- **弱點**:連著好幾張圖表會像簡報;見 `plans/beats/cards-and-charts-only-sequence.md` 的排法。
- **成色**:學過(一套開源的 AI 做片流程;沒做過)。
