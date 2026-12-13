r"""Gridded view of an image, to read landmark pixel coordinates by eye (JAY-16 proportions).
    D:\studio_media\envs\comfy\python.exe -I grid_view.py <image.png> <out.jpg> [--crop l,t,r,b] [--step 50] [--zoom 1.0]

Draws a thin grid every --step ORIGINAL pixels and labels the lines with ORIGINAL pixel coordinates, so coordinates read
from a zoomed crop are still coordinates of the source image. Writes a JPEG; never modifies the input.
"""
import argparse

from PIL import Image, ImageDraw, ImageFont


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("out")
    ap.add_argument("--crop", default=None, help="l,t,r,b in original pixels")
    ap.add_argument("--step", type=int, default=50)
    ap.add_argument("--zoom", type=float, default=1.0)
    a = ap.parse_args()
    im = Image.open(a.image).convert("RGB")
    l, t, r, b = (int(v) for v in a.crop.split(",")) if a.crop else (0, 0, im.width, im.height)
    c = im.crop((l, t, r, b))
    z = a.zoom
    c = c.resize((int(c.width * z), int(c.height * z)), Image.LANCZOS)
    d = ImageDraw.Draw(c, "RGBA")
    f = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 17)
    s = a.step
    x0 = (l // s) * s
    while x0 <= r:
        if x0 >= l:
            x = (x0 - l) * z
            major = x0 % (s * 2) == 0
            d.line((x, 0, x, c.height), fill=(0, 110, 255, 120 if major else 60), width=1)
            d.text((x + 2, 2), str(x0), font=f, fill=(0, 70, 200, 255))
        x0 += s
    y0 = (t // s) * s
    while y0 <= b:
        if y0 >= t:
            y = (y0 - t) * z
            major = y0 % (s * 2) == 0
            d.line((0, y, c.width, y), fill=(255, 60, 0, 120 if major else 60), width=1)
            d.text((2, y + 1), str(y0), font=f, fill=(200, 40, 0, 255))
        y0 += s
    c.save(a.out, quality=90)
    print(a.out, c.size)


if __name__ == "__main__":
    main()
