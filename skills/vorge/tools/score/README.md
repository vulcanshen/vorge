# score:用程式寫音符,用 Mac 上的鋼琴取樣算成配樂

零件 `sounds/familiar-piece-ground-loops-in-whole-rounds` 的做法。2026-12-25 加。

| 檔 | 做什麼 |
|---|---|
| `canon.py` | 照這支片的時間寫出帕海貝爾〈卡農〉(公版)的鋼琴音符,再交給 `render.swift` 算成 wav |
| `render.swift` | 把音符(`score.json`)用 GarageBand 裝的取樣樂器離線算成 wav,比實際播放快很多;`canon.py` 會自己編譯它 |

```
python3 -I canon.py <canon.json> <輸出.wav>              # 整支
python3 -I canon.py <canon.json> <輸出.wav> <起> <迄>    # 只算這幾秒,給使用者聽某一段
```

- 輸出的資料夾裡會多三個檔:`score.json`(音符)、`score-render`(編好的程式,`render.swift` 改了才重編)、`score-raw.wav`(淡入淡出、限幅之前)。
- 需要:Xcode 的命令列工具(`swiftc`)、ffmpeg、GarageBand 的鋼琴取樣 `/Library/Application Support/Logic/Sampler Instruments/01 Acoustic Pianos/Grand Piano.exs`。沒有取樣時程式會停下來說明;取樣要使用者自己在 GarageBand 裡下載,Vorge 不代下載。環境變數 `PIANO=Yamaha Grand Piano` 換另一台。
- 算出來的配樂交給 `../finish/music.py`(build.md 5b 第 2b 步)或片子自己的混音。

## canon.json

時間都是成品的秒數。由這支片的時間表算出來,不手填。

| 欄 | 意思 |
|---|---|
| `seconds` | 配樂總長(等於片長) |
| `intro` | 選用。`from`、`to`:片頭在第一個長段之前,左手只按長音(和弦表的最後四個和弦) |
| `stretches` | 長段,一段一個。`from`、`to`:這一段的起訖;和弦整輪循環,輪數取最接近的整數輪(至少 1 輪),一個和弦的長度微調到剛好填滿,程式會印出「幾輪、一個和弦幾秒」 |
| `stretches[].parts` | 這一段裡畫面換段的點,一個畫面段一個:`at`(畫面段開始的秒數;第一個要等於長段的 `from`)、`right`(右手彈哪幾條旋律,見下表;第二條以後小聲 14)、`left`(左手:`broken` 分解和弦、`full` 再加低八度)、`loud`(力度加多少,0 到 13 用過)、`octave`(選用,`true` 時第一條旋律再疊高八度)。換段時等到下一個和弦開始才換彈法 |
| `climb` | 選用。`from`、`to`:兩個長段之間的停頓(例如兩張字卡)結束前,A 和弦的音由低往高爬、越來越大聲,接進下一段開頭的 D |
| `beats` | 選用。片尾連續換東西的那段:`from`、`to` 要剛好是整數個 2 秒的和弦;`at` 是每次換的秒數(做過的一支每 0.5 秒一次,四次一個和弦),每次加一個高音與一個低音;其餘欄跟 `parts` 一樣 |
| `end` | 片尾卡開始的秒數:從低到高滾奏一個 D 和弦,再接幾個往上、越來越輕的音 |

右手的旋律(一條就是和弦表一輪,8 個和弦):

| 名字 | 聽起來 |
|---|---|
| `one` | 一個和弦一個音,最慢 |
| `under` | 一個和弦一個音,比 `one` 低,跟它疊在一起是兩聲部 |
| `two`、`two_b` | 一個和弦兩個音 |
| `four`、`four_b` | 一個和弦四個音 |
| `eight` | 最有名的那段(長短短、加上一串八個短音) |

長段沒有蓋到的時間不彈(做過的一支:第一張字卡那 3 秒完全沒聲音,前一段留在 A 和弦上自然消失)。

## 做過的一支

一支 4 分 58 秒的桌面程式展示片(2026-12-25 使用者定案)。用 `canon.json` 重算的音符、算出來的聲音,跟那支片自己的程式算出來的逐 byte 相同。那支片的設定:

- `intro` 0 到 14.5 秒;兩個長段:14.5 到 160.5 秒(9 輪,一個和弦 2.028 秒)、166.5 到 282.9 秒(7 輪,2.078 秒)。
- 第一段 8 個畫面段依序:`one`/`one+under`/`two`/`two_b`/`two`/`four`/`two`/`one+under`,`broken`,力度 2 到 6;第二段 5 個:`eight`/`four+under`/`four_b`/`two_b+under`/`eight`(高八度),`full`,力度 8 到 13。
- `climb` 在第二張字卡(163.5 到 166.5 秒);`beats` 282.9 到 290.9 秒,換 14 次主題;`end` 290.9 秒。
- 混音(那支片自己做的):配樂 −7 dB;旁白出聲時 `sidechaincompress`(threshold 0.015、ratio 6、attack 60、release 700);整支 `loudnorm` 到 −16 LUFS、峰值 −1.5 dBFS。

## 弱點

- 只有一首曲子、一種樂器。換曲子要改 `GROUND` 與 `RIGHT`,沒做過。
- 這台鋼琴的取樣按住也在兩秒內沒聲音:長音撐不住,片尾才另外加往上的音與一軌比較濕的殘響。
- 只在 macOS 上能用(AVFoundation 與 GarageBand 的取樣)。
