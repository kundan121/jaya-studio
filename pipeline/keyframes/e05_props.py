r"""JAY-79: E05 prop sheets (shot list JAY-77 rev 1, section 3.3 sizes and looks, section 6 prop sheets).
Qwen-Image-2512 fp8, 50 steps, CFG 4 (model_lineup.json images_prompt_only: props only, never a lead), plain light-grey
background, two or three views per sheet, no text or labels. 1664x928 landscape. Picked by the Art Director and locked like the
plates (asset_register.csv, D:\studio_media\sets\props\). Takes logged by take.py (tag jay79_props).
usage: python.exe -I e05_props.py [--props PR-CADDY,...] [--seeds 2] [--seed-offset 0] [--dry]
"""
import argparse, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e05_plates import wf, TAKE, PY  # same Qwen-Image-2512 graph as the plates

WF_DIR = r'D:\studio_media\tmp\jay79_props_wf'
W, H = 1664, 928
SHEET = ('A clean prop design sheet for a 2D animated film: {what} Plain flat light-grey background, the views evenly spaced in one row, '
         'soft even studio light, painterly 2D feature-animation style with clean shapes and soft brush texture. No text, no labels, '
         'no numbers, no logos, no people, no hands, no characters.')
NEG = ('text, letters, words, numbers, labels, logo, brand, watermark, people, hands, character, animal, cat, raccoon, cluttered '
       'background, 3D render, photo, photorealistic, blurry')
PROPS = {
    'PR-CADDY': 'the same small open shower caddy shown three times, front view, three-quarter view and side view: a warm-grey plastic '
                'tote with a carry handle across the top, holding a rolled cream towel and three plain unlabelled bottles of different '
                'heights, with a charcoal over-ear headset with a visible cord resting neatly on top.',
    'PR-CADDY-SLOPPY': 'the same small open shower caddy shown three times, front view, three-quarter view and side view, sloppily '
                       'repacked: a warm-grey plastic tote with a carry handle, the rolled cream towel half unrolled and hanging over '
                       'the edge, three plain unlabelled bottles leaning at odd angles, and a charcoal over-ear headset sitting askew on '
                       'top with its cord dangling.',
    'PR-HEADSET': 'one charcoal over-ear work headset shown three times, front view, three-quarter view and side view: padded round '
                  'earcups, a plain padded headband, a thin cord hanging from one earcup, completely plain with no logo.',
    'PR-TOOTHBRUSH': 'one toothbrush shown three times, front view, side view and three-quarter view: a muted teal plastic handle and '
                     'white bristles, plain, no logo.',
    'PR-MUFFIN': 'muffins in a row: on the left a fresh muffin in a pleated paper case with a domed golden-brown top, seen from the '
                 'front and from three-quarter above; on the right the same muffin sodden with water, darker brown, sagging and '
                 'collapsing, the paper case soggy and creased, with drips running off it.',
    'PR-DIAL': 'one round chrome shower dial on a small square of plain white tile, shown three times side by side: a single pointer, a '
               'small painted red dot on one side of the dial and a small painted blue dot on the other side, and a red painted wedge '
               'running from the red dot around to a small end stop. In the first the pointer points straight up (off), in the second '
               'it points exactly at the red dot, in the third it is turned all the way to the end stop past the red dot.',
    'PR-RUNNER': 'one long plain hall runner rug seen from a three-quarter view above, shown twice: on the left lying perfectly flat and '
                 'straight; on the right the same runner rucked into one crooked diagonal fold, a raised ridge with a pointed end. Muted '
                 'rust colour with a pale cream border, no pattern.',
}
SEED0 = 793001


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8190); ap.add_argument('--props', default=','.join(PROPS))
    ap.add_argument('--seeds', type=int, default=2); ap.add_argument('--seed-offset', type=int, default=0)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args(); os.makedirs(WF_DIR, exist_ok=True)
    jobs = [(k, SEED0 + 100 * list(PROPS).index(k) + a.seed_offset + i) for k in a.props.split(',') for i in range(a.seeds)]
    for n, (k, seed) in enumerate(jobs):
        g = wf(SHEET.format(what=PROPS[k]), NEG, seed, f'jay79_props/{k}_s{seed}')
        g['7']['inputs'].update({'width': W, 'height': H})
        p = os.path.join(WF_DIR, f'{k}__{seed}.json'); json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
        print('RUN', k, seed, flush=True)
        if a.dry: continue
        subprocess.run([PY, '-I', TAKE, p, '--port', str(a.port), '--tag', 'jay79_props', '--job', k, '--model', 'qwen_image_2512_fp8_split',
                        '--outdir', rf'D:\studio_media\output\mr{a.port}', '--note', f'JAY-79 E05 prop sheet {k} seed={seed}']
                       + (['--keep'] if n < len(jobs) - 1 else []))
