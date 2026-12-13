r"""JAY-9 diagnostic: does musubi's Qwen tokenizer load and produce tokens in the training environment?
usage: set HF_HOME / HF_HUB_OFFLINE as in train_qwen.py, then D:\studio_media\envs\musubi\Scripts\python.exe -I diag_tokenizer.py"""
import os

from transformers import Qwen2Tokenizer

print('HF_HOME', os.environ.get('HF_HOME'), 'offline', os.environ.get('HF_HUB_OFFLINE'))
tok = Qwen2Tokenizer.from_pretrained('Qwen/Qwen-Image', subfolder='tokenizer')
print(type(tok).__name__, 'vocab', len(tok), 'files', getattr(tok, 'vocab_files_names', None))
ids = tok(['<|im_start|>user\nLEhollis, head and shoulders<|im_end|>'], return_tensors='pt')
print('ids shape', tuple(ids.input_ids.shape), ids.input_ids[0][:20].tolist())
