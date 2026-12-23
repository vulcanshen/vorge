"""整片聽寫(收工清單第 9 項):把成品的聲音聽寫回來,跟念法稿比,印出對到幾成的字。

usage: <有 whisper、pypinyin、soundfile 的 python> -I dictate.py <成品.mp4> <narration.json>

比法跟 ../spoken 一樣:中文一個字一個單位、不分聲調的拼音;英文與數字一個字母一個單位。
不到八成結束碼 1(門檻見 build.md 收工清單第 9 項)。模型用 medium,跟 ../spoken 同一個。
"""
import difflib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "spoken"))
from spoken import units  # noqa: E402
import whisper  # noqa: E402

if len(sys.argv) < 3:
    sys.exit(__doc__)
film, narration = sys.argv[1], sys.argv[2]
script = "".join(s["text"] for s in json.loads(Path(narration).read_text())["scenes"])
with tempfile.TemporaryDirectory() as d:
    wav = Path(d) / "a.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, "-ac", "1", "-ar", "16000", str(wav)], check=True)
    heard = whisper.load_model("medium").transcribe(str(wav), language="zh")["text"]
a = [u for u, _ in units(script)]
b = [u for u, _ in units(heard)]
got = sum(m.size for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
rate = got / len(a) if a else 0
print(f"整片聽寫:稿子 {len(a)} 字,聽寫 {len(b)} 字,對到 {got} 字({rate:.1%})")
sys.exit(0 if rate >= 0.8 else 1)
