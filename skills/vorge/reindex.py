"""重建 members.md 的標籤索引:讀各成員資料夾每個檔的「標籤」那一行。加了或改了成員檔之後跑一次。
usage: python3 -I reindex.py"""
import re
from pathlib import Path

D = Path(__file__).resolve().parent
G = {'要表達什麼':'progress where-am-i how-much-left preview recap itemshow itemdone done itemdone-process focus look-here opening transition keys footage narration sync music ending subtitles evidence compare'.split(),
     '用在哪種片':'tui screen-recording concept slides tutorial docs explainer promo app cli'.split(),
     '成色':'made learned superseded rejected untested'.split()}
idx={}
DIRS = 'elements motions screens sources sounds themes combinations transitions plans/beats plans/timing checks'.split()
FILES = sorted((f for d in DIRS for f in (D/d).glob('*.md')), key=lambda f: f.stem)
for f in FILES:
    m = re.search(r'\*\*標籤\*\*:(.*)', f.read_text(encoding='utf-8'))
    for t in re.findall(r'#([a-z0-9-]+)', m.group(1)): idx.setdefault(t,[]).append(f.stem)
out=[]; used=set()
def table(tags):
    s='| 標籤 | 有哪些 |\n|---|---|\n'
    for t in tags:
        if t in idx: s+=f'| `#{t}` | '+'、'.join(f'`{x}`' for x in idx[t])+' |\n'; used.add(t)
    return s
for name,tags in G.items(): out.append(f'### {name}\n\n'+table(tags))
out.append('### 長什麼樣、怎麼動\n\n'+table(sorted(t for t in idx if t not in used)))
r=D/'members.md'; head=r.read_text(encoding='utf-8').split('## 標籤索引')[0]
n = len(FILES)
tail = head and r.read_text(encoding='utf-8').split('## 標籤索引')[1]
note = re.search(r'\n現在 \d+ 種(.*)\n', tail)
r.write_text(head + '## 標籤索引\n\n' + '\n'.join(out) + f'\n現在 {n} 種' + (note.group(1) if note else '') + '\n', encoding='utf-8')
print(n, '種;', len(idx), '個標籤')
