# 組件:一個檔一種呈現方式

這個資料夾是 Vorge 當 lib 的部分(架構 N45)。**一個檔是一種呈現方式**,不是一個概念。它用在哪、表達什麼、長什麼樣,全部寫成標籤;找組件靠標籤,不靠檔名。

呼叫的人(直接打 `/vorge` 的使用者,或帶著規範來的 harness)用自己的話描述要什麼;從他的話對到標籤,再把對得上的幾種都講給他聽。每個檔有一行「使用者可能會這樣講」,就是為了對這個。

## 每個檔寫什麼

- **標籤**:越多越好。表達什麼(`#itemdone`、`#progress`)、用在哪種片(`#tui`)、長什麼樣怎麼動(`#tick`、`#fly-to-center`)、成色(`#made` 做過、`#learned` 學過、`#superseded` 被同一位使用者換掉、`#rejected` 被否決、`#untested` 沒做過)。
- **使用者可能會這樣講**。
- **樣子**:關掉聲音看到什麼。
- **做法**:照著做就不會錯的步驟與數值,寫明哪來的。
- **由呼叫者定的**:顏色、字型、文字、要不要用。這些不在 Vorge。
- **檢查**、**弱點**、**成色**。
- **樣板**:`svg/` 裡的圖,只定形狀、位置、比例與時間;顏色是示意。

## 什麼不放進來

產品名、系列名、業務內容、真的畫面。來源只寫到「一支終端機工具的介紹片」這種程度;細節在 `docs/cases/`。

## 標籤索引

### 要表達什麼

| 標籤 | 有哪些 |
|---|---|
| `#progress` | `chapter-names-along-the-top`、`corner-circles-with-preview-and-recap`、`corner-dots-fly-out-into-recap-list`、`count-and-segment-bar-only`、`full-page-chapter-card`、`growing-artifact`、`items-along-the-bottom`、`layered-stack-board`、`left-step-list`、`one-cutaway-diagram-all-film`、`page-number-progress-line-kicker`、`recurring-mock-windows`、`steps-in-a-row-with-lines`、`whole-film-map` |
| `#where-am-i` | `chapter-names-along-the-top`、`corner-circles-with-preview-and-recap`、`full-page-chapter-card`、`layered-stack-board`、`page-number-progress-line-kicker`、`timeline-with-active-dot`、`whole-film-map` |
| `#how-much-left` | `count-and-segment-bar-only`、`page-number-progress-line-kicker` |
| `#preview` | `corner-circles-with-preview-and-recap`、`cover-with-keyword-pills`、`preview-items-as-narrated`、`small-table-before-doing-it`、`temp-voice-for-rough-preview`、`whole-film-map` |
| `#recap` | `corner-circles-with-preview-and-recap`、`corner-dots-fly-out-into-recap-list`、`recap-three-numbered-pills`、`whole-film-map` |
| `#itemshow` | `center-tick-then-merge-to-corner`、`corner-circles-with-preview-and-recap`、`corner-dots-fly-out-into-recap-list`、`fly-to-center-tick-and-return`、`preview-items-as-narrated`、`tick-in-corner`、`whole-film-map` |
| `#itemdone` | `center-tick-then-merge-to-corner`、`conclusion-line-after-each-part`、`fly-to-center-tick-and-return`、`tick-in-corner` |
| `#done` | `center-tick-then-merge-to-corner`、`fly-to-center-tick-and-return`、`tick-in-corner` |
| `#itemdone-process` | `fly-to-center-tick-and-return` |
| `#focus` | `big-number-card`、`big-value-pops-over-product`、`box-around-the-words`、`cards-new-bright-old-dim`、`code-window-diff-lines`、`concept-card-fixed-colour`、`conclusion-line-after-each-part`、`confused-stick-figure`、`cursor-arrives-first`、`enlarge-small-thing-to-centre`、`highlight-and-translate-label`、`highlighter-on-docs`、`label-following-the-cursor`、`number-tiles`、`numbered-rows-with-red-cross`、`one-board-adds-every-few-seconds`、`one-side-bright-other-dim`、`photo-as-evidence-in-small-frame`、`quote-card-on-paper`、`ripple-ring-at-the-point`、`small-pill-labels`、`small-table-before-doing-it`、`state-the-misconception-first`、`timeline-with-active-dot`、`two-bars-compare`、`two-big-frames-side-by-side`、`zoom-in-and-dim-the-rest` |
| `#look-here` | `big-value-pops-over-product`、`box-around-the-words`、`cards-new-bright-old-dim`、`cursor-arrives-first`、`enlarge-small-thing-to-centre`、`highlight-and-translate-label`、`highlighter-on-docs`、`one-board-adds-every-few-seconds`、`one-side-bright-other-dim`、`ripple-ring-at-the-point`、`zoom-in-and-dim-the-rest` |
| `#opening` | `act-out-the-failure-first`、`before-now-two-line-card`、`cover-flash-then-talk`、`cover-with-keyword-pills`、`preview-items-as-narrated`、`product-plays-itself`、`story-of-a-person-first`、`title-card-open`、`title-is-a-question` |
| `#transition` | `board-fades-title-fades-in`、`colour-per-section`、`colour-wipe`、`full-page-chapter-card`、`gentle-crossfade`、`hard-cut-on-the-beat`、`last-line-throws-next-topic`、`no-card-just-well-then`、`numbered-chapter-card-big-ghost-number`、`section-card-on-illustration`、`section-card-over-narration` |
| `#keys` | `keycap-beside-mock-window`、`keycap-strip-at-bottom`、`no-key-marks-narration-says-it`、`shortcut-plate-near-the-action`、`tap-circle-and-swipe-gesture`、`typed-char-by-char-reply-fades-in` |
| `#footage` | `fake-clock-product-acts`、`one-dark-canvas-no-product`、`record-phone-simulator`、`record-real-browser`、`redraw-everything-no-screenshots`、`screen-inside-real-photo`、`script-records-real-terminal-one-take`、`several-phones-side-by-side` |
| `#narration` | `last-line-throws-next-topic`、`narration-in-the-gaps-of-the-beat`、`no-card-just-well-then`、`no-key-marks-narration-says-it`、`no-narration-only-picture-text-music`、`own-voice-local-synth`、`stock-synth-voice-audition`、`temp-voice-for-rough-preview`、`user-records-own-voice` |
| `#sync` | `change-on-sentence-start-land-on-keyword`、`narration-first-picture-waits`、`picture-first-freeze-for-narration`、`record-narration-then-screen-by-hand` |
| `#music` | `bells-long-reverb-slow`、`cloud-ai-whole-track`、`computed-score-under-narration`、`narration-in-the-gaps-of-the-beat`、`no-music-only-narration-and-cues`、`one-tempo-one-palette-to-the-end`、`pick-from-licensed-library` |
| `#ending` | `corner-dots-fly-out-into-recap-list`、`end-on-a-question-to-viewers`、`end-with-cost-and-own-view`、`hold-on-one-big-line`、`install-card-solid-behind-commands`、`making-of-note-at-the-end`、`recap-three-numbered-pills`、`shared-series-outro`、`three-audience-cards-then-logo` |
| `#subtitles` | `extra-language-meaning-first-back-translated`、`separate-subtitle-file-word-timed`、`subtitles-burned-in` |
| `#evidence` | `big-number-card`、`big-value-pops-over-product`、`number-tiles`、`photo-as-evidence-in-small-frame`、`quote-card-on-paper`、`two-bars-compare` |
| `#compare` | `before-now-two-line-card`、`concept-card-fixed-colour`、`two-bars-compare`、`two-big-frames-side-by-side` |

### 用在哪種片

| 標籤 | 有哪些 |
|---|---|
| `#tui` | `big-value-pops-over-product`、`box-around-the-words`、`conclusion-line-after-each-part`、`corner-circles-with-preview-and-recap`、`corner-dots-fly-out-into-recap-list`、`fly-to-center-tick-and-return`、`full-page-chapter-card`、`install-card-solid-behind-commands`、`keycap-strip-at-bottom`、`narration-first-picture-waits`、`preview-items-as-narrated`、`ripple-ring-at-the-point`、`script-records-real-terminal-one-take`、`stock-synth-voice-audition`、`title-card-open`、`typed-char-by-char-reply-fades-in`、`zoom-in-and-dim-the-rest` |
| `#management` | `before-now-two-line-card`、`big-value-pops-over-product`、`box-around-the-words`、`corner-circles-with-preview-and-recap`、`corner-dots-fly-out-into-recap-list`、`fly-to-center-tick-and-return`、`gentle-crossfade`、`no-key-marks-narration-says-it`、`own-voice-local-synth`、`preview-items-as-narrated`、`record-real-browser`、`ripple-ring-at-the-point`、`subtitles-burned-in`、`title-card-open`、`zoom-in-and-dim-the-rest` |
| `#concept` | `board-fades-title-fades-in`、`cards-new-bright-old-dim`、`confused-stick-figure`、`cover-with-keyword-pills`、`cursor-arrives-first`、`hold-on-one-big-line`、`one-board-adds-every-few-seconds`、`page-number-progress-line-kicker`、`redraw-everything-no-screenshots`、`steps-in-a-row-with-lines`、`title-is-a-question`、`whole-film-map` |
| `#slides` | `board-fades-title-fades-in`、`cards-new-bright-old-dim`、`cover-with-keyword-pills`、`cursor-arrives-first`、`page-number-progress-line-kicker` |
| `#tutorial` | `growing-artifact`、`no-card-just-well-then`、`record-narration-then-screen-by-hand`、`section-card-on-illustration`、`section-card-over-narration`、`shortcut-plate-near-the-action`、`small-table-before-doing-it`、`story-of-a-person-first` |
| `#docs` | `highlighter-on-docs` |
| `#explainer` | `chapter-names-along-the-top`、`code-window-diff-lines`、`concept-card-fixed-colour`、`cover-flash-then-talk`、`end-on-a-question-to-viewers`、`end-with-cost-and-own-view`、`keycap-beside-mock-window`、`last-line-throws-next-topic`、`layered-stack-board`、`number-tiles`、`numbered-chapter-card-big-ghost-number`、`numbered-rows-with-red-cross`、`one-board-adds-every-few-seconds`、`one-cutaway-diagram-all-film`、`one-dark-canvas-no-product`、`photo-as-evidence-in-small-frame`、`quote-card-on-paper`、`recap-three-numbered-pills`、`recurring-mock-windows`、`redraw-everything-no-screenshots`、`small-pill-labels`、`state-the-misconception-first`、`steps-in-a-row-with-lines`、`timeline-with-active-dot`、`title-is-a-question`、`two-bars-compare`、`two-big-frames-side-by-side` |
| `#promo` | `hard-cut-on-the-beat`、`no-narration-only-picture-text-music`、`product-plays-itself`、`screen-inside-real-photo` |
| `#app` | `fake-clock-product-acts`、`one-side-bright-other-dim`、`record-phone-simulator`、`several-phones-side-by-side`、`tap-circle-and-swipe-gesture` |
| `#cli` | `install-card-solid-behind-commands`、`script-records-real-terminal-one-take` |

### 成色

| 標籤 | 有哪些 |
|---|---|
| `#made` | `before-now-two-line-card`、`big-value-pops-over-product`、`box-around-the-words`、`center-tick-then-merge-to-corner`、`change-on-sentence-start-land-on-keyword`、`computed-score-under-narration`、`corner-circles-with-preview-and-recap`、`corner-dots-fly-out-into-recap-list`、`fly-to-center-tick-and-return`、`full-page-chapter-card`、`gentle-crossfade`、`hard-cut-on-the-beat`、`install-card-solid-behind-commands`、`keycap-strip-at-bottom`、`making-of-note-at-the-end`、`narration-first-picture-waits`、`no-key-marks-narration-says-it`、`no-narration-only-picture-text-music`、`one-tempo-one-palette-to-the-end`、`own-voice-local-synth`、`preview-items-as-narrated`、`record-real-browser`、`ripple-ring-at-the-point`、`script-records-real-terminal-one-take`、`separate-subtitle-file-word-timed`、`shared-series-outro`、`stock-synth-voice-audition`、`subtitles-burned-in`、`temp-voice-for-rough-preview`、`tick-in-corner`、`title-card-open`、`typed-char-by-char-reply-fades-in`、`zoom-in-and-dim-the-rest` |
| `#learned` | `act-out-the-failure-first`、`big-number-card`、`board-fades-title-fades-in`、`cards-new-bright-old-dim`、`chapter-names-along-the-top`、`code-window-diff-lines`、`colour-per-section`、`concept-card-fixed-colour`、`confused-stick-figure`、`cover-flash-then-talk`、`cover-with-keyword-pills`、`cursor-arrives-first`、`end-on-a-question-to-viewers`、`end-with-cost-and-own-view`、`enlarge-small-thing-to-centre`、`extra-language-meaning-first-back-translated`、`fake-clock-product-acts`、`growing-artifact`、`highlight-and-translate-label`、`highlighter-on-docs`、`hold-on-one-big-line`、`keycap-beside-mock-window`、`last-line-throws-next-topic`、`layered-stack-board`、`no-card-just-well-then`、`number-tiles`、`numbered-chapter-card-big-ghost-number`、`numbered-rows-with-red-cross`、`one-board-adds-every-few-seconds`、`one-cutaway-diagram-all-film`、`one-dark-canvas-no-product`、`one-side-bright-other-dim`、`page-number-progress-line-kicker`、`photo-as-evidence-in-small-frame`、`pick-from-licensed-library`、`picture-first-freeze-for-narration`、`product-plays-itself`、`quote-card-on-paper`、`recap-three-numbered-pills`、`record-narration-then-screen-by-hand`、`record-phone-simulator`、`recurring-mock-windows`、`redraw-everything-no-screenshots`、`screen-inside-real-photo`、`section-card-on-illustration`、`section-card-over-narration`、`several-phones-side-by-side`、`shortcut-plate-near-the-action`、`small-pill-labels`、`small-table-before-doing-it`、`state-the-misconception-first`、`steps-in-a-row-with-lines`、`story-of-a-person-first`、`tap-circle-and-swipe-gesture`、`three-audience-cards-then-logo`、`timeline-with-active-dot`、`title-is-a-question`、`two-bars-compare`、`two-big-frames-side-by-side`、`whole-film-map` |
| `#superseded` | `center-tick-then-merge-to-corner`、`conclusion-line-after-each-part`、`count-and-segment-bar-only`、`tick-in-corner` |
| `#rejected` | `bells-long-reverb-slow`、`cloud-ai-whole-track`、`colour-wipe`、`items-along-the-bottom`、`label-following-the-cursor`、`left-step-list` |
| `#untested` | `narration-in-the-gaps-of-the-beat`、`no-music-only-narration-and-cues`、`user-records-own-voice` |

### 長什麼樣、怎麼動

| 標籤 | 有哪些 |
|---|---|
| `#accent-word` | `numbered-chapter-card-big-ghost-number` |
| `#ad-like` | `narration-in-the-gaps-of-the-beat` |
| `#agenda` | `preview-items-as-narrated` |
| `#ai-generated` | `cloud-ai-whole-track` |
| `#ai-voice` | `making-of-note-at-the-end` |
| `#all` | `change-on-sentence-start-land-on-keyword` |
| `#always-on` | `chapter-names-along-the-top`、`items-along-the-bottom`、`layered-stack-board`、`left-step-list` |
| `#architecture` | `layered-stack-board` |
| `#arrow` | `small-table-before-doing-it` |
| `#artifact` | `growing-artifact` |
| `#audiences` | `three-audience-cards-then-logo` |
| `#audition` | `pick-from-licensed-library`、`stock-synth-voice-audition` |
| `#back-translation` | `extra-language-meaning-first-back-translated` |
| `#bars` | `two-bars-compare` |
| `#beat` | `computed-score-under-narration`、`hard-cut-on-the-beat` |
| `#before-after` | `before-now-two-line-card`、`recurring-mock-windows`、`small-table-before-doing-it`、`two-big-frames-side-by-side` |
| `#bells` | `bells-long-reverb-slow` |
| `#big-line` | `hold-on-one-big-line` |
| `#big-title` | `section-card-over-narration` |
| `#bilingual` | `highlight-and-translate-label`、`section-card-over-narration` |
| `#board` | `board-fades-title-fades-in`、`layered-stack-board`、`one-board-adds-every-few-seconds`、`page-number-progress-line-kicker` |
| `#bottom` | `items-along-the-bottom` |
| `#bottom-strip` | `keycap-strip-at-bottom` |
| `#box` | `box-around-the-words` |
| `#boxes` | `steps-in-a-row-with-lines` |
| `#browser` | `record-real-browser` |
| `#build-up` | `one-board-adds-every-few-seconds`、`one-cutaway-diagram-all-film` |
| `#burned-in` | `subtitles-burned-in` |
| `#call-to-action` | `install-card-solid-behind-commands` |
| `#callback` | `recurring-mock-windows` |
| `#callout` | `code-window-diff-lines` |
| `#capsule` | `corner-circles-with-preview-and-recap`、`corner-dots-fly-out-into-recap-list`、`fly-to-center-tick-and-return`、`tick-in-corner` |
| `#captions` | `separate-subtitle-file-word-timed`、`subtitles-burned-in` |
| `#cards` | `cards-new-bright-old-dim`、`three-audience-cards-then-logo` |
| `#cause-effect` | `several-phones-side-by-side`、`steps-in-a-row-with-lines` |
| `#center` | `center-tick-then-merge-to-corner` |
| `#centre` | `enlarge-small-thing-to-centre` |
| `#change` | `before-now-two-line-card` |
| `#chapter-card` | `full-page-chapter-card`、`numbered-chapter-card-big-ghost-number` |
| `#chapter-names` | `chapter-names-along-the-top` |
| `#char-by-char` | `typed-char-by-char-reply-fades-in` |
| `#chart` | `two-bars-compare` |
| `#checkmark` | `fly-to-center-tick-and-return` |
| `#chinese` | `own-voice-local-synth` |
| `#choices` | `end-on-a-question-to-viewers` |
| `#claim` | `full-page-chapter-card` |
| `#cloud` | `cloud-ai-whole-track` |
| `#code` | `code-window-diff-lines` |
| `#cold-open` | `act-out-the-failure-first`、`product-plays-itself` |
| `#colour-block` | `colour-wipe` |
| `#colour-coding` | `colour-per-section`、`concept-card-fixed-colour` |
| `#colour-meaning` | `small-pill-labels` |
| `#command` | `enlarge-small-thing-to-centre` |
| `#commands` | `install-card-solid-behind-commands` |
| `#comments` | `end-on-a-question-to-viewers` |
| `#composite` | `screen-inside-real-photo` |
| `#computed` | `computed-score-under-narration` |
| `#concept-card` | `colour-per-section`、`concept-card-fixed-colour` |
| `#conclusion` | `conclusion-line-after-each-part`、`small-pill-labels` |
| `#connectors` | `steps-in-a-row-with-lines` |
| `#consent` | `own-voice-local-synth` |
| `#continuous` | `no-card-just-well-then` |
| `#corner` | `big-value-pops-over-product`、`corner-circles-with-preview-and-recap`、`corner-dots-fly-out-into-recap-list`、`count-and-segment-bar-only`、`fly-to-center-tick-and-return`、`tick-in-corner` |
| `#cover` | `cover-flash-then-talk`、`cover-with-keyword-pills` |
| `#credit` | `photo-as-evidence-in-small-frame` |
| `#credits` | `making-of-note-at-the-end` |
| `#crossfade` | `gentle-crossfade` |
| `#cues` | `no-music-only-narration-and-cues` |
| `#cursor` | `cursor-arrives-first`、`label-following-the-cursor` |
| `#cutaway` | `one-cutaway-diagram-all-film` |
| `#cuts-on-beat` | `one-tempo-one-palette-to-the-end` |
| `#dark` | `concept-card-fixed-colour`、`section-card-over-narration` |
| `#dark-canvas` | `one-dark-canvas-no-product` |
| `#data-shape` | `small-table-before-doing-it` |
| `#demo-data` | `making-of-note-at-the-end`、`script-records-real-terminal-one-take` |
| `#demo-mode` | `record-phone-simulator` |
| `#developer` | `code-window-diff-lines` |
| `#diagram` | `cover-with-keyword-pills`、`one-cutaway-diagram-all-film`、`redraw-everything-no-screenshots` |
| `#diff` | `code-window-diff-lines` |
| `#dim` | `cards-new-bright-old-dim`、`corner-dots-fly-out-into-recap-list`、`enlarge-small-thing-to-centre`、`fly-to-center-tick-and-return`、`one-side-bright-other-dim`、`zoom-in-and-dim-the-rest` |
| `#dim-old` | `one-board-adds-every-few-seconds` |
| `#disclosure` | `making-of-note-at-the-end` |
| `#dots` | `corner-circles-with-preview-and-recap`、`timeline-with-active-dot` |
| `#ducking` | `computed-score-under-narration` |
| `#elimination` | `numbered-rows-with-red-cross` |
| `#english` | `stock-synth-voice-audition` |
| `#enlarge` | `corner-dots-fly-out-into-recap-list`、`enlarge-small-thing-to-centre` |
| `#existing-recording` | `picture-first-freeze-for-narration` |
| `#explain-term` | `concept-card-fixed-colour` |
| `#fade` | `board-fades-title-fades-in`、`gentle-crossfade` |
| `#fade-in` | `typed-char-by-char-reply-fades-in` |
| `#fake-clock` | `fake-clock-product-acts` |
| `#fast-start` | `cover-flash-then-talk` |
| `#flash` | `cover-flash-then-talk` |
| `#flashy` | `colour-wipe` |
| `#flow` | `steps-in-a-row-with-lines` |
| `#fly-between` | `one-side-bright-other-dim` |
| `#fly-to-center` | `corner-dots-fly-out-into-recap-list`、`fly-to-center-tick-and-return` |
| `#foreign-ui` | `highlight-and-translate-label` |
| `#frame` | `box-around-the-words` |
| `#freeze` | `picture-first-freeze-for-narration` |
| `#full-page` | `full-page-chapter-card` |
| `#gaps` | `narration-in-the-gaps-of-the-beat` |
| `#gesture` | `tap-circle-and-swipe-gesture` |
| `#ghost-number` | `numbered-chapter-card-big-ghost-number` |
| `#grid` | `whole-film-map` |
| `#hard-cut` | `hard-cut-on-the-beat` |
| `#hi-res` | `record-real-browser` |
| `#highlight` | `box-around-the-words`、`chapter-names-along-the-top`、`layered-stack-board` |
| `#highlighter` | `highlight-and-translate-label`、`highlighter-on-docs` |
| `#history` | `timeline-with-active-dot` |
| `#hold` | `conclusion-line-after-each-part`、`hold-on-one-big-line`、`title-card-open` |
| `#hook` | `act-out-the-failure-first`、`cover-flash-then-talk`、`last-line-throws-next-topic`、`state-the-misconception-first`、`title-is-a-question` |
| `#icon` | `big-number-card` |
| `#illustration` | `section-card-on-illustration`、`story-of-a-person-first` |
| `#in-context` | `screen-inside-real-photo` |
| `#input` | `enlarge-small-thing-to-centre` |
| `#install` | `install-card-solid-behind-commands` |
| `#internal` | `no-music-only-narration-and-cues` |
| `#intro` | `title-card-open` |
| `#keyboard` | `keycap-strip-at-bottom` |
| `#keycap` | `keycap-beside-mock-window`、`keycap-strip-at-bottom` |
| `#keyword` | `change-on-sentence-start-land-on-keyword` |
| `#keywords` | `cover-with-keyword-pills` |
| `#kicker` | `page-number-progress-line-kicker` |
| `#label` | `conclusion-line-after-each-part`、`highlight-and-translate-label`、`label-following-the-cursor`、`small-pill-labels` |
| `#label-chips` | `before-now-two-line-card` |
| `#layers` | `layered-stack-board` |
| `#lead-the-eye` | `cursor-arrives-first` |
| `#leave-product` | `big-number-card`、`concept-card-fixed-colour` |
| `#library` | `pick-from-licensed-library` |
| `#licence` | `photo-as-evidence-in-small-frame` |
| `#licensed` | `pick-from-licensed-library` |
| `#list` | `numbered-rows-with-red-cross` |
| `#local` | `own-voice-local-synth` |
| `#logo` | `three-audience-cards-then-logo` |
| `#long` | `no-card-just-well-then`、`section-card-on-illustration`、`story-of-a-person-first` |
| `#manual` | `record-narration-then-screen-by-hand` |
| `#map` | `whole-film-map` |
| `#minimal` | `no-key-marks-narration-says-it` |
| `#minimap` | `zoom-in-and-dim-the-rest` |
| `#misconception` | `confused-stick-figure`、`state-the-misconception-first` |
| `#mistakes` | `confused-stick-figure` |
| `#mobile` | `record-phone-simulator`、`several-phones-side-by-side`、`tap-circle-and-swipe-gesture` |
| `#mock-window` | `keycap-beside-mock-window` |
| `#mock-windows` | `recurring-mock-windows` |
| `#motif` | `recurring-mock-windows` |
| `#multi-device` | `one-side-bright-other-dim`、`several-phones-side-by-side` |
| `#multi-language` | `extra-language-meaning-first-back-translated`、`separate-subtitle-file-word-timed` |
| `#music-led` | `no-narration-only-picture-text-music` |
| `#music-synced` | `hard-cut-on-the-beat` |
| `#muted-viewing` | `subtitles-burned-in` |
| `#myth` | `state-the-misconception-first` |
| `#name` | `title-card-open` |
| `#narration-first` | `narration-first-picture-waits`、`record-narration-then-screen-by-hand` |
| `#narration-synced` | `before-now-two-line-card`、`preview-items-as-narrated` |
| `#no-card` | `no-card-just-well-then` |
| `#no-hard-cuts` | `one-dark-canvas-no-product` |
| `#no-late-entries` | `one-tempo-one-palette-to-the-end` |
| `#no-music` | `no-music-only-narration-and-cues` |
| `#no-narration` | `hard-cut-on-the-beat`、`no-narration-only-picture-text-music`、`one-tempo-one-palette-to-the-end`、`product-plays-itself` |
| `#no-numbers` | `growing-artifact` |
| `#no-overlay` | `no-key-marks-narration-says-it` |
| `#no-screenshots` | `redraw-everything-no-screenshots` |
| `#no-subscribe-card` | `hold-on-one-big-line` |
| `#no-title` | `product-plays-itself` |
| `#not-public` | `temp-voice-for-rough-preview` |
| `#number` | `big-number-card`、`big-value-pops-over-product` |
| `#numbered` | `corner-circles-with-preview-and-recap`、`numbered-chapter-card-big-ghost-number`、`numbered-rows-with-red-cross`、`preview-items-as-narrated`、`recap-three-numbered-pills` |
| `#numbers` | `number-tiles` |
| `#on-press` | `keycap-strip-at-bottom` |
| `#one-at-a-time` | `before-now-two-line-card`、`cards-new-bright-old-dim`、`preview-items-as-narrated` |
| `#one-object` | `corner-dots-fly-out-into-recap-list`、`fly-to-center-tick-and-return` |
| `#one-palette` | `one-tempo-one-palette-to-the-end` |
| `#one-take` | `script-records-real-terminal-one-take` |
| `#one-tempo` | `one-tempo-one-palette-to-the-end` |
| `#opinion` | `end-with-cost-and-own-view` |
| `#options` | `numbered-rows-with-red-cross` |
| `#ordinal` | `full-page-chapter-card` |
| `#other-platform` | `keycap-beside-mock-window` |
| `#output` | `typed-char-by-char-reply-fades-in` |
| `#outro` | `end-on-a-question-to-viewers`、`end-with-cost-and-own-view`、`hold-on-one-big-line`、`install-card-solid-behind-commands`、`making-of-note-at-the-end`、`shared-series-outro`、`three-audience-cards-then-logo` |
| `#over-narration` | `section-card-over-narration` |
| `#over-product` | `big-value-pops-over-product` |
| `#own-voice` | `own-voice-local-synth` |
| `#page-number` | `board-fades-title-fades-in`、`page-number-progress-line-kicker` |
| `#pain-point` | `act-out-the-failure-first` |
| `#palette` | `colour-per-section` |
| `#paper` | `quote-card-on-paper` |
| `#pause` | `full-page-chapter-card` |
| `#per-platform` | `shortcut-plate-near-the-action` |
| `#persona` | `section-card-on-illustration`、`story-of-a-person-first` |
| `#photo` | `photo-as-evidence-in-small-frame` |
| `#picture-first` | `picture-first-freeze-for-narration` |
| `#picture-waits` | `narration-first-picture-waits` |
| `#pill` | `conclusion-line-after-each-part`、`small-pill-labels` |
| `#pills` | `cover-with-keyword-pills`、`recap-three-numbered-pills`、`steps-in-a-row-with-lines` |
| `#plate` | `shortcut-plate-near-the-action` |
| `#platform` | `cover-flash-then-talk`、`separate-subtitle-file-word-timed` |
| `#platform-end-screen` | `shared-series-outro` |
| `#playlist` | `shared-series-outro` |
| `#pointer` | `cursor-arrives-first` |
| `#pop` | `big-value-pops-over-product` |
| `#problem` | `act-out-the-failure-first`、`story-of-a-person-first` |
| `#product-first` | `product-plays-itself` |
| `#progress-line` | `page-number-progress-line-kicker` |
| `#prompt` | `enlarge-small-thing-to-centre` |
| `#proof` | `big-value-pops-over-product` |
| `#pulse` | `ripple-ring-at-the-point` |
| `#purpose-first` | `shortcut-plate-near-the-action` |
| `#question` | `act-out-the-failure-first`、`end-on-a-question-to-viewers`、`last-line-throws-next-topic`、`title-is-a-question` |
| `#quiet` | `gentle-crossfade` |
| `#quote` | `quote-card-on-paper` |
| `#ratio` | `two-bars-compare` |
| `#readable` | `enlarge-small-thing-to-centre` |
| `#readme` | `highlighter-on-docs` |
| `#real-instruments` | `pick-from-licensed-library` |
| `#real-photo` | `screen-inside-real-photo` |
| `#real-recording` | `record-real-browser`、`script-records-real-terminal-one-take` |
| `#red-cross` | `numbered-rows-with-red-cross` |
| `#red-green` | `code-window-diff-lines` |
| `#red-pill` | `state-the-misconception-first` |
| `#redrawn` | `one-board-adds-every-few-seconds`、`one-dark-canvas-no-product`、`redraw-everything-no-screenshots` |
| `#return` | `one-cutaway-diagram-all-film` |
| `#reverb` | `bells-long-reverb-slow` |
| `#rhythm` | `narration-in-the-gaps-of-the-beat` |
| `#ring` | `ripple-ring-at-the-point` |
| `#ripple` | `ripple-ring-at-the-point` |
| `#rule` | `change-on-sentence-start-land-on-keyword` |
| `#scene` | `section-card-on-illustration` |
| `#score` | `computed-score-under-narration`、`one-tempo-one-palette-to-the-end` |
| `#script` | `last-line-throws-next-topic` |
| `#scripted` | `script-records-real-terminal-one-take` |
| `#section` | `colour-per-section` |
| `#section-card` | `section-card-on-illustration`、`section-card-over-narration` |
| `#segment-bar` | `count-and-segment-bar-only` |
| `#self-recorded` | `user-records-own-voice` |
| `#sentence-start` | `change-on-sentence-start-land-on-keyword` |
| `#series` | `shared-series-outro` |
| `#shared` | `shared-series-outro` |
| `#short-notes` | `computed-score-under-narration` |
| `#shortcut` | `shortcut-plate-near-the-action` |
| `#side-by-side` | `several-phones-side-by-side` |
| `#sidebar` | `left-step-list` |
| `#sidecar` | `separate-subtitle-file-word-timed` |
| `#silence-before-peak` | `one-tempo-one-palette-to-the-end` |
| `#simulator` | `record-phone-simulator` |
| `#slow` | `bells-long-reverb-slow` |
| `#small-frame` | `photo-as-evidence-in-small-frame` |
| `#small-target` | `ripple-ring-at-the-point` |
| `#solemn` | `bells-long-reverb-slow` |
| `#solid-background` | `install-card-solid-behind-commands` |
| `#solo` | `record-narration-then-screen-by-hand` |
| `#source` | `number-tiles`、`quote-card-on-paper` |
| `#source-credit` | `one-dark-canvas-no-product` |
| `#speech-bubble` | `confused-stick-figure` |
| `#stack` | `layered-stack-board` |
| `#staged` | `fake-clock-product-acts` |
| `#stagger` | `corner-dots-fly-out-into-recap-list` |
| `#stamp` | `act-out-the-failure-first` |
| `#stat` | `big-number-card` |
| `#stats` | `number-tiles` |
| `#stay-on-product` | `big-value-pops-over-product` |
| `#steps` | `left-step-list`、`steps-in-a-row-with-lines` |
| `#stick-figure` | `confused-stick-figure` |
| `#story` | `growing-artifact`、`story-of-a-person-first` |
| `#structure` | `one-cutaway-diagram-all-film` |
| `#subtitle` | `numbered-chapter-card-big-ghost-number` |
| `#subtle` | `gentle-crossfade` |
| `#summary` | `corner-dots-fly-out-into-recap-list`、`recap-three-numbered-pills` |
| `#swipe` | `tap-circle-and-swipe-gesture` |
| `#synth` | `stock-synth-voice-audition` |
| `#system-voice` | `temp-voice-for-rough-preview` |
| `#table` | `small-table-before-doing-it` |
| `#tagline` | `three-audience-cards-then-logo`、`title-card-open` |
| `#takeaway` | `conclusion-line-after-each-part`、`small-pill-labels` |
| `#tap` | `tap-circle-and-swipe-gesture` |
| `#temp` | `temp-voice-for-rough-preview` |
| `#terminal` | `script-records-real-terminal-one-take`、`typed-char-by-char-reply-fades-in` |
| `#text-on-screen` | `no-narration-only-picture-text-music` |
| `#tick` | `center-tick-then-merge-to-corner`、`fly-to-center-tick-and-return`、`tick-in-corner` |
| `#tiles` | `number-tiles` |
| `#time-based` | `fake-clock-product-acts` |
| `#timeline` | `timeline-with-active-dot` |
| `#timing` | `change-on-sentence-start-land-on-keyword` |
| `#title` | `board-fades-title-fades-in`、`title-is-a-question` |
| `#title-card` | `title-card-open` |
| `#top-bar` | `chapter-names-along-the-top` |
| `#touch` | `tap-circle-and-swipe-gesture` |
| `#tradeoff` | `end-with-cost-and-own-view`、`two-big-frames-side-by-side` |
| `#translation` | `extra-language-meaning-first-back-translated`、`highlight-and-translate-label` |
| `#two-columns` | `two-big-frames-side-by-side` |
| `#two-lines` | `before-now-two-line-card` |
| `#two-objects` | `center-tick-then-merge-to-corner` |
| `#two-sides` | `one-side-bright-other-dim` |
| `#two-stage` | `shortcut-plate-near-the-action` |
| `#typing` | `typed-char-by-char-reply-fades-in` |
| `#under-narration` | `computed-score-under-narration` |
| `#update` | `before-now-two-line-card` |
| `#value` | `big-value-pops-over-product` |
| `#verbatim` | `quote-card-on-paper` |
| `#versions` | `timeline-with-active-dot` |
| `#voice` | `own-voice-local-synth`、`stock-synth-voice-audition`、`user-records-own-voice` |
| `#web` | `record-real-browser` |
| `#webpage` | `highlighter-on-docs` |
| `#window` | `code-window-diff-lines` |
| `#wipe` | `colour-wipe` |
| `#word-timing` | `narration-first-picture-waits`、`separate-subtitle-file-word-timed` |
| `#zoom` | `one-cutaway-diagram-all-film`、`zoom-in-and-dim-the-rest` |

現在 104 種(2026-12-11;格式使用者定了)。`../catalog.md` 第 2 節各包的每一列都有對應的檔。從別的片學來的多半只有樣子、適合與弱點,還沒有量過的做法與數值;用之前先小規模試一次。
