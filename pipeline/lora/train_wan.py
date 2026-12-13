r"""JAY-9: train one lead's Wan 2.2 I2V A14B character LoRA (both experts) with musubi-tuner v0.3.6
(owner cards 7df1577a "qwen_and_wan" and 5c370399 "clips_qa").

usage (musubi venv): D:\studio_media\envs\musubi\Scripts\python.exe -I train_wan.py --lead hollis --gpu 0 [--dry]
Data : D:\studio_media\lora\<lead>\wan_dataset\ (clips that passed Continuity QA; qa_wan_clips.py), caption .txt each
Steps: check the T5 tokenizer -> dataset TOML -> cache latents (--i2v) -> cache T5 outputs -> train high + low noise
Out  : D:\studio_media\lora\<lead>\wan22\ (run.json with every setting and input checksum, train.log, checkpoints)
Settings (docs\wan.md, 24 GB card): fp16 base weights loaded with fp8_base + fp8_scaled, 30 of 40 blocks swapped per
expert, gradient checkpointing, adamw8bit, lr 1e-4, rank 16, shift 5.0 (the official I2V value), timestep boundary 900 of 1000
(the I2V default 0.9; musubi parses it as an integer), 10 epochs, a checkpoint every 2 epochs, seed 660101. Each clip gives 3 evenly spaced 33-frame segments,
so the start frame the model conditions on varies within a clip.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MT = r'D:\studio_media\tools\musubi-tuner'
PY = r'D:\studio_media\envs\musubi\Scripts\python.exe'
ACC = r'D:\studio_media\envs\musubi\Scripts\accelerate.exe'
M = r'D:\studio_media\models'
DIT_LOW = rf'{M}\diffusion_models\wan2.2_i2v_low_noise_14B_fp16.safetensors'
DIT_HIGH = rf'{M}\diffusion_models\wan2.2_i2v_high_noise_14B_fp16.safetensors'
VAE = rf'{M}\wan_official\Wan2.1_VAE.pth'
T5 = rf'{M}\wan_official\models_t5_umt5-xxl-enc-bf16.pth'
ROOT = r'D:\studio_media\lora'
SEED = 660101
TRIGGER = {'hollis': 'LEhollis', 'mosh': 'LEmosh'}
TRAIN = ['--task', 'i2v-A14B', '--sdpa', '--mixed_precision', 'fp16', '--fp8_base', '--fp8_scaled', '--blocks_to_swap', '30',
         '--timestep_sampling', 'shift', '--discrete_flow_shift', '5.0', '--timestep_boundary', '900',
         '--optimizer_type', 'adamw8bit', '--learning_rate', '1e-4', '--gradient_checkpointing',
         '--max_data_loader_n_workers', '2', '--persistent_data_loader_workers',
         '--network_module', 'networks.lora_wan', '--network_dim', '16',
         '--max_train_epochs', '10', '--save_every_n_epochs', '2', '--seed', str(SEED)]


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
    a = ap.parse_args()
    base = os.path.join(ROOT, a.lead)
    ds = os.path.join(base, 'wan_dataset')
    out = os.path.join(base, 'wan22')
    cache = os.path.join(base, 'cache_wan22')
    os.makedirs(out, exist_ok=True)
    os.makedirs(cache, exist_ok=True)
    vids = sorted(f for f in os.listdir(ds) if f.endswith('.mp4')) if os.path.isdir(ds) else []
    if not vids or any(not os.path.exists(os.path.join(ds, f[:-4] + '.txt')) for f in vids):
        sys.exit('dataset empty or a caption is missing')
    for f in vids:
        if not open(os.path.join(ds, f[:-4] + '.txt'), encoding='utf-8').read().startswith(TRIGGER[a.lead] + ' '):
            sys.exit(f'{f}: caption does not start with the trigger word')
    toml = os.path.join(out, 'dataset.toml')
    open(toml, 'w', encoding='utf-8').write(
        '[general]\nresolution = [624, 624]\ncaption_extension = ".txt"\nbatch_size = 1\nenable_bucket = true\nbucket_no_upscale = false\n\n'
        f'[[datasets]]\nvideo_directory = "{ds.replace(chr(92), "/")}"\ncache_directory = "{cache.replace(chr(92), "/")}"\n'
        'target_frames = [33]\nframe_extraction = "uniform"\nframe_sample = 3\nnum_repeats = 1\n')
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(a.gpu), PYTHONUTF8='1', TEMP=r'D:\studio_media\tmp', TMP=r'D:\studio_media\tmp',
               HF_HOME=r'D:\studio_media\tmp\hf', HF_HUB_OFFLINE='1')
    for p in (DIT_LOW, DIT_HIGH, VAE, T5):
        if not os.path.exists(p):
            sys.exit(f'missing {p}')
    rec = {'created': time.strftime('%Y-%m-%d %H:%M:%S'), 'task': 'JAY-9', 'approval': 'owner cards 7df1577a (qwen_and_wan) + 5c370399 (clips_qa)',
           'lead': a.lead, 'gpu': a.gpu, 'trainer': 'musubi-tuner v0.3.6 (f8a1b037)', 'seed': SEED,
           'models': {p: sha(p) for p in (DIT_LOW, DIT_HIGH, VAE, T5)},
           'dataset': {'dir': ds, 'clips': len(vids), 'files': {f: sha(os.path.join(ds, f)) for f in vids}},
           'dataset_toml': open(toml, encoding='utf-8').read(), 'train_args': TRAIN, 'output': out}
    json.dump(rec, open(os.path.join(out, 'run.json'), 'w', encoding='utf-8'), indent=1)
    log = os.path.join(out, 'train.log')
    steps = [
        [PY, '-I', os.path.join(HERE, 'check_tokenizer.py'), 'umt5'],
        [PY, 'src/musubi_tuner/wan_cache_latents.py', '--dataset_config', toml, '--vae', VAE, '--i2v'],
        [PY, 'src/musubi_tuner/wan_cache_text_encoder_outputs.py', '--dataset_config', toml, '--t5', T5, '--batch_size', '8'],
        [ACC, 'launch', '--num_processes', '1', '--num_cpu_threads_per_process', '1', '--mixed_precision', 'fp16',
         'src/musubi_tuner/wan_train_network.py', '--dit', DIT_LOW, '--dit_high_noise', DIT_HIGH, '--vae', VAE, '--t5', T5,
         '--dataset_config', toml, *TRAIN, '--output_dir', out, '--output_name', f'{TRIGGER[a.lead]}_wan22_i2v'],
    ]
    for s in steps:
        if a.dry:
            print('DRY', ' '.join(s))
        else:
            run(s, log, env)
    print('done', a.lead, out)


if __name__ == '__main__':
    main()
