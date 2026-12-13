# plan:一個人從頭做出一個東西的長教學

- **標籤**:#plan #tutorial #long-film #screen-recording #narration #story #no-numbers #learned
- **使用者可能會這樣講**:「從零做出一個東西的教學」「不要編號、不要一直跳卡」「用一個角色帶」
- **適合**:十八到二十七分鐘的軟體入門教學(量到的三支是 1412、1623、1106 秒);產品做得出一個看得到的成果;旁白從頭講到尾。
- **順序與各佔全片幾成**(三支逐段量的,依序是第 1、2、3 支;中位數在括號裡):
  1. 進產品之前:頻道標誌 → 產品名字 → 一段「它是什麼」的畫面 →(一個人要做一件事的故事,第 2 支沒有)。49.9、29.9、63.5 秒,佔 3.5%、1.8%、5.7%(3.5%)。
  2. 中段:一節接一節。實際操作的錄影佔 79.0%、71.8%、85.2%(79.0%)。其餘是幾秒鐘的離場,蓋在不停的旁白上:
     - 成果畫面(切去看做出來的東西):7.7%、4.2%、0.5%。
     - 插畫場景(角色、比喻、「為什麼要做下一件事」):2.4%、11.1%、0.9%。
     - 概念卡、數字卡、一句話:3.3%、5.2%、0.9%。
     - 畫出來的小表(只在資料處理那支):0、0、6.5%。
     - 把輸入的字放大到中間:1.9%、4.1%、0。
     - 分節卡與名詞卡:1.5%、0.7%、0.3%。
  3. 結尾:最後一個畫面停在成果或產品上,四句道別(6.1、6.0、7.5 秒),沒有回顧、沒有片尾卡。
- **換段**:說明欄的章節 7、10、16 個;章節開頭的第一句用「好,」或「OK,」開頭的有 5/6、7/9、11/15(不算第一章,合計 23/30)。畫面上有分節卡的只有 2、3、0 次。
- **用到的成員**:
  - 現有的:`title-card-open`(產品名字那一張)、`section-card-over-narration`、`section-card-on-illustration`、`small-table-before-doing-it`、`growing-artifact`、`plain-recording-zoom-or-cue-never-both`(實際操作的底;這一份沒有拿這個頻道對過,只是現有成員裡最接近的)。
  - 疊在錄影上的零件(plan 的格式沒有欄位列它們,由 shot 的 anchors 帶出):`shortcut-plate-near-the-action`、`highlight-and-translate-label`、`enlarge-small-thing-to-centre`。
  - 用料:`concept-card-fixed-colour`。
  - 走法:`story-of-a-person-first`(開場)、`end-on-the-finished-thing-short-goodbye`(新寫的)。
  - 換場:`straight-cut-narration-keeps-going`(新寫的)、`no-card-just-well-then`。
  - 對時:`change-on-sentence-start-land-on-keyword`。
  - 新寫的 combination:`illustrated-scene-cuts-in-over-narration`、`concept-cards-row-grows-on-dark-canvas`、`small-diagram-over-the-recording`。
  - 這個頻道量到的定義在 `defs/` 與 `new-members/`。
- **content 要給什麼**:
  - `title`:產品的名字;`what_it_is_say`:開頭講它是什麼的兩三句。
  - `story_shots`:每筆 `{ what: 插畫畫什麼, say }`;沒有故事就空著(第 2 支的做法:改講這支片會做哪兩件事)。
  - `sections`:每筆 `{ name, card: 要不要分節卡, scene: 換節時的插畫(可不寫), result: 這一節做完要不要切去看成果, say_done: 上一節成果的那一句, say_next: 「好,」開頭、講新的麻煩的那一句, items }`。
  - `items[].shots`:每筆 `{ source, what, say, shape, anchors }`。`shape` 可以是 `concept`(另給卡的標題、兩三行說明、屬於哪個概念)、`analogy`(插畫畫什麼)、`data-shape`(小表的欄與列、哪一欄上色、操作的名字)、`diagram`(幾個方塊與箭頭);不寫就是錄影。
  - `end`:最後停在哪個畫面、四句道別。
- **弱點**:
  - 關掉聲音就看不出換段(33 個章節只有 5 張卡),也不知道還剩多少。
  - 插畫要有來源;三支都靠同一批畫風一致的插畫。
  - 「成果逐步長大」只有第 1 支成立(14 次回去看同一個東西);第 2 支做了三樣不同的東西,第 3 支的成果就在產品裡面。
  - 聲音沒有量:plan 裡 `sound` 的值是 Vorge 的預設,不是從這個頻道學的。
  - `subtitles` 寫的是另附字幕檔:三支的畫面上都沒有燒進去的字幕,字幕是另一軌,一句一筆(不是逐字)。
- **成色**:學過,沒做過。逐格量了 3 支(每一格的差異都量過;每 4 秒一格全看過,共 1,034 格;按鍵、分節卡、放大的提示詞、小表另外密集抽格看)。
- 資料:`one-person-builds-one-thing-long-tutorial.json`。
