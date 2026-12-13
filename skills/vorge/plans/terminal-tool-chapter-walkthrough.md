# plan:終端機工具的介紹片,一件事一章

- **適合**:整個畫面都是介面的終端機工具;要讓人看到真的操作、按了什麼鍵;三到五分鐘;有旁白。
- **順序**:片名卡 → 預告幾件事(一顆一顆出現,念完飛到角落)→ 每一章:整頁的章卡(序數加一句主張,旁白停)→ 操作(一鏡到底;鍵帽條、推近與框、角落的項目;做完打勾)→ 回顧(角落的圓點飛回來)→ 安裝的卡 → 同系列共用的片尾(品牌有才接)。
- **用到的成員**:`title-card-open`、`corner-circles-with-preview-and-recap`、`full-page-chapter-card`、`terminal-footage-with-keycaps-and-corner-items`、`install-card-solid-behind-commands`、`shared-series-outro`;對時 `narration-first-picture-waits`(旁白先合成,每個鍵排在講到它的那個詞上);聲音 `stock-synth-voice-audition`、`computed-score-under-narration`;換場 `hard-cut-on-the-beat`。
- **content 要給**:片名與一句定位;`sections`(每章:序數後面那句主張、`shots` 裡每句旁白與它對的鍵或區域);安裝方式;怎麼進示範用的沙盒、示範資料(不能是真的資料)。
- **劇本的規矩**(做法清單 04 第 3 節):每一句旁白對到畫面上一個動作或一個區域,而且要講出該看哪裡;重的重音要旁白讓出空檔,寫劇本時就留;畫面上每一行字與每一句旁白對照產品的說明與原始碼核一次。
- **機器**:`tools/tui-film/`。**它現在還吃舊的交接檔**(`handoff.json` 加劇本,格式見 `handoff.md` 與它的 CUES.md),還沒改成吃這份 plan。對照:plan 的 theme 與 `brand` ↔ 交接檔的 `spec`;content 的 `sections`、`shots` ↔ 劇本的章與每一句;`outro` 這個 beat ↔ `spec` 的片尾。用這份 plan 做片時,先照這張對照把 content 寫成劇本,再跑機器。
- **弱點**:產品改介面就要重錄;只做過英文旁白。
- **成色**:做過 1 支(改了 14 版,使用者定稿,2026-12-11)。這份 plan 是 2026-12-12 從那支片的做法清單與機器整理的;**還沒有一支片是從這份 plan 開始做的**。
