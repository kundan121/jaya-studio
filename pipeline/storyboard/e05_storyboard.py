r"""JAY-77: rough storyboard for A-S1-E05 "The Queue" (pilot).

Simple, fast thumbnails: flat-painted locked set-ups drawn to the E05 world scale (shot-list doc, section 3),
with cut-outs of the approved v1.0 sheet views (characters\<lead>\sheets\selected.json). Start pose solid,
end pose ghosted. Props and overlays are drawn as simple shapes. No AI model, no GPU; sources are read only.
These thumbnails are planning frames, NOT keyframes: every production keyframe is made in JAY-79 from the
approved sheets, the canonical prompt rule and the LoRA, and must pass Continuity QA.

usage: D:\studio_media\envs\comfy\python.exe -I e05_storyboard.py <out_dir>
"""
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
CH = r'D:\youtube_channel\characters'
W, H = 360, 640
FONT = r'C:\Windows\Fonts\arial.ttf'
FONTB = r'C:\Windows\Fonts\arialbd.ttf'
f_small = ImageFont.truetype(FONT, 15)
f_lab = ImageFont.truetype(FONTB, 15)
f_cap = ImageFont.truetype(FONT, 16)
f_capb = ImageFont.truetype(FONTB, 19)
f_head = ImageFont.truetype(FONTB, 40)
f_sub = ImageFont.truetype(FONT, 22)

SEL = {lead: json.load(open(os.path.join(CH, lead, 'sheets', 'selected.json'), encoding='utf-8')) for lead in ('hollis', 'mosh')}
USED = {}
_cache = {}


def cut(lead, view, flip=False):
    """Cut-out of an approved sheet view: the plain grey background connected to the border becomes transparent."""
    key = (lead, view, flip)
    if key in _cache:
        return _cache[key]
    fn = SEL[lead][view]
    p = os.path.join(CH, lead, 'sheets', fn)
    USED[f'{lead}:{view}'] = (fn, hashlib.sha256(open(p, 'rb').read()).hexdigest())
    im = Image.open(p).convert('RGB')
    a = np.asarray(im).astype(int)
    mx, mn = a.max(2), a.min(2)
    bgish = ((mx - mn) < 16) & (mx > 150)           # light, unsaturated: background and soft floor shadow
    lab, _ = ndimage.label(bgish)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(border))
    alpha = ndimage.binary_opening(~bg, iterations=2)
    alpha = ndimage.gaussian_filter(alpha.astype(float), 0.8)
    rgba = np.dstack([a.astype(np.uint8), (alpha * 255).astype(np.uint8)])
    out = Image.fromarray(rgba, 'RGBA')
    out = out.crop(out.getbbox())
    if flip:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
    _cache[key] = out
    return out


def put(pan, lead, view, cx, foot, hpx, ghost=False, flip=False, tint=None):
    c = cut(lead, view, flip)
    s = hpx / c.height
    c = c.resize((max(1, int(c.width * s)), int(hpx)), Image.LANCZOS)
    if tint is not None:
        rgb = Image.new('RGB', c.size, tint)
        c = Image.merge('RGBA', (*Image.blend(c.convert('RGB'), rgb, 0.28).split(), c.split()[3]))
    if ghost:
        r, g, b, a = c.split()
        c = Image.merge('RGBA', (r, g, b, a.point(lambda v: int(v * 0.38))))
    pan.alpha_composite(c, (int(cx - c.width / 2), int(foot - c.height)))


def arrow(d, p0, p1, col=(200, 40, 40), w=4):
    d.line([p0, p1], fill=col, width=w)
    v = np.array(p1, float) - np.array(p0, float)
    v /= (np.linalg.norm(v) + 1e-6)
    n = np.array([-v[1], v[0]])
    tip = np.array(p1, float)
    d.polygon([tuple(tip), tuple(tip - 14 * v + 7 * n), tuple(tip - 14 * v - 7 * n)], fill=col)


def label(d, xy, text, col=(200, 40, 40)):
    x, y = xy
    tw = d.textlength(text, font=f_lab)
    d.rectangle([x - 3, y - 2, x + tw + 3, y + 17], fill=(255, 255, 255))
    d.text((x, y), text, fill=col, font=f_lab)


# ---------- props (simple shapes, to scale) ----------
def caddy(d, cx, by, wpx, headset=True, askew=False):
    hp = wpx * 0.6
    d.rounded_rectangle([cx - wpx / 2, by - hp, cx + wpx / 2, by], 5, fill=(150, 146, 136), outline=(90, 88, 80), width=2)
    d.line([cx - wpx * 0.3, by - hp, cx, by - hp * 1.5, cx + wpx * 0.3, by - hp], fill=(90, 88, 80), width=3)
    d.ellipse([cx - wpx * 0.42, by - hp * 1.05, cx - wpx * 0.05, by - hp * 0.7], fill=(236, 228, 210))   # towel roll
    d.rectangle([cx + wpx * 0.08, by - hp * 1.25, cx + wpx * 0.2, by - hp * 0.6], fill=(120, 150, 150))   # bottle
    if headset:
        tilt = wpx * 0.12 if askew else 0
        y = by - hp * 1.35
        d.arc([cx - wpx * 0.35, y - wpx * 0.3 + tilt, cx + wpx * 0.35, y + wpx * 0.3 - tilt], 180, 360, fill=(50, 52, 54), width=4)
        d.ellipse([cx - wpx * 0.42, y - 4 + tilt, cx - wpx * 0.24, y + wpx * 0.16 + tilt], fill=(55, 57, 60))
        d.ellipse([cx + wpx * 0.24, y - 4 - tilt, cx + wpx * 0.42, y + wpx * 0.16 - tilt], fill=(55, 57, 60))


def muffin(d, cx, cy, r, wet=False):
    d.polygon([(cx - r, cy), (cx + r, cy), (cx + r * 0.7, cy + r * 1.1), (cx - r * 0.7, cy + r * 1.1)], fill=(176, 150, 120) if not wet else (140, 118, 95))
    d.ellipse([cx - r * 1.15, cy - r, cx + r * 1.15, cy + r * 0.5], fill=(150, 96, 60) if not wet else (110, 75, 50))
    if wet:
        for k in range(3):
            d.line([cx - r + k * r, cy + r * 1.2, cx - r + k * r, cy + r * 1.7], fill=(120, 160, 190), width=2)


def toothbrush(d, x0, y0, x1, y1):
    d.line([x0, y0, x1, y1], fill=(96, 140, 140), width=4)
    d.ellipse([x1 - 4, y1 - 4, x1 + 4, y1 + 4], fill=(240, 240, 235))


def steam(d, x, y, s=1.0, n=3):
    for k in range(n):
        xx = x + (k - 1) * 12 * s
        d.arc([xx - 8 * s, y - 40 * s, xx + 8 * s, y - 10 * s], 90, 270, fill=(255, 255, 255), width=3)
        d.arc([xx - 8 * s, y - 65 * s, xx + 8 * s, y - 35 * s], 270, 90, fill=(255, 255, 255), width=3)


def judder(d, x, y):
    for k in (-1, 1):
        d.line([x + k * 10, y - 12, x + k * 16, y + 12], fill=(200, 40, 40), width=2)
        d.line([x + k * 18, y - 8, x + k * 24, y + 8], fill=(200, 40, 40), width=2)


# ---------- overlays (composited in the edit; drawn here only to plan their place) ----------
def rule_card(d, strike=False):
    d.rounded_rectangle([10, 10, 92, 92], 8, fill=(245, 240, 228), outline=(60, 60, 60), width=2)
    d.rectangle([66, 24, 84, 80], outline=(60, 60, 60), width=2)                      # door
    for i, x in enumerate((26, 46)):
        d.ellipse([x - 5, 36, x + 5, 46], fill=(60, 60, 60))
        d.line([x, 46, x, 66], fill=(60, 60, 60), width=3)
        d.line([x, 66, x - 5, 80], fill=(60, 60, 60), width=3); d.line([x, 66, x + 5, 80], fill=(60, 60, 60), width=3)
        d.text((x - 4, 16), str(i + 1), fill=(60, 60, 60), font=f_lab)
    if strike:
        d.line([14, 88, 88, 14], fill=(205, 30, 30), width=7)


def gauge(d, level, to=None):
    x0, y0, x1, y1 = 304, 548, 348, 626
    shape = [(326, y0), (x1, 590), (x1 - 4, 610), (326, y1), (x0 + 4, 610), (x0, 590)]
    d.polygon(shape, fill=(235, 235, 235), outline=(60, 60, 60))
    top = y1 - (y1 - y0) * level
    col = (200, 50, 45) if level > 0.05 else (70, 110, 190)
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).polygon(shape, fill=255)
    fill = Image.new('L', (W, H), 0)
    ImageDraw.Draw(fill).rectangle([x0, top, x1, y1], fill=255)
    m = Image.fromarray(np.minimum(np.asarray(mask), np.asarray(fill)))
    d.bitmap((0, 0), m, fill=col)
    d.polygon(shape, outline=(60, 60, 60))
    if to is not None:
        d.text((250, 600), f'-> {to}', fill=(255, 255, 255), font=f_lab, stroke_width=2, stroke_fill=(0, 0, 0))


# ---------- locked set-ups ----------
WALL, FLOOR, DOORC, RUN, RUNB = (214, 200, 178), (150, 112, 80), (176, 156, 128), (128, 84, 68), (176, 146, 104)


def corridor(d, vpx, vpy, hpx_far, half_w, cam_h, ceil_h, u_far=1.0, u_near=4.0):
    """One-point box. hpx_far = pixels per H at the far wall (u=1). half_w, cam_h, ceil_h in H."""
    def P(xh, yh, u):    # xh: H right of axis, yh: H above floor
        s = hpx_far * u
        return (vpx + xh * s, vpy + (cam_h - yh) * s)
    fl = [P(-half_w, 0, u_far), P(half_w, 0, u_far), P(half_w, 0, u_near), P(-half_w, 0, u_near)]
    lw = [P(-half_w, 0, u_far), P(-half_w, ceil_h, u_far), P(-half_w, ceil_h, u_near), P(-half_w, 0, u_near)]
    rw = [P(half_w, 0, u_far), P(half_w, ceil_h, u_far), P(half_w, ceil_h, u_near), P(half_w, 0, u_near)]
    ce = [P(-half_w, ceil_h, u_far), P(half_w, ceil_h, u_far), P(half_w, ceil_h, u_near), P(-half_w, ceil_h, u_near)]
    d.polygon(ce, fill=(232, 224, 206)); d.polygon(lw, fill=(204, 190, 166)); d.polygon(rw, fill=(198, 184, 160))
    d.polygon(fl, fill=FLOOR)
    for k in range(-4, 5):
        x = k * half_w / 4.5
        d.line([P(x, 0, u_far), P(x, 0, u_near)], fill=(130, 96, 68), width=1)
    d.rectangle([P(-half_w, ceil_h, u_far), P(half_w, 0, u_far)], fill=WALL)
    return P


def side_door(d, P, side, u0, u1, col=DOORC):
    x = -0.5 if side == 'L' else 0.5
    d.polygon([P(x, 0, u0), P(x, 1.25, u0), P(x, 1.25, u1), P(x, 0, u1)], fill=col, outline=(110, 95, 75))


def hall_wide(d, door='closed', runner='straight'):
    P = corridor(d, 180, 300, 120, 0.5, 0.85, 1.55)
    # bathroom door on the far wall
    x0, y0 = P(-0.275, 1.25, 1.0); x1, y1 = P(0.275, 0, 1.0)
    d.rectangle([x0 - 4, y0 - 4, x1 + 4, y1], fill=(240, 236, 226))
    if door == 'closed':
        d.rectangle([x0, y0, x1, y1], fill=DOORC, outline=(110, 95, 75))
    else:
        d.rectangle([x0, y0, x1, y1], fill=(196, 214, 210))                       # bright bathroom tile beyond
        if door == 'cracked':
            d.rectangle([x0 + 18, y0, x1, y1], fill=DOORC, outline=(110, 95, 75))
    side_door(d, P, 'L', 1.15, 1.5)        # Hollis's bedroom (left)
    side_door(d, P, 'R', 1.15, 1.5)        # Mosh's bedroom (right)
    label(d, (P(-0.5, 1.3, 1.3)[0] - 4, P(-0.5, 1.3, 1.3)[1] - 18), 'H room', (40, 90, 50))
    label(d, (P(0.5, 1.3, 1.3)[0] - 50, P(0.5, 1.3, 1.3)[1] - 18), 'M room', (150, 110, 20))
    # hall runner 0.45H wide from u 1.05 to 3
    rn = [P(-0.225, 0, 1.05), P(0.225, 0, 1.05), P(0.225, 0, 3.0), P(-0.225, 0, 3.0)]
    if runner == 'straight':
        d.polygon(rn, fill=RUN, outline=RUNB)
    else:
        d.polygon([P(-0.225, 0, 1.05), P(0.225, 0, 1.05), P(0.30, 0, 1.6), P(-0.05, 0, 1.9), P(0.35, 0, 3.0), P(-0.1, 0, 3.0), P(-0.3, 0, 1.8)], fill=RUN, outline=RUNB)
        d.polygon([P(-0.05, 0, 1.9), P(0.0, 0.05, 1.5), P(0.30, 0, 1.6)], fill=(98, 64, 52))
    return P


def two_shot(d, door_closed=False):
    """HALL bathroom-door two-shot: camera inside the bathroom looking out (reverse of hall wide: Hollis's room on the RIGHT)."""
    d.rectangle([0, 0, W, H], fill=(186, 202, 198))                     # bathroom wall tile (foreground)
    for y in range(0, H, 46):
        d.line([0, y, W, y], fill=(170, 186, 182))
    k = 520                                                            # px per H at the doorway plane
    ox0, ox1, oy0 = 180 - 0.275 * k, 180 + 0.275 * k, 700 - 1.25 * k
    d.rectangle([ox0 - 14, oy0 - 14, ox1 + 14, H], fill=(236, 230, 218))   # casing
    d.rectangle([ox0, oy0, ox1, H], fill=(246, 236, 214))
    # hall beyond, bright
    sub = Image.new('RGB', (int(ox1 - ox0), int(H - oy0)), (246, 236, 214))
    sd = ImageDraw.Draw(sub)
    vpx, vpy = sub.width / 2, 310 - oy0
    s = 70
    sd.polygon([(vpx - 0.5 * s, vpy + 0.75 * s), (vpx + 0.5 * s, vpy + 0.75 * s), (sub.width + 400, sub.height + 400), (-400, sub.height + 400)], fill=(170, 128, 92))
    sd.rectangle([vpx - 0.5 * s, vpy - 0.8 * s, vpx + 0.5 * s, vpy + 0.75 * s], fill=(222, 210, 186))
    sd.rectangle([vpx - 0.2 * s, vpy - 0.4 * s, vpx + 0.2 * s, vpy + 0.75 * s], fill=(250, 244, 230))   # LIV doorway, far
    sd.polygon([(vpx - 0.1 * s, vpy + 0.75 * s), (vpx + 0.1 * s, vpy + 0.75 * s), (vpx + 0.5 * s * 3, sub.height + 50), (vpx - 0.5 * s * 3, sub.height + 50)], fill=RUN)
    sd.polygon([(0, 30), (30, 60), (30, sub.height - 40), (0, sub.height)], fill=DOORC)                  # Mosh's door (left)
    sd.polygon([(sub.width, 30), (sub.width - 30, 60), (sub.width - 30, sub.height - 40), (sub.width, sub.height)], fill=DOORC)
    d._image.paste(sub, (int(ox0), int(oy0)))
    if door_closed:
        d.rectangle([ox0, oy0, ox1, H], fill=(206, 190, 160), outline=(110, 95, 75), width=2)
        d.ellipse([ox0 + 18, 700 - 0.58 * k - 8, ox0 + 34, 700 - 0.58 * k + 8], fill=(150, 140, 120))
    label(d, (ox1 - 58, oy0 + 6), 'H room', (40, 90, 50)); label(d, (ox0 + 4, oy0 + 6), 'M room', (150, 110, 20))
    return k


def bath_mirror(d, door='open', dial='off', shower=False, steam_amt=0):
    """BATH-MIRROR: camera where the mirror is. Door back-left; shower corner, exposed pipe and dial on the right wall. No toilet in frame."""
    k = 230
    vpx, vpy = 180, 330
    def P(xh, yh, u):
        s = k * u
        return (vpx + xh * s, vpy + (0.8 - yh) * s)
    hw = 0.65
    d.polygon([P(-hw, 1.55, 1), P(hw, 1.55, 1), P(hw, 1.55, 3), P(-hw, 1.55, 3)], fill=(230, 232, 226))
    d.polygon([P(-hw, 0, 1), P(-hw, 1.55, 1), P(-hw, 1.55, 3), P(-hw, 0, 3)], fill=(176, 194, 190))
    d.polygon([P(hw, 0, 1), P(hw, 1.55, 1), P(hw, 1.55, 3), P(hw, 0, 3)], fill=(170, 188, 184))
    d.polygon([P(-hw, 0, 1), P(hw, 0, 1), P(hw, 0, 3), P(-hw, 0, 3)], fill=(156, 150, 140))
    d.rectangle([P(-hw, 1.55, 1), P(hw, 0, 1)], fill=(190, 206, 202))
    for y in np.arange(0.2, 1.55, 0.2):
        d.line([P(-hw, y, 1), P(hw, y, 1)], fill=(172, 188, 184))
    # door back-left
    dx0, dy0 = P(-0.6, 1.25, 1); dx1, dy1 = P(-0.05, 0.0, 1)
    if door == 'open':
        d.rectangle([dx0, dy0, dx1, dy1], fill=(240, 228, 204))
        d.polygon([(dx0, dy0), (dx0 - 30, dy0 - 20), (dx0 - 30, dy1 + 40), (dx0, dy1)], fill=DOORC)
    else:
        d.rectangle([dx0, dy0, dx1, dy1 - 9], fill=DOORC, outline=(110, 95, 75))
        d.rectangle([dx0, dy1 - 9, dx1, dy1], fill=(250, 236, 200))                 # the 0.04H gap, hall light
    # shower corner back-right: tray, curtain bunched open, hand shower on bracket
    d.rectangle([P(0.15, 0.06, 1), P(0.65, 0, 1)], fill=(236, 236, 230))
    d.rectangle([P(0.1, 1.45, 1)[0] - 4, P(0.1, 1.45, 1)[1], P(0.1, 1.45, 1)[0] + 14, P(0.1, 0.1, 1)[1]], fill=(214, 206, 180))
    hx, hy = P(0.45, 1.05, 1)
    d.ellipse([hx - 10, hy - 6, hx + 10, hy + 6], fill=(170, 170, 168))
    # exposed pipe up the right wall with its joint, and the dial
    px, py0 = P(hw, 0.0, 1.35); _, py1 = P(hw, 1.1, 1.35)
    d.line([px - 6, py0, px - 6, py1], fill=(150, 120, 90), width=7)
    jx, jy = P(hw, 0.85, 1.35)
    d.ellipse([jx - 13, jy - 7, jx + 1, jy + 7], fill=(120, 96, 70))
    dx, dyy = P(hw, 0.62, 1.15)
    dxx = dx - 16
    d.ellipse([dxx - 15, dyy - 15, dxx + 15, dyy + 15], fill=(240, 240, 236), outline=(80, 80, 80), width=2)
    d.pieslice([dxx - 13, dyy - 13, dxx + 13, dyy + 13], -90, 60, fill=(200, 70, 60))       # red wedge to the end stop
    d.ellipse([dxx - 17, dyy + 2, dxx - 11, dyy + 8], fill=(70, 110, 190))                    # blue dot
    ang = {'off': -150, 'red': -45, 'stop': 60}[dial]
    a = np.radians(ang)
    d.line([dxx, dyy, dxx + 13 * np.cos(a), dyy + 13 * np.sin(a)], fill=(30, 30, 30), width=3)
    if shower:
        for i in range(6):
            d.line([hx - 8 + i * 3, hy + 6, hx - 30 + i * 6, hy + 120], fill=(200, 220, 235), width=1)
    if steam_amt:
        steam(d, hx, hy - 10, 1.2, 2 + steam_amt)
    # shelf below the mirror (foreground) with the caddy row space
    d.rectangle([0, 586, W, 640], fill=(222, 214, 198)); d.line([0, 586, W, 586], fill=(150, 140, 120), width=3)
    return P, (dxx, dyy), (jx, jy), (hx, hy)


def door_gap(d, runner='straight', cracked=False):
    """HALL door-gap low angle: camera on the hall floor facing the bathroom door; runner in the foreground."""
    d.rectangle([0, 0, W, H], fill=(206, 192, 170))
    vpx, vpy = 180, 600
    d.polygon([(0, 600), (W, 600), (W, H), (0, H)], fill=FLOOR)
    for k in range(-8, 9):
        d.line([vpx + k * 22, 600, vpx + k * 140, H], fill=(130, 96, 68), width=1)
    k = 400
    x0, x1, yb = 180 - 0.275 * k, 180 + 0.275 * k, 600 - 0.04 * k
    d.rectangle([x0 - 12, 600 - 1.25 * k - 12, x1 + 12, 600], fill=(236, 230, 218))
    d.rectangle([x0, 600 - 1.25 * k, x1, yb], fill=DOORC, outline=(110, 95, 75), width=2)
    d.rectangle([x0, yb, x1, 600], fill=(255, 246, 214))                             # light from the bathroom under the door
    if cracked:
        d.rectangle([x1 - 20, 600 - 1.25 * k, x1, yb], fill=(255, 246, 214))
    if runner == 'straight':
        d.polygon([(150, 604), (210, 604), (290, H), (70, H)], fill=RUN, outline=RUNB)
    else:
        d.polygon([(150, 604), (210, 604), (250, 615), (190, 618), (330, H), (90, H), (130, 622), (120, 610)], fill=RUN, outline=RUNB)
        d.polygon([(130, 622), (190, 604), (250, 615), (190, 618)], fill=(98, 64, 52))
    return k


def kit_sink(d, lever='cold'):
    """KIT sink set-up (left-wall counter run beside the fridge, inside the E01 KIT floor plan)."""
    k = 471                                                                         # px per H at the counter
    d.rectangle([0, 0, W, H], fill=(205, 195, 170))
    for y in range(150, 381, 40):
        d.line([80, y, W, y], fill=(190, 180, 156))
    ct = 640 - 0.55 * k
    d.rectangle([80, ct, W, ct + 22], fill=(120, 110, 100))
    d.rectangle([80, ct + 22, W, 640], fill=(92, 84, 76))                            # open under-sink space
    d.ellipse([140, ct - 6, 270, ct + 14], fill=(160, 164, 166), outline=(110, 112, 114))
    d.line([205, ct + 22, 205, ct + 90], fill=(150, 120, 90), width=8)               # exposed trap and hot pipe
    d.arc([185, ct + 70, 225, ct + 110], 0, 180, fill=(150, 120, 90), width=8)
    d.line([240, ct + 22, 240, 640], fill=(160, 110, 90), width=8)
    d.ellipse([232, ct + 120, 248, ct + 136], fill=(120, 96, 70))                    # joint
    d.line([205, ct - 4, 205, ct - 60], fill=(150, 150, 150), width=7)
    a = np.radians(-60 if lever == 'cold' else -150)
    d.line([205, ct - 60, 205 + 34 * np.cos(a), ct - 60 + 34 * np.sin(a)], fill=(120, 120, 120), width=5)
    d.ellipse([196, ct - 70, 214, ct - 52], fill=(120, 120, 120))
    # fridge edge with the renewal form (pictograms only)
    d.rectangle([0, 40, 80, 640], fill=(226, 222, 212), outline=(170, 166, 156), width=2)
    d.rectangle([14, 200, 72, 280], fill=(250, 250, 244), outline=(120, 120, 120))
    for y in (214, 226, 238):
        d.line([20, y, 66, y], fill=(170, 170, 170), width=2)
    d.line([20, 266, 62, 266], fill=(60, 60, 60), width=2)                           # empty signature line
    return ct


def fridge_insert(d):
    d.rectangle([0, 0, W, H], fill=(226, 222, 212))
    d.rectangle([40, 120, 320, 470], fill=(248, 248, 244), outline=(90, 90, 90), width=3)
    cols = [(80, 'cat'), (180, 'racc'), (280, 'house')]
    for x, kind in cols:
        d.ellipse([x - 22, 140, x + 22, 184], outline=(60, 60, 60), width=3)
        if kind == 'house':
            d.polygon([(x - 22, 196), (x, 176), (x + 22, 196)], outline=(60, 60, 60))
        d.line([x - 40, 200, x + 40, 200], fill=(150, 150, 150), width=2)
    d.text((70, 145), '^ ^', fill=(60, 60, 60), font=f_lab)
    d.rectangle([168, 156, 192, 166], fill=(60, 60, 60))
    for x, n in ((80, 1), (180, 1), (280, 2)):
        for i in range(n):
            d.line([x - 20 + i * 12, 230, x - 20 + i * 12, 290], fill=(40, 40, 40), width=5)
    d.rectangle([60, 500, 300, 620], fill=(250, 250, 244), outline=(120, 120, 120))  # renewal form beside
    d.line([90, 590, 270, 590], fill=(60, 60, 60), width=2)


# ---------- shots ----------
def S01(p, d):
    k = two_shot(d)
    put(p, 'mosh', 'turn_front', 135, 700, 0.70 * k)
    put(p, 'hollis', 'pose_11_celebrating', 242, 700, 1.08 * k)
    caddy(d, 250, 120, 0.20 * k)
    muffin(d, 92, 470, 0.028 * k); toothbrush(d, 175, 520, 182, 470)
    rule_card(d)
    label(d, (12, 600), 'wedge: H right, M left at her hip')


def S02(p, d):
    P = hall_wide(d, 'open')
    fx, fy = P(-0.1, 0, 1.0); mx, my = P(0.12, 0, 1.0)
    put(p, 'hollis', 'turn_back', fx, fy, 120, flip=True)
    put(p, 'mosh', 'turn_back', mx, my, 84)
    gx, gy = P(0.15, 0, 1.6)
    put(p, 'mosh', 'pose_02_falling', gx, gy, 0.7 * 120 * 1.6, ghost=True)
    arrow(d, (mx, my - 40), (gx, gy - 60))
    arrow(d, (fx, fy - 70), (fx, fy - 120), col=(40, 90, 50))
    label(d, (12, 600), 'POP: H into bath, M springs back')


def S03(p, d):
    P, dial, joint, head = bath_mirror(d, 'open', 'red', shower=True, steam_amt=1)
    put(p, 'hollis', 'turn_front', 170, 600, 330)
    put(p, 'hollis', 'turn_34', 262, 600, 330, ghost=True, flip=True)
    judder(d, *joint); arrow(d, (210, 330), (dial[0] - 18, dial[1]))
    label(d, (12, 96), '1 finger -> knob onto red dot')
    gauge(d, 1.0)


def S04(p, d):
    bath_mirror(d, 'closed', 'red', shower=True, steam_amt=1)
    put(p, 'hollis', 'pose_08_carrying', 180, 600, 335)
    for i, x in enumerate((40, 80, 120, 160, 200)):
        d.rectangle([x, 586 - 12 - i * 8, x + 22, 586], fill=(120, 150, 150))
    caddy(d, 250, 586, 50, headset=True)
    muffin(d, 320, 568, 13)
    label(d, (12, 96), '2 fingers: row by height; door swings shut')
    gauge(d, 1.0)


def S05(p, d):
    k = door_gap(d, 'straight')
    put(p, 'mosh', 'pose_10_lying', 120, 640, 70, tint=(150, 140, 120))
    put(p, 'mosh', 'pose_10_lying', 200, 600, 40, ghost=True)
    toothbrush(d, 214, 598, 214, 576)
    arrow(d, (160, 620), (200, 600))
    label(d, (12, 20), 'POSE  flattened (variant sheet needed)')
    label(d, (12, 40), 'toothbrush jams under door edge: tok')


def S06(p, d):
    bath_mirror(d, 'closed', 'red', shower=True, steam_amt=1)
    put(p, 'hollis', 'turn_34', 200, 600, 330)
    toothbrush(d, 70, 514, 70, 500)
    arrow(d, (150, 380), (80, 495), col=(200, 40, 40))
    label(d, (12, 96), 'bristles wiggle, stop, withdraw')
    gauge(d, 0.75)


def S07(p, d):
    P = hall_wide(d, 'cracked')
    hx, hy = P(0.1, 0, 1.0); mx, my = P(-0.1, 0, 1.15)
    put(p, 'hollis', 'turn_34', hx, hy, 120)
    put(p, 'mosh', 'turn_back', mx, my, 0.7 * 120 * 1.15)
    gx, gy = P(-0.05, 0, 2.6)
    put(p, 'mosh', 'pose_00_running', gx, gy, 0.7 * 120 * 2.6, ghost=True, flip=True)
    muffin(d, 250, 360, 9)
    arrow(d, (hx, hy - 90), (300, 300)); arrow(d, (mx, my - 30), (gx, gy - 140))
    label(d, (12, 20), 'POSE  lob past him, toward LIV/KIT')


def S08(p, d):
    ct = kit_sink(d)
    put(p, 'mosh', 'turn_34', 300, 640, 0.70 * 471, flip=True)
    muffin(d, 200, ct - 20, 13, wet=True)
    steam(d, 205, ct - 70, 1.0, 3); judder(d, 240, ct + 128)
    label(d, (90, 20), 'muffin knocks lever to HOT')
    label(d, (90, 40), 'pipe knock x2 under the sink')
    gauge(d, 0.75, to='1/3')


def S09(p, d):
    bath_mirror(d, 'closed', 'red', shower=True, steam_amt=0)
    put(p, 'hollis', 'turn_34', 240, 600, 330, flip=True)
    label(d, (12, 96), '3 fingers: paw test, lukewarm, frown')
    gauge(d, 0.33)


def S10(p, d):
    P = hall_wide(d, 'closed', 'rucked')
    sx, sy = P(0.0, 0, 2.6); ex, ey = P(0.05, 0, 1.6)
    put(p, 'mosh', 'pose_00_running', sx, sy, 0.7 * 120 * 2.6, flip=False)
    put(p, 'mosh', 'pose_03_slipping', ex, ey, 0.7 * 120 * 1.7, ghost=True)
    arrow(d, (sx, sy - 120), (ex, ey - 60))
    label(d, (12, 20), 'POSE  skid: fold points at the door')


def S11(p, d):
    door_gap(d, 'rucked', cracked=True)
    put(p, 'hollis', 'pose_04_sneaking', 250, 600, 400 * 0.9)
    d.line([300, 520, 330, 470], fill=(76, 63, 50), width=8)       # tail tip in frame, flicks x2
    label(d, (230, 440), 'flick x2')
    label(d, (12, 20), 'POSE  sees fold; tail x2; squares runner')


def S12(p, d):
    k = two_shot(d)
    put(p, 'hollis', 'pose_09_sitting', 262, 700 - 0.22 * k, 0.55 * k * 0.75, tint=(255, 240, 210))
    put(p, 'mosh', 'pose_04_sneaking', 95, 700, 0.70 * k * 1.15)
    d.polygon([(320, 0), (360, 0), (360, 640), (320, 640)], fill=(206, 190, 160))  # door leaf starting to close
    arrow(d, (340, 320), (250, 320))
    label(d, (12, 20), 'POSE  M slips past to lens; door shuts')
    label(d, (12, 40), 'H realises (>=1 s); lock click + clank')
    label(d, (180, 560), 'H kneels (sitting view = stand-in)', (40, 90, 50))


def S13(p, d):
    P, dial, joint, head = bath_mirror(d, 'closed', 'stop', shower=True, steam_amt=3)
    put(p, 'mosh', 'turn_34', 250, 600, 0.70 * 330 * 1.05, flip=True)
    put(p, 'mosh', 'pose_11_celebrating', 270, 600, 0.70 * 330 * 1.25, ghost=True)
    muffin(d, 300, 300, 12, wet=True)
    judder(d, *joint); judder(d, joint[0], joint[1] + 40)
    label(d, (12, 96), 'crank past red to END STOP; DUNK; hard cut')
    gauge(d, 0.33, to='empty')


def S14(p, d):
    bath_mirror(d, 'closed', 'stop', shower=False)
    put(p, 'mosh', 'pose_06_shrugging', 180, 600, 0.70 * 330 * 1.05, tint=(110, 130, 160))
    muffin(d, 250, 400, 12, wet=True)
    for x in (130, 160, 210, 240):
        d.line([x, 420, x, 440], fill=(150, 190, 220), width=3)
    rule_card(d, strike=True)
    label(d, (12, 110), 'soaked (variant sheet needed)')
    label(d, (12, 130), 'chatter; shrug; eats muffin in one bite')


def S15(p, d):
    fridge_insert(d)
    d.ellipse([215, 300, 265, 350], fill=(60, 48, 42))
    d.line([225, 320, 206, 262], fill=(40, 40, 40), width=6)
    d.line([204, 230, 204, 290], fill=(40, 40, 40), width=5)
    d.ellipse([150, 320, 176, 346], outline=(120, 160, 190), width=3)      # damp paw print
    label(d, (12, 20), 'scritch: M column 1 -> 2; damp print')


def S16(p, d):
    P = hall_wide(d, 'open')
    mx, my = P(0.0, 0, 1.15); hx, hy = P(-0.15, 0, 1.4)
    put(p, 'mosh', 'pose_08_carrying', mx, my, 0.7 * 120 * 1.15)
    put(p, 'hollis', 'turn_34', hx, hy, 120 * 1.4)
    put(p, 'hollis', 'pose_08_carrying', hx + 10, hy, 120 * 1.4, ghost=True)
    caddy(d, mx, my - 30, 30, askew=True)
    label(d, (12, 20), 'POSE  gift at arm\'s length; she snatches')


def S17(p, d):
    P = hall_wide(d, 'open')
    hx, hy = P(-0.3, 0, 1.3); mx, my = P(0.3, 0, 1.3)
    put(p, 'hollis', 'turn_side', hx, hy, 120 * 1.3)
    put(p, 'mosh', 'turn_side', mx, my, 0.7 * 120 * 1.3, flip=True)
    caddy(d, hx, hy - 160, 32)
    muffin(d, mx - 12, my - 50, 6)
    arrow(d, (hx, hy - 60), (hx - 30, hy - 60), col=(40, 90, 50)); arrow(d, (mx, my - 40), (mx + 30, my - 40), col=(150, 110, 20))
    label(d, (12, 20), 'POSE  fresh muffin; both back to own doors')


def S18(p, d):
    k = two_shot(d)
    put(p, 'mosh', 'pose_00_running', 60, 700, 0.70 * k, ghost=True)
    put(p, 'hollis', 'pose_00_running', 320, 700, 1.0 * k, ghost=True, flip=True)
    put(p, 'mosh', 'turn_front', 135, 700, 0.70 * k)
    put(p, 'hollis', 'pose_11_celebrating', 242, 700, 1.08 * k)
    caddy(d, 250, 120, 0.20 * k)
    label(d, (12, 600), 'END = K01 (frame 1). Thud on last frame')


SHOTS = [
    ('01', '0:00-0:02', 2, 'HALL two-shot (in bath, looking out)', '', 'Wedged in the doorframe. Caddy high, headset on top; muffin under his arm, toothbrush in fist.', 'frame creak; clash motifs start', 'rule card #5 (<=1 s)', S01),
    ('02', '0:02-0:05', 3, 'HALL wide', 'POSE', 'Belly in, cork-pop. H shoots into bath, M springs back; muffin tumbles into caddy.', 'cork POP; muffin pluff; stinger', '-', S02),
    ('03', '0:05-0:09', 4, 'BATH-MIRROR', '', 'One finger. Knob precisely onto the red dot. Pipe judders + puff. Shower on.', 'PIPE KNOCK x1; shower hiss', 'gauge full red', S03),
    ('04', '0:09-0:12', 3, 'BATH-MIRROR', '', 'Two fingers. Caddy row graded by height, headset, muffin last. Nod. Door shuts.', 'clinks; door click', 'gauge full', S04),
    ('05', '0:12-0:16', 4, 'HALL door-gap low', 'POSE', 'Flattened M slides under the door humming; toothbrush jams. Stuck.', 'M04 hum; belly squeak; tok', '-', S05),
    ('06', '0:16-0:20', 4, 'BATH-MIRROR', '', 'H sees bristles wiggle under the door; they stop and withdraw.', 'M04 cut mid-note; scrape', 'gauge 3/4', S06),
    ('07', '0:20-0:25', 5, 'HALL wide', 'POSE', 'H cracks door, lobs muffin past M toward LIV/KIT; he spins and chases.', 'door creak; whoosh; scamper', '-', S07),
    ('08', '0:25-0:29', 4, 'KIT sink', '', 'Muffin knocks lever to hot; steam; under-sink pipe judders. M scoops it out.', 'splash; PIPE KNOCK x2', 'gauge 3/4 -> 1/3', S08),
    ('09', '0:29-0:33', 4, 'BATH-MIRROR', '', 'Three fingers. Paw test: lukewarm. Frowns at the knob. Thin steam.', 'weak hiss; gurgle', 'gauge 1/3', S09),
    ('10', '0:33-0:37', 4, 'HALL wide', 'POSE', 'M sprints back with sodden muffin, skids; runner rucks, point aims at door.', 'runner shhff; skid squeal', '-', S10),
    ('11', '0:37-0:41', 4, 'HALL door-gap low', 'POSE', 'H eye at the gap; tail tip flicks x2; steps out and squares the runner.', 'H06 swish x2; smoothing; H02 hm!', '-', S11),
    ('12', '0:41-0:44', 3, 'HALL two-shot', 'POSE', 'M slips past to the lens; H kneels on runner, realises; door shuts on her.', 'door; lock click; RAD CLANK x1', '-', S12),
    ('13', '0:44-0:47', 3, 'BATH-MIRROR', '', 'M cranks past red to the end stop; pipe DUNK, steam jet; head under. Hard cut.', 'crank squeak; PIPE DUNK; music cut', 'gauge 1/3 -> empty blue', S13),
    ('14', '0:47-0:51', 4, 'BATH-MIRROR', '', 'Soaked, chattering. Looks at muffin, shrugs, eats it in one bite.', 'chatter; drip; M02 crunch', 'red strike #5', S14),
    ('15', '0:51-0:52', 1, 'KIT-FRIDGE insert', '', 'Paw scritches one tally in the Mosh column; damp paw print.', 'marker scritch', 'tally numerals 1-2-2', S15),
    ('16', '0:52-0:54', 2, 'HALL wide', 'POSE', 'M (dry) brings her caddy, repacked, headset askew; she snatches it.', 'bottle rattle; headset click', '-', S16),
    ('17', '0:54-0:56', 2, 'HALL wide', 'POSE', 'Fresh muffin from his pocket, toothbrush in fist; both back to own doors.', 'pocket rustle; 2 floor creaks', '-', S17),
    ('18', '0:56-0:58', 2, 'HALL two-shot', '', 'Both charge in and hit the doorframe on the last frame = frame 1.', 'thud on last frame; clash chord', '-', S18),
]


def wrap(d, text, font, width):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) <= width:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def main():
    TW, TH, CAP, G = W, H, 200, 16
    cols, rows = 6, 3
    sheet = Image.new('RGB', (cols * (TW + G) + G, 130 + rows * (TH + CAP + G) + 50), (250, 248, 242))
    sd = ImageDraw.Draw(sheet)
    sd.text((G, 18), 'A-S1-E05 "The Queue": rough storyboard (JAY-77)', fill=(30, 30, 30), font=f_head)
    sd.text((G, 72), 'Planning thumbnails only: cut-outs of the approved v1.0 sheet views on flat sets drawn to the E05 world scale. '
            'Solid = start pose, ghost = end pose, red arrows = action. Not keyframes.', fill=(60, 60, 60), font=f_sub)
    for i, (sid, tc, dur, setup, pose, act, snd, ovl, fn) in enumerate(SHOTS):
        pan = Image.new('RGBA', (W, H), (255, 255, 255, 255))
        d = ImageDraw.Draw(pan)
        fn(pan, d)
        pan = pan.convert('RGB')
        pan.save(os.path.join(OUT, f'e05_sb_{sid}.png'))
        x = G + (i % cols) * (TW + G); y = 130 + (i // cols) * (TH + CAP + G)
        sheet.paste(pan, (x, y))
        sd.rectangle([x, y, x + TW - 1, y + TH - 1], outline=(40, 40, 40), width=2)
        cy = y + TH + 6
        sd.text((x, cy), f'S{sid}  {tc}  {dur}s  {pose}', fill=(160, 30, 30) if pose else (30, 30, 30), font=f_capb)
        cy += 24
        sd.text((x, cy), setup, fill=(40, 70, 110), font=f_lab); cy += 20
        for ln in wrap(sd, act, f_cap, TW)[:4]:
            sd.text((x, cy), ln, fill=(30, 30, 30), font=f_cap); cy += 19
        for ln in wrap(sd, 'Sound: ' + snd, f_small, TW)[:2]:
            sd.text((x, cy), ln, fill=(90, 60, 20), font=f_small); cy += 17
        sd.text((x, cy), 'Overlay: ' + ovl, fill=(90, 90, 90), font=f_small)
    sd.text((G, sheet.height - 40), 'Screen direction: hall wide looks from the LIV end to the bathroom door; Hollis\'s room LEFT, Mosh\'s RIGHT. '
            'The two-shot is the reverse (from inside the bathroom): Hollis RIGHT, Mosh LEFT.', fill=(60, 60, 60), font=f_sub)
    sheet.save(os.path.join(OUT, 'e05_storyboard_sheet.png'))
    sheet.save(os.path.join(OUT, 'e05_storyboard_sheet.jpg'), quality=88)
    json.dump({'sources': USED}, open(os.path.join(OUT, 'sources.json'), 'w', encoding='utf-8'), indent=1)
    print('ok', sheet.size, len(USED), 'source views')


if __name__ == '__main__':
    main()
