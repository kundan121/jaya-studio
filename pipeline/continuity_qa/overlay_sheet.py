r"""Paste overlay images side by side at a fixed height. usage: python.exe -I overlay_sheet.py out.png h img1 img2 ..."""
import sys
from PIL import Image

out, h, fs = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
ims = [Image.open(f).convert("RGB") for f in fs]
ims = [i.resize((max(1, int(i.width * h / i.height)), h)) for i in ims]
s = Image.new("RGB", (sum(i.width for i in ims), h))
x = 0
for i in ims:
    s.paste(i, (x, 0)); x += i.width
s.save(out)
print(out, s.size)
