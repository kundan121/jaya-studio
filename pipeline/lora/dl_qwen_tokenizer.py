r"""JAY-9: fetch the Qwen-Image tokenizer (tokenizer/ subfolder only, a few MB, Apache-2.0) into the HF cache that
train_qwen.py uses (HF_HOME=D:\studio_media\tmp\hf). musubi-tuner loads it by repo id; without a cached copy,
transformers 5.17 offline silently builds an EMPTY tokenizer (vocab 1, zero tokens), and text-encoder caching
crashes with "cannot reshape tensor of 0 elements" (8 Dec 2026).
Checks the result against ComfyUI's bundled qwen25_tokenizer (vocab.json, merges.txt) and prints the resolved commit.
usage: D:\studio_media\envs\musubi\Scripts\python.exe -I dl_qwen_tokenizer.py"""
import hashlib
import os

os.environ['HF_HOME'] = r'D:\studio_media\tmp\hf'
os.environ['HF_HUB_DISABLE_XET'] = '1'
os.environ.pop('HF_HUB_OFFLINE', None)
from huggingface_hub import HfApi, snapshot_download  # noqa: E402

REPO = 'Qwen/Qwen-Image'
rev = HfApi().model_info(REPO).sha
# revision='main' (not the sha) so the cache gets refs/main: offline loading by repo id resolves 'main' through that
# file, and without it transformers again builds the empty tokenizer
p = snapshot_download(REPO, revision='main', allow_patterns=['tokenizer/*'])
assert os.path.basename(p) == rev, (p, rev)
print('repo', REPO, 'revision', rev, 'path', p)
comfy = r'D:\studio_media\comfyui\comfy\text_encoders\qwen25_tokenizer'


def h(f):
    return hashlib.sha256(open(f, 'rb').read()).hexdigest()


for f in sorted(os.listdir(os.path.join(p, 'tokenizer'))):
    fp = os.path.join(p, 'tokenizer', f)
    c = os.path.join(comfy, f)
    same = ('same as ComfyUI copy' if h(fp) == h(c) else 'DIFFERS from ComfyUI copy') if os.path.exists(c) else 'no ComfyUI copy'
    print(f, os.path.getsize(fp), h(fp)[:16], same)
