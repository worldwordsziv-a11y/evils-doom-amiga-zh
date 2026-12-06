from pathlib import Path
import json, sys
sys.path.insert(0, str(Path('work').resolve()))
from build_intro import SCENES,ROOT,CONTROLS,FONT_WIDTH
from bitmap_standard import animation_glyph, preserve_interlaced_strokes
raw=json.loads((ROOT/'intro.zh.json').read_text(encoding='utf-8-sig'))
boxes={}
for key, anchor, first_row in SCENES:
    y=first_row-35
    rectangles=[]
    for line in raw[key]:
        y += 35
        width = sum(6 if c == ' ' else FONT_WIDTH if c not in CONTROLS else 0 for c in line)
        x=max(0,anchor-width//2)
        for c in line:
            if c=='$': y+=4
            elif c==' ': x+=6
            elif c not in CONTROLS:
                left,top,right,bottom=preserve_interlaced_strokes(animation_glyph(c)).getbbox()
                rectangles.append((x+left,y+top,x+right-1,y+bottom-1))
                x+=FONT_WIDTH
    box=[min(r[0] for r in rectangles),min(r[1] for r in rectangles),max(r[2] for r in rectangles),max(r[3] for r in rectangles)]
    print(key, box)
    assert 0<=box[0]<=box[2]<640 and 0<=box[1]<=box[3]<504
    boxes[key]={'anchor_x':anchor,'start_y':first_row,'ink_bounds':box}
(ROOT/'intro-ink.json').write_text(json.dumps(boxes,indent=2),encoding='utf8')
