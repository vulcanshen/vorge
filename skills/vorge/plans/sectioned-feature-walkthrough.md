# plan:分段的功能說明

- **標籤**:#plan #sections #itemshow #screen-recording #narration #long-film #made
- **使用者可能會這樣講**:「功能很多,都要講」「一段一段示範」
- **順序**:片頭卡 → 以前與現在(幾組就幾次)→ 列出分哪幾段 →(段名卡與這一段的幾件事 → 一件一件實際操作 → 這一段的回顧)每段一次 → 全片回顧 → 片尾卡。
- **用到的成員**:`title-card-open`、`before-now-two-line-card`、`outline-list-of-sections`、`items-per-section-with-section-recap`、`product-footage-with-corner-progress`(產品是終端機、要前後對照時換 `two-terminals-side-by-side`;要講背後怎麼運作時換 `one-cutaway-diagram-all-film` 加 `token-moves-along-arrows`)、`recap-list-one-row-per-section`、`end-card-with-credits`;換場 `gentle-crossfade`;對時 `footage-waits-for-anchor-words`。
- **拆自**:一支分五段、9 分多鐘的功能說明片第 3 版(2026-12-11,逐格看過;使用者:「我覺得都不錯」):7 個章節、5 段、每段 3 到 5 件事、558 秒。逐格量到 231 次畫面變化(45 次鏡頭移動、10 次淡出淡入),整支片只用了上面這幾個 combination。
- **學來可以補的**(一套開源的 AI 做片流程寫的,Vorge 沒驗過;字數是英文的算法;跟「定義」不同時以「定義」為準,要採用就先驗、再搬進「定義」):
  - 來源的螢幕示範沒有分段與進度;多的是「先定用畫的還是錄的」「先定是五種示範裡哪一種」。
- **成色**:這份 plan 是從做好的片拆出來的;照這份 plan 重做一次還沒有過。粗略預覽可以直接用 `tools/preview/` 出。
- 分一段的時候就是「功能更新說明」:列出幾段的卡與全片回顧自動跳過。
- 資料:`sectioned-feature-walkthrough.json`。
