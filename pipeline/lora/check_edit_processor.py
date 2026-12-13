r"""JAY-9: check, truly offline, that musubi's edit-2511 VL processor loads from the HF cache (HF_HOME=D:\studio_media\tmp\hf).
usage: D:\studio_media\envs\musubi\Scripts\python.exe -I check_edit_processor.py"""
import os
os.environ['HF_HOME'] = r'D:\studio_media\tmp\hf'
os.environ['HF_HUB_OFFLINE'] = '1'
from transformers import Qwen2VLProcessor  # noqa: E402

pr = Qwen2VLProcessor.from_pretrained('Qwen/Qwen-Image-Edit', subfolder='processor')
n = len(pr.tokenizer)
print('offline processor OK, vocab', n)
assert n > 1000, 'empty tokenizer'
