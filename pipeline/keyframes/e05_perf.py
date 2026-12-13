r"""JAY-79 keyframes, step 1 of 3 ("performance"): each lead of a keyframe is rendered ALONE, in the shot's pose, expression and
props, full figure, on a plain flat background, in the exact format the character LoRAs were trained on.

Why (pilot 13 Dec 2026, JAY-79): asking Edit-2511 to "add the character from the references to the plate" pastes the reference
views: Hollis came out in her turnaround pose standing on the basin (refs-first) and twice (plate-first), and control A's flat
background repainted the KIT-1 wall. A new pose on a plain background is the LoRA training task (ckpt_test.py) and works.
Step 2 (e05_place.py) mattes this render and composites it into the locked plate at the world scale of shot list 3; step 3
(e05_harmonise.py) matches light and adds contact shadows.

Model: model_lineup.json keyframes_channel_A "final": Qwen-Image-Edit-2511 bf16, qwen_2.5_vl_7b, 40 steps, CFG 4, shift 3.1,
CFGNorm, euler/simple; text encoder + VAE on card 1. LoRA of that lead only (asset_register lora:<lead>:edit2511).
Controls (training controls, image 1 / image 2): Hollis turn_front__plain + turn_34__plain; Mosh production control A front
(JAY-168, sha-checked) + turn_34__plain.
Prompt (Bibles 7, no freehand description): Hollis = canonical block copied exactly; Mosh = plain edit instruction copied
exactly; then the training caption frame "Image 1 and image 2 show the same character, <trigger>. New shot: <performance>",
then the background line. Fixed negative of that lead.
Output: D:\studio_media\output\mr8190\jay79_perf\<t1|t2>_<KF>-<lead>\<KF>-<lead>_s<seed>_00001_.png (score_images.py folders)
usage: python.exe -I e05_perf.py --kf K03a,K08a [--seeds 4] [--seed-offset 0] [--dry]
"""
import argparse, hashlib, json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e05_keyframes import hollis_block, mosh_plain, neg, LORA, TAKE, PY, INPUT, CTRL_A_SHA

WF_DIR = r'D:\studio_media\tmp\jay79_perf_wf'
W, H = 928, 1664
TRIG = {'hollis': 'LEhollis', 'mosh': 'LEmosh'}
CTRL = {'hollis': ['jay9ckpt/hollis/turn_front__plain.png', 'jay9ckpt/hollis/turn_34__plain.png'],
        'mosh': ['jay9ckpt/mosh_ctrlA/turn_front.png', 'jay9ckpt/mosh/turn_34__plain.png']}
BG = 'Plain flat mid-grey studio background, nothing else in the frame, the whole figure from the ear tips to the feet in frame.'
BG_CLOSE = 'Plain flat mid-grey studio background, nothing else in the frame.'
CADDY = ('a small open warm-grey plastic shower caddy with a handle, holding a cream towel roll and three plain unlabelled bottles, with a plain '
         'charcoal over-ear headset with no logo resting on top')
MUFFIN = 'a muffin in a paper case'
SODDEN = 'a sodden, dark, sagging, dripping muffin in a paper case'
BRUSH = 'a teal toothbrush'

# (kf, lead): performance. Full figure always (the plate and its foreground do the framing in step 2), unless noted.
CADDY_SLOPPY = ('a small open warm-grey plastic shower caddy with a handle, sloppily repacked: the cream towel roll half unrolled over the edge, three '
                'plain unlabelled bottles leaning at odd angles, a plain charcoal over-ear headset with no logo sitting askew on top')
PERF = {
    # S01 / S18 wedge (HALL-2: Hollis right, Mosh left), S02 seen from behind (HALL-1: Hollis left, Mosh right)
    ('K01', 'hollis'): f'full body, her body turned side-on as if squeezing through a narrow gap shoulder first, her face turned toward the viewer, leaning forward hard, straining, gritted teeth, determined, holding {CADDY} high above her head in both hands.',
    ('K01', 'mosh'): f'full body, front view, leaning forward hard toward the viewer, straining, cheeks puffed out, {MUFFIN} tucked under his left arm and {BRUSH} clenched upright in his right fist.',
    ('K01b', 'hollis'): f'full body, her body turned side-on as if squeezing through a narrow gap shoulder first, her face turned toward the viewer and squashed sideways, eyes squeezed shut with effort, gritted teeth, holding {CADDY} high above her head in both hands.',
    ('K01b', 'mosh'): f'full body, front view, leaning forward hard toward the viewer, face scrunched, eyes squeezed shut with effort, cheeks puffed out, {MUFFIN} tucked under his left arm and {BRUSH} clenched upright in his right fist.',
    ('K02a', 'hollis'): f'full body, back view, leaning forward, straining to push through, holding {CADDY} high above her head in both hands.',
    ('K02a', 'mosh'): 'full body, back view, leaning forward, straining to push through, his bushy ringed tail toward the viewer.',
    ('K02b', 'mosh'): 'full body, front view, sitting on the floor on his rump with his legs stretched out in front of him, both paws on the floor beside him, dazed, blinking, eyes unfocused.',
    # BATH-1 (facing the mirror = the viewer)
    ('K03a', 'hollis'): 'full body, front view, standing upright, she holds one finger up beside her face, a smug expression with half-lidded eyes.',
    ('K03b', 'hollis'): 'full body, three-quarter back view turned to the right, her right arm reaching out to the right at waist height as if turning a dial on a wall, looking back over her shoulder at the viewer, smug.',
    ('K04a', 'hollis'): 'full body, front view, standing upright, two fingers raised beside her face, prim and pleased with herself.',
    ('K04b', 'hollis'): 'full body, front view, standing upright, hands clasped in front of her, a small satisfied nod with her eyes closed contentedly.',
    ('K06a', 'hollis'): 'full body, three-quarter view facing left, standing, looking down and back over her left shoulder toward the floor, one brow raised, suspicious.',
    ('K09a', 'hollis'): 'full body, front view, standing upright, three fingers raised beside her face, smug.',
    ('K09b', 'hollis'): 'full body, three-quarter view facing right, standing, one hand pulled back close to her chest as if from cold water, a suspicious squint, looking to the right.',
    ('K13a', 'mosh'): f'full body, side view facing right, standing, his right paw raised at chest height as if gripping a dial on a wall, greedy gleaming eyes and a sly grin, {SODDEN} held in his left paw.',
    ('K13b', 'mosh'): f'full body, front view, standing, both arms raised high, {SODDEN} held high in his right paw, head tilted back, blissful closed eyes, as if standing under a warm shower.',
    # HALL-1 (hall wide)
    ('K07a', 'hollis'): f'full body, front view, leaning to one side as if out of a narrow door gap, holding {MUFFIN} up in her raised right hand, a prim triumphant smile.',
    ('K07a', 'mosh'): 'full body, back view, standing, waiting, arms at his sides, his bushy ringed tail toward the viewer.',
    ('K07b', 'hollis'): 'full body, front view, standing, empty-handed, her right arm still raised high after a throw, prim.',
    ('K07b', 'mosh'): 'full body, front view, running toward the viewer mid-stride, greedy wide eyes, mouth open, arms pumping.',
    ('K10a', 'mosh'): f'full body, back view, running away from the viewer mid-stride, {SODDEN} in his right paw, his bushy ringed tail toward the viewer.',
    ('K10b', 'mosh'): 'full body, front view, both arms windmilling wide, one foot lifted as if just after a skid, a joyful toothy grin.',
    ('K16a', 'hollis'): 'full body, back view turned three-quarter to the right, standing, arms folded, affronted.',
    ('K16a', 'mosh'): f'full body, front view, standing, holding {CADDY_SLOPPY} out at arm\'s length with both paws, a sheepish half smile.',
    ('K16b', 'hollis'): f'full body, three-quarter back view, standing, holding {CADDY} against her chest with her left arm and straightening the headset on top with her right hand, prim.',
    ('K16b', 'mosh'): 'full body, front view, standing, paws empty at his sides, a sheepish half smile.',
    ('K17a', 'hollis'): f'full body, side view facing right, standing, holding {CADDY} high above her head, narrowed suspicious eyes.',
    ('K17a', 'mosh'): f'full body, side view facing left, standing, {MUFFIN} tucked under his left arm and {BRUSH} in his right fist, narrowed eyes, sly.',
    ('K17b', 'hollis'): f'full body, three-quarter view facing right, standing with her back against a wall, holding {CADDY} high, narrowed eyes glaring to the right.',
    ('K17b', 'mosh'): f'full body, three-quarter view facing left, standing with his back against a wall, {MUFFIN} tucked under his left arm and {BRUSH} in his right fist, narrowed eyes glaring to the left.',
    # HALL-3 (floor level)
    ('K11a', 'hollis'): 'full body, side view facing left, crouching low on her heels, peeking with one wide eye, her tail tip raised and flicking.',
    ('K11b', 'hollis'): 'full body, side view facing left, kneeling, both hands flat on the floor in front of her as if smoothing a rug, a serene closed-eye smile.',
    # HALL-2 (two-shot)
    ('K12a', 'hollis'): 'full body, front view, kneeling on the floor sitting back on her heels, hands on her knees, looking down at the floor in front of her, slowly realising, eyes widening.',
    ('K12a', 'mosh'): 'full body, front view, walking toward the viewer, a wide sly grin.',
    ('K12b', 'mosh'): 'full body, front view, standing, a wide toothy grin.',
    ('K18a', 'hollis'): f'full body, side view facing left, running fast mid-stride, leaning forward, holding {CADDY} high above her head, determined.',
    ('K18a', 'mosh'): f'full body, side view facing right, running fast mid-stride, leaning forward, {MUFFIN} tucked under his left arm and {BRUSH} in his right fist, determined.',
    # KIT-1, KIT-2
    ('K08a', 'mosh'): 'full body, side view facing left, standing, delighted wide grin, both paws raised in front of his chest as if about to catch something.',
    ('K08b', 'mosh'): f'full body, side view facing left, standing, holding {SODDEN} up in his right paw, happy and unbothered, a relaxed half smile.',
    ('K15a', 'mosh'): 'close-up of one dark-brown raccoon paw with a little warm-grey forearm fur and the pushed-up cuff of the mustard hoodie, reaching in from the right, holding a plain black marker. Only the paw, forearm and cuff are in frame.',
    ('K15b', 'mosh'): 'close-up of one dark-brown raccoon paw with a little warm-grey forearm fur and the pushed-up cuff of the mustard hoodie, pulling away to the right, holding a plain black marker. Only the paw, forearm and cuff are in frame.',
    # Damage-state variant sheet candidates (Bible 11: each variant needs its own sheet built from v1.0 and the owner's approval)
    ('VFLAT-top', 'mosh'): 'damage state "flattened": full body seen from directly above, lying flat on his front, squashed completely flat like a pancake and paper-thin, spread wider, the same hoodie, markings and colours, a sly half smile.',
    ('VFLAT-side', 'mosh'): 'damage state "flattened": full body side view, lying flat on the floor, squashed completely flat like a pancake and paper-thin, the same hoodie, markings and colours, a sly half smile.',
    ('VFLAT-front', 'mosh'): 'damage state "flattened": full body front view, lying flat on his front on the floor with his face toward the viewer, squashed completely flat like a pancake and paper-thin, spread wider, the same hoodie, markings and colours, a sly half smile.',
    ('VSOAK-front', 'mosh'): 'damage state "soaked": full body front view, standing, soaked to the skin, fur wet, flattened and clinging, dripping water, the same hoodie soaked a little darker and clinging to his belly, water droplets falling, teeth chattering, stunned.',
    ('VSOAK-34', 'mosh'): 'damage state "soaked": full body three-quarter view, standing, soaked to the skin, fur wet, flattened and clinging, dripping water, the same hoodie soaked a little darker and clinging to his belly, his tail wet and thin, water droplets falling, teeth chattering, stunned.',
    ('VSOAK-side', 'mosh'): 'damage state "soaked": full body side view, standing, soaked to the skin, fur wet, flattened and clinging, dripping water, the same hoodie soaked a little darker and clinging, his tail wet and thin, water droplets falling, stunned.',
}


def graph(kf, lead, seed):
    head = hollis_block() if lead == 'hollis' else mosh_plain()
    text = f'{head.rstrip(".")}. Image 1 and image 2 show the same character, {TRIG[lead]}. New shot: {PERF[(kf, lead)]} {BG_CLOSE if PERF[(kf, lead)].startswith('close-up') else BG}'
    g = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_edit_2511_bf16.safetensors', 'weight_dtype': 'default'}},
         '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b.safetensors', 'type': 'qwen_image', 'device': 'default'}},
         '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
         '21': {'class_type': 'SelectCLIPDevice', 'inputs': {'clip': ['2', 0], 'device': 'gpu:1'}},
         '22': {'class_type': 'SelectVAEDevice', 'inputs': {'vae': ['3', 0], 'device': 'gpu:1'}},
         '6': {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['1', 0], 'lora_name': LORA[lead][0], 'strength_model': LORA[lead][1]}},
         '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['6', 0], 'shift': 3.1}},
         '5': {'class_type': 'CFGNorm', 'inputs': {'model': ['4', 0], 'strength': 1.0}},
         '10': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['21', 0], 'vae': ['22', 0], 'prompt': text}},
         '11': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['21', 0], 'vae': ['22', 0], 'prompt': neg(lead)}},
         '12': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['10', 0], 'reference_latents_method': 'index_timestep_zero'}},
         '13': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['11', 0], 'reference_latents_method': 'index_timestep_zero'}},
         '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
         '8': {'class_type': 'KSampler', 'inputs': {'model': ['5', 0], 'seed': seed, 'steps': 40, 'cfg': 4.0, 'sampler_name': 'euler',
               'scheduler': 'simple', 'positive': ['12', 0], 'negative': ['13', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
         '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['22', 0]}},
         '99': {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'jay79_perf/{"t1" if lead == "hollis" else "t2"}_{kf}-{lead}/{kf}-{lead}_s{seed}'}}}
    for i, r in enumerate(CTRL[lead], 1):
        g[f'30{i}'] = {'class_type': 'LoadImage', 'inputs': {'image': r}}
        g['10']['inputs'][f'image{i}'] = [f'30{i}', 0]
    return g, text


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8190); ap.add_argument('--kf', required=True)
    ap.add_argument('--seeds', type=int, default=4); ap.add_argument('--seed-offset', type=int, default=0)
    ap.add_argument('--dry', action='store_true')
    # JAY-79 two-lane run (13 Dec, owner via CEO 77d96f1f): lanes share one job list; a lane takes a job by creating
    # <claim-dir>\<kf>-<lead>__<seed>.claim with CreateNew, so each take runs once. Claim files are records, never removed.
    ap.add_argument('--claim-dir', default=''); ap.add_argument('--lane', default='')
    ap.add_argument('--single-gpu', action='store_true', help='server sees one card: text encoder and VAE on gpu:0')
    ap.add_argument('--outdir', default='', help='server output dir (default mr<port>)')
    ap.add_argument('--skip-existing', action='store_true', help='skip takes whose PNG is already in mr8190\\jay79_perf (fill pass)')
    ap.add_argument('--reverse', action='store_true', help='walk the job list from the end (second lane)')
    a = ap.parse_args(); os.makedirs(WF_DIR, exist_ok=True)
    if a.claim_dir: os.makedirs(a.claim_dir, exist_ok=True)
    p = os.path.join(INPUT, 'jay9ckpt', 'mosh_ctrlA', 'turn_front.png')
    if hashlib.sha256(open(p, 'rb').read()).hexdigest() != CTRL_A_SHA:
        raise SystemExit('Mosh control A sha256 mismatch')
    keys = [k for kf in a.kf.split(',') for k in PERF if k[0] == kf]
    order = list(PERF)   # insertion order; new entries are appended so seeds stay stable (the 13 Dec test used 830000 + sorted index)
    jobs = [(kf, lead, 840000 + 100 * order.index((kf, lead)) + a.seed_offset + i) for kf, lead in keys for i in range(a.seeds)]
    if a.reverse: jobs = jobs[::-1]
    for n, (kf, lead, seed) in enumerate(jobs):
        if a.skip_existing:
            od = os.path.join(r'D:\studio_media\output\mr8190\jay79_perf', f'{"t1" if lead == "hollis" else "t2"}_{kf}-{lead}')
            if os.path.isdir(od) and any(f.startswith(f'{kf}-{lead}_s{seed}_') and f.endswith('.png') for f in os.listdir(od)):
                continue
        if a.claim_dir and not a.dry:
            try:
                with open(os.path.join(a.claim_dir, f'{kf}-{lead}__{seed}.claim'), 'x', encoding='utf-8') as cf:
                    cf.write(json.dumps({'lane': a.lane, 'port': a.port, 'pid': os.getpid(), 'ts': time.strftime('%Y-%m-%d %H:%M:%S')}))
            except FileExistsError:
                continue
        g, text = graph(kf, lead, seed)
        if a.single_gpu:
            g['21']['inputs']['device'] = 'gpu:0'; g['22']['inputs']['device'] = 'gpu:0'
        wf = os.path.join(WF_DIR, f'{kf}-{lead}__{seed}.json'); json.dump(g, open(wf, 'w', encoding='utf-8'), indent=1)
        print('RUN', kf, lead, seed, a.lane, flush=True)
        if a.dry:
            print(text); continue
        subprocess.run([PY, '-I', TAKE, wf, '--port', str(a.port), '--tag', 'jay79_perf', '--job', f'{kf}-{lead}',
                        '--model', f'edit2511_bf16_{"card1" if a.single_gpu else "split"}+{lead}_{LORA[lead][0].split("_")[-1][:-12]}@{LORA[lead][1]:g}',
                        '--outdir', a.outdir or rf'D:\studio_media\output\mr{a.port}', '--note', f'JAY-79 E05 keyframe performance {kf} {lead} seed={seed} lane={a.lane}']
                       + (['--keep'] if n < len(jobs) - 1 else []))
