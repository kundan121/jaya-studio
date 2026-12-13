r"""JAY-9 diagnostic 3: load the tokenizer by repo id + subfolder (as musubi does), with transformers info logging."""
import transformers
from transformers import Qwen2Tokenizer

transformers.logging.set_verbosity_info()
t = Qwen2Tokenizer.from_pretrained('Qwen/Qwen-Image', subfolder='tokenizer')
print('RESULT vocab', len(t), 'ids', t('LEhollis, head').input_ids, flush=True)
