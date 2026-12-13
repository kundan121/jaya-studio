r"""JAY-9: fetch the Qwen-Image-Edit processor config (processor/ subfolder only, a few small JSON/text files, Apache-2.0)
into the HF cache that train_qwen_edit.py uses (HF_HOME=D:\studio_media\tmp\hf). musubi-tuner's edit-2511 text-encoder
caching loads Qwen2VLProcessor.from_pretrained('Qwen/Qwen-Image-Edit', subfolder='processor'); offline it fails without
these files (9 Dec 2026). revision='main' so the cache gets refs/main (see dl_qwen_tokenizer.py).
usage: D:\studio_media\envs\musubi\Scripts\python.exe -I dl_qwen_edit_processor.py"""
import hashlib
import os

os.environ['HF_HOME'] = r'D:\studio_media\tmp\hf'
os.environ['HF_HUB_DISABLE_XET'] = '1'
os.environ.pop('HF_HUB_OFFLINE', None)
from huggingface_hub import HfApi, snapshot_download  # noqa: E402

REPO = 'Qwen/Qwen-Image-Edit'
info = HfApi().model_info(REPO)
p = snapshot_download(REPO, revision='main', allow_patterns=['processor/*'])
assert os.path.basename(p) == info.sha, (p, info.sha)
print('repo', REPO, 'revision', info.sha, 'licence', (info.card_data or {}).get('license'), 'path', p)
for f in sorted(os.listdir(os.path.join(p, 'processor'))):
    fp = os.path.join(p, 'processor', f)
    print(f, os.path.getsize(fp), hashlib.sha256(open(fp, 'rb').read()).hexdigest()[:16])
os.environ['HF_HUB_OFFLINE'] = '1'
from transformers import Qwen2VLProcessor  # noqa: E402
pr = Qwen2VLProcessor.from_pretrained(REPO, subfolder='processor')
print('offline load OK, vocab', len(pr.tokenizer))
assert len(pr.tokenizer) > 1000
