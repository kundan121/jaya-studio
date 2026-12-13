r"""JAY-9: train one lead's Qwen-Image-Edit-2511 character LoRA with musubi-tuner v0.3.6.

Owner card 93d43a15 on JAY-9 (8 Dec 2026): image LoRA base = Qwen-Image-Edit-2511 (round 2 made Edit-2511 the
keyframe model for every lead; Qwen-Image-2512 does backgrounds only). Trainer musubi (card 7df1577a).

usage (musubi venv): D:\studio_media\envs\musubi\Scripts\python.exe -I train_qwen_edit.py --lead hollis --gpu 0 [--dry]

The training pairs copy the production keyframe set-up (model_lineup.json keyframes_channel_A, prompt_block_test.py):
  control 0 = the lead's v1.0 front turnaround, control 1 = the v1.0 three-quarter turnaround (both 'plain' originals,
  checksum-checked against training_manifest.json by composite.py); target = each QA-kept image in dataset_qa.
  The two plain originals that ARE the controls are left out as targets (identity pairs teach nothing).
  Caption = "Image 1 and image 2 show the same character, <trigger>. New shot: <Bible-format caption without trigger>."
Steps: write JSONL + dataset TOML -> tokenizer check -> cache VAE latents (target + controls) -> cache text-encoder
outputs (edit-2511 prompt with the control images) -> train. Every setting, seed and checksum goes into run.json first.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

MT = r'D:\studio_media\tools\musubi-tuner'
PY = r'D:\studio_media\envs\musubi\Scripts\python.exe'
ACC = r'D:\studio_media\envs\musubi\Scripts\accelerate.exe'
M = r'D:\studio_media\models'
DIT = rf'{M}\diffusion_models\qwen_image_edit_2511_bf16.safetensors'
DIT_SHA = 'ae42d927b5fac4f278b9a894554c727e619727a63622976f2d95625be4bce08c'  # model_checksums.csv (HF Comfy-Org/Qwen-Image-Edit_ComfyUI)
VAE = rf'{M}\vae\qwen_image_vae.safetensors'
TE = rf'{M}\text_encoders\qwen_2.5_vl_7b.safetensors'
ROOT = r'D:\studio_media\lora'
SEED = 670101
TRIGGER = {'hollis': 'LEhollis', 'mosh': 'LEmosh'}
CONTROLS = ['turn_front__plain.png', 'turn_34__plain.png']
TRAIN = ['--sdpa', '--mixed_precision', 'bf16', '--fp8_base', '--fp8_scaled', '--blocks_to_swap', '30',
         '--timestep_sampling', 'shift', '--weighting_scheme', 'none', '--discrete_flow_shift', '3.1',
         '--optimizer_type', 'adamw8bit', '--learning_rate', '5e-5', '--gradient_checkpointing',
         '--max_data_loader_n_workers', '2', '--persistent_data_loader_workers',
         '--network_module', 'networks.lora_qwen_image', '--network_dim', '16',
         '--max_train_epochs', '16', '--save_every_n_epochs', '2', '--seed', str(SEED)]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def run(cmd, log, env):
    print('>>', ' '.join(cmd), flush=True)
    with open(log, 'a', encoding='utf-8') as f:
        f.write('\n>> ' + ' '.join(cmd) + '\n')
        f.flush()
        r = subprocess.run(cmd, cwd=MT, env=env, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        sys.exit(f'step failed ({r.returncode}); see {log}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lead', required=True, choices=list(TRIGGER))
    ap.add_argument('--gpu', required=True)
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--skip_sha', action='store_true', help='base already verified (.verified marker); still recorded')
    ap.add_argument('--tag', default='', help='suffix for output name / run json / log, e.g. ws2 (keeps earlier files untouched)')
    ap.add_argument('--warm_start', default='', help='LoRA file to initialise from (--network_weights); fresh optimizer')
    ap.add_argument('--epochs', type=int, default=16)
    ap.add_argument('--resume', default='', help='musubi state dir to resume exactly (optimizer included)')
    ap.add_argument('--skip_cache', action='store_true', help='latent + text-encoder caches already built for this dataset')
    # JAY-168 (11 Dec 2026): de-fringed retrain goes to new folders; defaults keep the original run layout
    ap.add_argument('--dataset', default='dataset_qa', help='dataset folder name under lora\\<lead>')
    ap.add_argument('--outdir', default='edit2511', help='output folder name under lora\\<lead>')
    ap.add_argument('--cachedir', default='cache_edit2511', help='cache folder name under lora\\<lead>')
    ap.add_argument('--task', default='JAY-9')
    ap.add_argument('--keep_all_states', action='store_true')
    ap.add_argument('--note', default='', help='free text stored in run json (e.g. which true epoch a resumed segment starts at)')
    a = ap.parse_args()
    trig = TRIGGER[a.lead]
    base = os.path.join(ROOT, a.lead)
    ds = os.path.join(base, a.dataset)
    out = os.path.join(base, a.outdir)
    cache = os.path.join(base, a.cachedir)
    os.makedirs(out, exist_ok=True)
    os.makedirs(cache, exist_ok=True)
    ctrl = [os.path.join(ds, c) for c in CONTROLS]
    for c in ctrl:
        if not os.path.exists(c):
            sys.exit(f'control image missing: {c}')
    imgs = sorted(f for f in os.listdir(ds) if f.endswith('.png') and f not in CONTROLS)
    rows = []
    for f in imgs:
        cap = open(os.path.join(ds, f[:-4] + '.txt'), encoding='utf-8').read().strip()
        if not cap.startswith(trig + ', '):
            sys.exit(f'{f}: caption does not start with the trigger word')
        rest = cap[len(trig) + 2:]
        rows.append({'image_path': os.path.join(ds, f).replace('\\', '/'),
                     'control_path_0': ctrl[0].replace('\\', '/'), 'control_path_1': ctrl[1].replace('\\', '/'),
                     'caption': f'Image 1 and image 2 show the same character, {trig}. New shot: {rest}.'})
    if not rows:
        sys.exit('dataset empty')
    jsonl = os.path.join(out, 'pairs.jsonl')
    with open(jsonl, 'w', encoding='utf-8') as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    toml = os.path.join(out, 'dataset.toml')
    open(toml, 'w', encoding='utf-8').write(
        '[general]\nresolution = [1024, 1024]\nbatch_size = 1\nenable_bucket = true\nbucket_no_upscale = false\n\n'
        f'[[datasets]]\nimage_jsonl_file = "{jsonl.replace(chr(92), "/")}"\ncache_directory = "{cache.replace(chr(92), "/")}"\n'
        'num_repeats = 1\ncontrol_resolution = [1024, 1024]\nno_resize_control = false\n')
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(a.gpu), PYTHONUTF8='1', TEMP=r'D:\studio_media\tmp', TMP=r'D:\studio_media\tmp',
               HF_HOME=r'D:\studio_media\tmp\hf')
    # not HF_HUB_OFFLINE: offline, transformers 5.17 cannot resolve the Qwen-Image-Edit processor from the cache (it asks for
    # a config.json the repo does not have); online it only reads small config files from the cache/hub (9 Dec 2026)
    env.pop('HF_HUB_OFFLINE', None)
    sfx = f'_{a.tag}' if a.tag else ''
    targs = [x if x != '16' or TRAIN[i - 1] != '--max_train_epochs' else str(a.epochs) for i, x in enumerate(TRAIN)]
    # 9 Dec 2026: a Windows Update restart killed both runs with no optimizer state saved -> always save state now
    # JAY-168: --keep_all_states keeps every epoch state (musubi otherwise deletes the older one; studio deletion rule)
    targs += ['--save_state'] + ([] if a.keep_all_states else ['--save_last_n_epochs_state', '1'])
    if a.warm_start:
        targs += ['--network_weights', a.warm_start]
    if a.resume:
        targs += ['--resume', a.resume]
    rec = {'created': time.strftime('%Y-%m-%d %H:%M:%S'), 'task': a.task,
           'warm_start': {'file': a.warm_start, 'sha256': sha(a.warm_start)} if a.warm_start else None,
           'resume': a.resume or None, 'note': a.note or None,
           'approval': 'owner card 93d43a15 (image base edit2511) + 7df1577a (musubi)', 'lead': a.lead, 'gpu': a.gpu,
           'trainer': 'musubi-tuner v0.3.6 (f8a1b037)', 'model_version': 'edit-2511', 'seed': SEED,
           'controls': {c: sha(c) for c in ctrl},
           'excluded_targets': CONTROLS,
           'vae': {'file': VAE, 'sha256': sha(VAE)}, 'text_encoder': {'file': TE, 'sha256': sha(TE)},
           'dataset': {'dir': ds, 'images': len(rows), 'files': {f: sha(os.path.join(ds, f)) for f in imgs}},
           'pairs_jsonl': jsonl, 'dataset_toml': open(toml, encoding='utf-8').read(), 'train_args': targs, 'output': out}
    runjson = os.path.join(out, f'run{sfx}.json')
    json.dump(rec, open(runjson, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    log = os.path.join(out, f'train{sfx}.log')
    if a.skip_cache:
        caches_skip = True
    else:
        caches_skip = False
    caches = [
        [PY, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'check_tokenizer.py')],
        [PY, 'src/musubi_tuner/qwen_image_cache_latents.py', '--dataset_config', toml, '--vae', VAE, '--model_version', 'edit-2511'],
        [PY, 'src/musubi_tuner/qwen_image_cache_text_encoder_outputs.py', '--dataset_config', toml, '--text_encoder', TE,
         '--batch_size', '1', '--model_version', 'edit-2511'],
    ]
    train = [ACC, 'launch', '--num_processes', '1', '--num_cpu_threads_per_process', '1', '--mixed_precision', 'bf16',
             'src/musubi_tuner/qwen_image_train_network.py', '--dit', DIT, '--vae', VAE, '--text_encoder', TE,
             '--model_version', 'edit-2511', '--dataset_config', toml, *targs,
             '--output_dir', out, '--output_name', f'{trig}_edit2511{sfx}']
    if caches_skip:
        caches = caches[:1]  # keep the tokenizer check only
    if a.dry:
        for s in caches + [train]:
            print('DRY', ' '.join(s))
        print('pairs', len(rows), 'first caption:', rows[0]['caption'])
        return
    if a.skip_sha:
        rec['dit'] = {'file': DIT, 'sha256': DIT_SHA, 'note': 'not re-hashed; verified marker file present'}
    else:
        rec['dit'] = {'file': DIT, 'sha256': sha(DIT)}
        if rec['dit']['sha256'] != DIT_SHA:
            sys.exit('base model checksum differs from the published one')
    json.dump(rec, open(runjson, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    for s in caches:
        run(s, log, env)
    run(train, log, env)
    print('done', a.lead, out)


if __name__ == '__main__':
    main()
