"""List model files (name, size GB, LFS sha256) in Hugging Face repos. usage: hf_ls.py repo[:filter] ..."""
import sys
from huggingface_hub import HfApi
api = HfApi()
for arg in sys.argv[1:]:
    repo, _, flt = arg.partition(':')
    try:
        info = api.model_info(repo, files_metadata=True)
    except Exception as e:
        print(f'## {repo}: ERROR {e}'.encode('ascii', 'replace').decode()); continue
    card = getattr(info, 'card_data', None)
    lic = (card or {}).get('license') if card else None
    print(f'## {repo}  sha={info.sha[:8]}  modified={info.last_modified:%Y-%m-%d}  license={lic}')
    for s in info.siblings:
        if not s.rfilename.endswith(('.safetensors', '.pth', '.pkl', '.gguf', '.ckpt')): continue
        if flt and flt.lower() not in s.rfilename.lower(): continue
        sha = s.lfs.sha256 if s.lfs else ''
        print(f'  {s.size/1e9:7.2f} GB  {s.rfilename}  {sha}')
