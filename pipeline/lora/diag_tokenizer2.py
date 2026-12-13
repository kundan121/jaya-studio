r"""JAY-9 diagnostic 2: load the cached Qwen-Image tokenizer from its local folder in several ways."""
import logging
import sys

import transformers
from transformers import AutoTokenizer, Qwen2Tokenizer

transformers.logging.set_verbosity_info()
logging.basicConfig(level=logging.INFO)
d = sys.argv[1]
s = '<|im_start|>user\nLEhollis, head and shoulders<|im_end|>'
for name, fn in [('Qwen2Tokenizer(dir)', lambda: Qwen2Tokenizer.from_pretrained(d)),
                 ('AutoTokenizer(dir)', lambda: AutoTokenizer.from_pretrained(d)),
                 ('Qwen2Tokenizer(files)', lambda: Qwen2Tokenizer(vocab_file=d + r'\vocab.json', merges_file=d + r'\merges.txt'))]:
    try:
        t = fn()
        print('RESULT', name, type(t).__name__, 'vocab', len(t), 'ids', t(s).input_ids[:12], flush=True)
    except Exception as e:  # noqa: BLE001
        print('RESULT', name, 'ERROR', repr(e)[:300], flush=True)
