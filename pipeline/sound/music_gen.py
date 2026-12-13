"""JAY-78: generate the Channel A music takes with ACE-Step 1.5 XL SFT through a ComfyUI server (API format).
Every take's seed and full settings are written next to the audio as <name>.json and appended to takes.jsonl.
usage: comfy\\python.exe -I music_gen.py <port> [item ...]"""
import json, os, shutil, sys, time, urllib.request, uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gpu_release import released  # JAY-66: free VRAM when the job ends

PORT = int(sys.argv[1])
OUT = r'D:\studio_media\output\jay78\music'
MODEL = dict(unet='acestep_v1.5_xl_sft_bf16.safetensors', clip1='qwen_0.6b_ace15.safetensors',
             clip2='qwen_4b_ace15.safetensors', vae='ace_1.5_vae.safetensors')
SAMPLER = dict(steps=50, cfg=7.0, sampler='euler', scheduler='simple', shift=3.0)   # template audio_ace_step1_5_xl_sft
LM = dict(generate_audio_codes=True, cfg_scale=2.0, temperature=0.85, top_p=0.9, top_k=0, min_p=0.0)
NOT = ('No vocals, no singing, no choir. Instrumental only.')
ITEMS = {
    'hollis_motif': dict(seconds=12, bpm=112, key='D major', ts='4', seeds=[7801, 7802, 7803, 7804],
        tags='Short instrumental comedy character motif. Fussy, precise pizzicato string quartet playing a prim, tidy, '
             'staccato melody; a crisp woodblock ticks exactly on every beat like a metronome. Neat, buttoned-up and a little '
             'smug. Dry, close studio recording, small chamber ensemble, clean ending on the tonic. ' + NOT),
    'mosh_motif': dict(seconds=12, bpm=132, key='F major', ts='4', seeds=[7811, 7812, 7813, 7814],
        tags='Short instrumental comedy character motif. Bouncy, cheeky tuba melody over a loose walking upright bass and '
             'brushed snare with a light swing. Playful, sneaky and easygoing, small jazz combo, warm close studio recording, '
             'ends on a big tuba note. ' + NOT),
    'e05_cue': dict(seconds=36, bpm=120, key='D minor', ts='4', seeds=[7821, 7822, 7823, 7824],
        tags='Instrumental comedy chase underscore for a short cartoon, two rivals racing for the bathroom. Prim pizzicato '
             'strings and a ticking woodblock trade phrases with a bouncy tuba, walking upright bass and brushed snare. '
             'Steady 120 bpm groove, constant energy from start to finish so it can loop, no intro and no ending, no fade. '
             'Dry, close, small ensemble. ' + NOT),
    'stinger_clash': dict(seconds=3, bpm=120, key='D minor', ts='4', seeds=[7831, 7832, 7833],
        tags='One short comedic clash chord stinger: pizzicato strings and tuba hit the same dissonant chord together, '
             'with a brushed snare hit, then silence. Under two seconds of sound. ' + NOT),
    'stinger_pop': dict(seconds=3, bpm=120, key='D major', ts='4', seeds=[7841, 7842, 7843],
        tags='One short comedic surprise stinger: a quick upward pizzicato string flourish ending on a bright woodblock '
             'click, then silence. Under two seconds of sound. ' + NOT),
    'stinger_wah': dict(seconds=4, bpm=90, key='F major', ts='4', seeds=[7851, 7852, 7853],
        tags='One single sad descending tuba "wah-wah" note, comedic deflation, slow pitch bend down, solo tuba, then '
             'silence. ' + NOT),
}


def graph(it, seed):
    return {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': MODEL['unet'], 'weight_dtype': 'default'}},
        '2': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': SAMPLER['shift']}},
        '3': {'class_type': 'DualCLIPLoader', 'inputs': {'clip_name1': MODEL['clip1'], 'clip_name2': MODEL['clip2'],
                                                          'type': 'ace', 'device': 'default'}},
        '4': {'class_type': 'VAELoader', 'inputs': {'vae_name': MODEL['vae']}},
        '5': {'class_type': 'TextEncodeAceStepAudio1.5', 'inputs': {
            'clip': ['3', 0], 'tags': it['tags'], 'lyrics': '[Instrumental]', 'seed': seed, 'bpm': it['bpm'],
            'duration': float(it['seconds']), 'timesignature': it['ts'], 'language': 'en', 'keyscale': it['key'], **LM}},
        '6': {'class_type': 'ConditioningZeroOut', 'inputs': {'conditioning': ['5', 0]}},
        '7': {'class_type': 'EmptyAceStep1.5LatentAudio', 'inputs': {'seconds': float(it['seconds']), 'batch_size': 1}},
        '8': {'class_type': 'KSampler', 'inputs': {'model': ['2', 0], 'positive': ['5', 0], 'negative': ['6', 0],
                                                    'latent_image': ['7', 0], 'seed': seed, 'steps': SAMPLER['steps'],
                                                    'cfg': SAMPLER['cfg'], 'sampler_name': SAMPLER['sampler'],
                                                    'scheduler': SAMPLER['scheduler'], 'denoise': 1.0}},
        '9': {'class_type': 'VAEDecodeAudio', 'inputs': {'samples': ['8', 0], 'vae': ['4', 0]}},
        '10': {'class_type': 'SaveAudio', 'inputs': {'audio': ['9', 0], 'filename_prefix': 'jay78/music'}},
    }


def call(path, body=None):
    req = urllib.request.Request(f'http://127.0.0.1:{PORT}{path}', data=json.dumps(body).encode() if body else None,
                                 headers={'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=60))


def run(name, it, seed):
    dest = os.path.join(OUT, f'{name}_s{seed}.flac')
    if os.path.exists(dest):
        print('exists', dest, flush=True); return
    g = graph(it, seed)
    pid = call('/prompt', {'prompt': g, 'client_id': str(uuid.uuid4())})['prompt_id']
    t0 = time.time()
    while True:
        time.sleep(3)
        h = call(f'/history/{pid}')
        if pid in h:
            h = h[pid]; break
    if h.get('status', {}).get('status_str') != 'success':
        print('FAILED', name, seed, json.dumps(h.get('status'))[:800], flush=True); return
    f = h['outputs']['10']['audio'][0]
    src = os.path.join(SERVER_OUT, f.get('subfolder', ''), f['filename'])
    shutil.copy2(src, dest)
    meta = dict(take=os.path.basename(dest), item=name, seed=seed, model=MODEL, sampler=SAMPLER, lm=LM,
                seconds=it['seconds'], bpm=it['bpm'], keyscale=it['key'], timesignature=it['ts'], tags=it['tags'],
                lyrics='[Instrumental]', comfy_port=PORT, comfy_source=src, render_s=round(time.time() - t0, 1),
                made=time.strftime('%Y-%m-%d %H:%M:%S'), task='JAY-78', graph=g)
    json.dump(meta, open(dest[:-5] + '.json', 'w'), indent=1)
    with open(os.path.join(OUT, 'takes.jsonl'), 'a') as fh:
        fh.write(json.dumps({k: v for k, v in meta.items() if k != 'graph'}) + '\n')
    print(f'ok {dest} {meta["render_s"]}s', flush=True)


os.makedirs(OUT, exist_ok=True)
SERVER_OUT = rf'D:\studio_media\output\gpu{PORT - 8188}'   # --output-directory used by start_servers.ps1
names = [a for a in sys.argv[2:] if a in ITEMS] or list(ITEMS)
with released(comfy_ports=[PORT]):
    for n in names:
        for s in ITEMS[n]['seeds']:
            run(n, ITEMS[n], s)
print('MUSIC DONE', flush=True)
