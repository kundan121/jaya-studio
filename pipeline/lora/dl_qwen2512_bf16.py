import hashlib, os, shutil, sys
from huggingface_hub import hf_hub_download
REV = "1f12b17be14c89b026c51a91d67c32f84bb047bc"
WANT = "cbf55390fff27dbc785046d7007b04e0c5dd7421e7ef128f2831eacb53a8e075"
DST = r"D:\studio_media\models\diffusion_models\qwen_image_2512_bf16.safetensors"
p = hf_hub_download("Comfy-Org/Qwen-Image_ComfyUI", "split_files/diffusion_models/qwen_image_2512_bf16.safetensors", revision=REV,
                    local_dir=r"D:\studio_media\tmp\hfdl_2512")
h = hashlib.sha256()
with open(p, "rb") as f:
    for c in iter(lambda: f.read(1 << 24), b""):
        h.update(c)
print("sha256", h.hexdigest(), "match", h.hexdigest() == WANT, flush=True)
if h.hexdigest() != WANT:
    sys.exit("checksum mismatch; file left in tmp")
shutil.move(p, DST)
print("->", DST, os.path.getsize(DST))
