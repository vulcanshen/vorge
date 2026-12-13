# plan:分章的解說長片,板在同一個框裡一張一張換

- **標籤**:#plan #explainer #chapters #redrawn #boards #narration #long-film #question-title #learned
- **使用者可能會這樣講**:「講清楚一個為什麼」「不展示產品,講原理與來龍去脈」「十分鐘左右、分章」
- **適合**:解說一個主題(某個東西為什麼這樣設計、一件事怎麼發生的),畫面全部自己畫,旁白幾乎不停。不適合要讓人看到產品實際操作的片。
- **順序與每段佔全片幾成**(10 支長片量到的;片長 554 到 951 秒,中位 736 秒):
  1. **封面**:第 0 格,完整停 0.20 到 0.23 秒,0.4 秒淡掉。佔 0.1% 以下。
  2. **開場(第 1 章,沒有章節卡)**:29 到 55 秒,佔 3.3% 到 9.9%,中位 5.1%。第一句直接講事情;片名是問句時(7 支),那一句問題是這一段的最後一兩條字幕(25.5 到 49.25 秒)。
  3. **第 2 章起,每章:章節卡 → 幾張板**。全片 5 到 9 章(中位 7.5)。章節卡每張到退完 3.1 秒,合計佔 2.0% 到 3.5%。各章長短不平均:每支有一章特別長,佔全片 15% 到 34%(中位 22%)。
  4. **看法的那一章**(10 支裡 7 支有,5 支放最後、2 支放倒數第二):45 到 99 秒,佔 5.6% 到 13.7%。最後一章不管叫什麼,佔 3.2% 到 21%,中位 10.5%。
  5. **回顧**(只在 1 支看到,所以是 `when`):三個編號膠囊各一行,約 28 秒。
  6. **問觀眾一題**:最後一張板,問句念 4.5 到 9.0 秒(中位 5.25);10 支裡 9 支在旁白裡問。
  7. **片尾卡**:固定最後 15.0 秒,佔 1.6% 到 2.7%;前 7 秒有旁白,最後 8 秒不動。
- **板與板之間**:交叉淡化中位 0.47 秒,對在字幕切換的那一格(±0.1 秒內 87%)。進章節卡是舊板先淡掉、卡的東西依序淡入。整支片硬切 0 次。
- **一張板裡**:看得到的變化相隔中位 2.0 秒;新東西比字幕切換晚中位 0.77 秒;兩次換版面之間中位 5 次變化、17.9 秒。細節在 `one-board-adds-every-few-seconds` 與 `change-on-sentence-start-land-on-keyword` 的定義。
- **用到的成員**:
  - 現有的:`numbered-chapter-card-big-ghost-number`、`one-dark-canvas-no-product`、`one-board-adds-every-few-seconds`、`count-and-segment-bar-only`、`subtitles-burned-in`、`small-pill-labels`、`steps-in-a-row-with-lines`、`recap-three-numbered-pills`;板的形狀不同時換 `layered-stack-board`(有上下層、要講很久)、`one-cutaway-diagram-all-film`(講構造)、`number-tiles`(給數字)、`quote-card-on-paper`(亮原話)、`code-window-diff-lines`(講程式);板上可以放的零件還有 `two-bars-compare`、`timeline-with-active-dot`、`two-big-frames-side-by-side`、`photo-as-evidence-in-small-frame`、`recurring-mock-windows`、`whole-film-map`、`keycap-beside-mock-window`。
  - 這次新寫的(在 `new-members/`):`board-in-frame-with-chapter-progress-source`(每一張板用的版面)、`cover-frame-two-line-title`、`question-line-over-callback-board`、`end-card-subscribe-and-next`,以及它們用到的 `current-chapter-pill-top-left`、`source-credit-line-per-board`、`title-bar-who-says-what`。
  - 換場:`gentle-crossfade`、`board-fades-title-fades-in`。對時:`change-on-sentence-start-land-on-keyword`。
  - 講法(寫 content 時照著排):`cover-flash-then-talk`、`title-is-a-question`、`last-line-throws-next-topic`、`state-the-misconception-first`、`end-with-cost-and-own-view`、`end-on-a-question-to-viewers`。
- **content 要給什麼**:
  - `cover`:兩行字(第一行白、第二行強調色),用哪一張板當圖。
  - `opening.boards`:第 1 章的幾張板;最後一張帶片名那一句問題。
  - `chapters`(第 2 章起):每章 `name`(章節卡大標,其中哪個詞上色)、`sub`(副標:這一章的結論或要答的小問題)、`throw_say`(上一章最後丟出這一章的那一句,可以沒有)、`boards`。
  - 每張板:`shape`(可不寫;寫 `stack`、`cutaway`、`numbers`、`quote`、`code` 時換對應的 combination)、`source`(右下出處那一句)、`items`(照旁白順序出現的東西:方塊、線、膠囊,各自對旁白的哪個詞)、`say`(旁白,也是字幕)。
  - `recap`(可以沒有):三組「編號加一句」。
  - `question`:問觀眾的那一句、選項(可以沒有)、要不要叫回開場的那張圖。
  - `end_lines`:片尾卡的道別幾句、訂閱那一行。
- **弱點**:
  - 結論停太短:換版面前最後出現的那一樣東西,19% 停不到 1 秒、48% 停不到 2 秒。
  - 有一章太長(佔全片 15% 到 34%),中間沒有章節卡。
  - 各支最久有 5.8 到 30 秒畫面沒有看得到的變化。
  - 問句念完馬上進片尾卡,沒有留時間。
  - 每一張板都要畫,工很多;四周常駐的字都很小。
- **量不到的**:旁白怎麼來的、有沒有配樂、提示音、響度。`sound` 那一格填的是推測:之前用程式量過 3 支的音量(講話的地方約 −10 dBFS、句與句之間約 −44 dBFS,有人在講話的時間佔 92% 到 93%),使用者聽過說像合成的聲音;有沒有配樂聽不出來,所以先填「沒有配樂」。響度的 −16 與 −1.5 是 Vorge 自己的預設,不是量到的。
- **成色**:學過,沒做過。逐格量了 10 支長片(每一格的變化、65 張章節卡、250 條字幕、片頭片尾);板做完的樣子看了其中 8 支。照這份 plan 做一支還沒有過;預覽工具還不認得 `opening.boards`、`chapters[].boards` 這兩個清單與 `stack`、`cutaway`、`quote` 幾個形狀,第一次用之前要先補。
- 資料:`chaptered-explainer-boards-in-one-frame.json`。
