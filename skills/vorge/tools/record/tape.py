"""終端機的一段:從一份步驟表同時產生
  <out>/take.tape   給 VHS 錄
  <out>/log.json    每個指令在第幾秒開始打、第幾秒按 Enter、在第幾列、輸出在第幾列(合成時畫框與排旁白用)
全部用固定的等待時間,不用「等到畫面出現某字」,這樣時間算得出來。

usage: python3 -I tape.py <steps.json> <out_dir>

steps.json(每個鍵都是呼叫者的;沒寫的用括號裡的預設):
  { "output": "take.mp4", "shell": "zsh", "font": "字型名(VHS 預設)", "font_size": 28, "padding": 28,
    "width": 1920, "height": 976, "theme": "主題名(VHS 預設)", "framerate": 30, "typing_ms": 50,
    "hidden": ["錄之前不讓觀眾看到的準備指令,一行一個(進沙盒、設提示字元、clear)"],
    "lead_in": 1.5,
    "steps": [ { "key": "代號", "cmd": "要打的指令", "wait": 按 Enter 後等幾秒, "out_rows": 輸出幾列 } ] }
指令裡不能有反引號(VHS 的 Type 用它包字串)。
"""
import json
import sys
from pathlib import Path

spec = json.load(open(sys.argv[1], encoding="utf-8"))
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
g = spec.get
type_ms, lead = g("typing_ms", 50), g("lead_in", 1.5)
tape = [f'Output {g("output", "take.mp4")}', f'Set Shell "{g("shell", "zsh")}"']
if g("font"):
    tape.append(f'Set FontFamily "{g("font")}"')
tape += [f'Set FontSize {g("font_size", 28)}', f'Set Width {g("width", 1920)}', f'Set Height {g("height", 976)}']
if g("theme"):
    tape.append(f'Set Theme "{g("theme")}"')
tape += [f'Set Padding {g("padding", 28)}', f'Set Framerate {g("framerate", 30)}', f"Set TypingSpeed {type_ms}ms", ""]
if g("hidden"):
    tape.append("Hide")
    for line in g("hidden"):
        assert "`" not in line, "準備指令裡不能有反引號: " + line
        tape += [f"Type `{line}`", "Enter"]
    tape += ["Sleep 2s", "Show", ""]
tape.append(f"Sleep {int(lead * 1000)}ms")
t, row, log = lead, 0, []
for s in spec["steps"]:
    cmd, wait, outs = s["cmd"], s["wait"], s.get("out_rows", 0)
    assert "`" not in cmd, "指令裡不能有反引號: " + cmd
    start = t
    tape += [f"Type `{cmd}`", "Sleep 500ms", "Enter", f"Sleep {int(wait * 1000)}ms"]
    t += len(cmd) * type_ms / 1000 + 0.5
    log.append({"key": s["key"], "cmd": cmd, "typeFrom": round(start, 2), "enterAt": round(t, 2), "row": row,
                "outRow": row + 1 if outs else None, "until": round(t + wait, 2)})
    t += wait
    row += 1 + outs
tape += ["Sleep 1s"]
(out / "take.tape").write_text("\n".join(tape) + "\n", encoding="utf-8")
(out / "log.json").write_text(json.dumps({"font_size": g("font_size", 28), "padding": g("padding", 28), "end": round(t + 1, 2), "steps": log},
                                         ensure_ascii=False, indent=1), encoding="utf-8")
print("預計", round(t + 1, 1), "秒;", len(spec["steps"]), "個指令")
