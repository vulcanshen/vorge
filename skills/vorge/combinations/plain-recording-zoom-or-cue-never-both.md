# 螢幕錄影:推近或指示擇一,字幕不壓介面

- **標籤**:#itemshow #footage #screen-recording #focus #zoom #callout #subtitles #privacy #learned
- **使用者可能會這樣講**:「把我錄的操作剪成教學」「重點放大,其餘不要動」
- **樣子**:畫面就是錄影本身,沒有標題列與進度。平常全景不動;關鍵的一步要嘛鏡頭推近,要嘛出現一個框或箭頭,不會兩個一起來。這一步的名字以小標出現。字幕在不擋到介面的地方。私人資料被遮住。等待的地方被加速或拿掉。
- **組成**:screen = 滿版的錄影 + 疊加層 + 字幕區;element = `shared-callout-kit-five-pieces`、`blur-mask-over-private-data`、字幕、Vorge 現有的 `fast-forward-pill`;motion = `zoom-only-where-the-click-is`;source = `existing-recording-mapped-before-writing`。
- **定義**:
  1. 做的先後:剪掉與加速 → 裁切與推近 → 遮罩與指示 → 字幕 → 聲音 → 輸出。
  2. 每個關鍵的操作至少有一樣幫忙:推近,或一個指示。兩樣都沒有的關鍵操作不行;兩樣都有的要寫得出理由。
  3. 同一時間最多兩樣指示;指示在操作之前出現、操作完就收。
  4. 字幕區與指示不重疊;字幕不蓋住觀眾這一刻要讀的介面文字。那一段的字幕換位置,事先列出哪幾段。
  5. 每個大段落回一次全景。
  6. 結果出現的那一刻是原速,不在加速的片段裡。
  7. 剪輯加上去的動作不多於規劃時定的;不加花俏的轉場。
  來源寫的值,Vorge 沒驗過。
- **參數**:content 給錄影、動作地圖、每一步的名字與旁白、要遮的地方;plan 給成品的形狀;theme 給指示與字幕的樣子。
- **做法**:剪得越少越好,這種片越剪越差。來源要先給使用者看「最重要的那一步」做成的樣子(字幕、指示、開頭卡的風格),同意了再做其餘的;Vorge 的做法相反:有根據就直接做,不是每個階段都停下來等使用者點頭,以 Vorge 的為準。加速也一樣:來源准安裝、建置這類等待加速到 3 到 6 倍;Vorge 的做法相反:最多 2 倍、要標示正在快轉,更久的剪掉,以 Vorge 的為準。
- **檢查**:見 `checks/screen-text-readable-and-private-data-covered.md`。
- **弱點**:沒有進度與段名,長的片觀眾不知道走到哪;超過兩分鐘考慮換 Vorge 現有的 `product-footage-with-corner-progress`。
- **成色**:學過(一套開源的 AI 做片流程;沒做過)。
