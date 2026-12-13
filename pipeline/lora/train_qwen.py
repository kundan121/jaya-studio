r"""JAY-9: train one lead's Qwen-Image-2512 character LoRA with musubi-tuner v0.3.6 (owner card 7df1577a, 7 Dec 2026).

usage (musubi venv): D:\studio_media\envs\musubi\Scripts\python.exe -I train_qwen.py --lead hollis --gpu 0 [--dry]
Steps: write the dataset TOML -> cache VAE latents -> cache text-encoder outputs -> train (logs in run dir).
Data : D:\studio_media\lora\<lead>\dataset (41 v1.0 views + QA-passed composites; composite.py, qa_composites.py)
Out  : D:\studio_media\lora\<lead>\qwen2512\ (checkpoints every 2 epochs; Continuity QA picks the best one)
Every setting, the seed and the checksums of base model and dataset go into run.json before training starts.
Settings follow docs\qwen_image.md (musubi v0.3.6) for a 24 GB card: fp8_base + fp8_scaled, blocks_to_swap 20,
gradient checkpointing, adamw8bit, lr 5e-5, shift 2.2, rank 16, 16 epochs.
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
DIT = rf'{M}\diffusion_models\qwen_image_2512_bf16.safetensors'
DIT_SHA = 'cbf55390fff27dbc785046d7007b04e0c5dd7421e7ef128f2831eacb53a8e075'  # HF Comfy-Org/Qwen-Image_ComfyUI LFS oid, rev 1f12b17b
VAE = rf'{M}\vae\qwen_image_vae.safetensors'
TE = rf'{M}\text_encoders\qwen_2.5_vl_7b.safetensors'
ROOT = r'D:\studio_media\lora'
SEED = 640101
TRIGGER = {'hollis': 'LEhollis', 'mosh': 'LEmosh'}
TRAIN = ['--sdpa', '--mixed_precision', 'bf16', '--fp8_base', '--fp8_scaled', '--blocks_to_swap', '20',
         '--timestep_sampling', 'shift', '--weighting_scheme', 'none', '--discrete_flow_shift', '2.2',
         '--optimizer_type', 'adamw8bit', '--learning_rate', '5e-5', '--gradient_checkpointing',
         '--max_data_loader_n_workers', '2', '--persistent_data_loader_workers',
         '--network_module', 'networks.lora_qwen_image', '--network_dim', '16',
         '--max_train_epochs', '16', '--save_every_n_epochs', '2', '--seed', str(SEED)]


def sha(p, big=False):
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
    a = ap.parse_args()
    base = os.path.join(ROOT, a.lead)
    ds = os.path.join(base, 'dataset_qa')  # only images that passed qa_composites.py
    out = os.path.join(base, 'qwen2512')
    cache = os.path.join(base, 'cache_qwen2512')
    os.makedirs(out, exist_ok=True)
    os.makedirs(cache, exist_ok=True)
    imgs = sorted(f for f in os.listdir(ds) if f.endswith('.png'))
    if not imgs or any(not os.path.exists(os.path.join(ds, f[:-4] + '.txt')) for f in imgs):
        sys.exit('dataset empty or a caption is missing')
    for f in imgs:
        if not open(os.path.join(ds, f[:-4] + '.txt'), encoding='utf-8').read().startswith(TRIGGER[a.lead] + ', '):
            sys.exit(f'{f}: caption does not start with the trigger word')
    toml = os.path.join(out, 'dataset.toml')
    open(toml, 'w', encoding='utf-8').write(
        '[general]\nresolution = [1024, 1024]\ncaption_extension = ".txt"\nbatch_size = 1\nenable_bucket = true\nbucket_no_upscale = false\n\n'
        f'[[datasets]]\nimage_directory = "{ds.replace(chr(92), "/")}"\ncache_directory = "{cache.replace(chr(92), "/")}"\nnum_repeats = 1\n')
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(a.gpu), PYTHONUTF8='1', TEMP=r'D:\studio_media\tmp', TMP=r'D:\studio_media\tmp',
               HF_HOME=r'D:\studio_media\tmp\hf')
    rec = {'created': time.strftime('%Y-%m-%d %H:%M:%S'), 'task': 'JAY-9', 'approval': 'owner card 7df1577a (trainer, targets) + c2377ca9 (bf16 base)',
           'lead': a.lead, 'gpu': a.gpu, 'trainer': 'musubi-tuner v0.3.6 (f8a1b037)', 'seed': SEED,
           'vae': {'file': VAE, 'sha256': sha(VAE)}, 'text_encoder': {'file': TE, 'sha256': sha(TE)},
           'dataset': {'dir': ds, 'images': len(imgs), 'files': {f: sha(os.path.join(ds, f)) for f in imgs}},
           'dataset_toml': open(toml, encoding='utf-8').read(), 'train_args': TRAIN, 'output': out}
    runjson = os.path.join(out, 'run.json')
    json.dump(rec, open(runjson, 'w', encoding='utf-8'), indent=1)
    log = os.path.join(out, 'train.log')
    caches = [
        [PY, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'check_tokenizer.py')],
        [PY, 'src/musubi_tuner/qwen_image_cache_latents.py', '--dataset_config', toml, '--vae', VAE],
        [PY, 'src/musubi_tuner/qwen_image_cache_text_encoder_outputs.py', '--dataset_config', toml, '--text_encoder', TE, '--batch_size', '1'],
    ]
    train = [ACC, 'launch', '--num_processes', '1', '--num_cpu_threads_per_process', '1', '--mixed_precision', 'bf16',
             'src/musubi_tuner/qwen_image_train_network.py', '--dit', DIT, '--vae', VAE, '--text_encoder', TE, '--model_version', 'original',
             '--dataset_config', toml, *TRAIN, '--output_dir', out, '--output_name', f'{TRIGGER[a.lead]}_qwen2512']
    if a.dry:
        for s in caches + [train]:
            print('DRY', ' '.join(s))
        return
    for s in caches:
        run(s, log, env)
    # the base model arrives from dl_qwen2512_bf16.py, which moves it into place only after its checksum matched
    while not os.path.exists(DIT):
        print('waiting for', DIT, flush=True)
        time.sleep(300)
    rec['dit'] = {'file': DIT, 'sha256': sha(DIT)}
    if rec['dit']['sha256'] != DIT_SHA:
        sys.exit('base model checksum differs from the published one')
    json.dump(rec, open(runjson, 'w', encoding='utf-8'), indent=1)
    run(train, log, env)
    print('done', a.lead, out)


if __name__ == '__main__':
    main()
