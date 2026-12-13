import json, sys
from PIL import Image, ImageDraw, ImageFont
# usage: cmpviews.py <who> <out> <view:id,id> [<view:id,id> ...]   (tiles in the order given)
who = sys.argv[1]; out = sys.argv[2]; specs = sys.argv[3:]
S = rf"D:\youtube_channel\characters\{who}"
c = json.load(open(rf"{S}\review\candidates.json", encoding="utf-8"))
f = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 26)
W, H = 500, 700
tiles = []
for sp in specs:
    v, ids = sp.split(":")
    for i in ids.split(","):
        im = Image.open(rf"{S}\sheets\{c[v][i]}").convert("RGB"); im.thumbnail((W, H - 40))
        t = Image.new("RGB", (W, H), "white"); t.paste(im, ((W - im.width) // 2, 0)); ImageDraw.Draw(t).text((8, H - 36), f"{v.replace('pose_','').replace('expr_','')} {i}", font=f, fill=(20, 20, 20)); tiles.append(t)
cols = min(4, len(tiles)); rows = (len(tiles) + cols - 1) // cols
cv = Image.new("RGB", (cols * (W + 6), rows * (H + 6)), "white")
for k, t in enumerate(tiles): cv.paste(t, ((k % cols) * (W + 6), (k // cols) * (H + 6)))
cv.save(out, quality=88); print(out, cv.size)
