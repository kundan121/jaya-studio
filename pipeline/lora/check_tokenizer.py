r"""JAY-9: fail loudly if a tokenizer musubi loads by repo id would load empty (run by train_qwen.py / train_wan.py
before caching). Offline, transformers 5.17 builds an empty tokenizer (vocab 1, zero tokens) when the HF cache lacks
the files or the refs/main pointer; text-encoder caching then crashes deep inside the model (8 Dec 2026).
Fix: dl_qwen_tokenizer.py (qwen) or dl_wan_support.py (umt5).
usage: python.exe -I check_tokenizer.py [qwen|umt5]"""
import sys

which = sys.argv[1] if len(sys.argv) > 1 else 'qwen'
if which == 'qwen':
    from transformers import Qwen2Tokenizer
    t = Qwen2Tokenizer.from_pretrained('Qwen/Qwen-Image', subfolder='tokenizer')
    need = 150000
else:
    from transformers import AutoTokenizer
    t = AutoTokenizer.from_pretrained('google/umt5-xxl')
    need = 250000
ids = t('LEhollis, head and shoulders').input_ids
print(which, 'tokenizer vocab', len(t), 'test ids', ids, flush=True)
if len(t) < need or len(ids) < 3:
    sys.exit(f'{which} tokenizer loaded empty: fetch it again (see the docstring)')
