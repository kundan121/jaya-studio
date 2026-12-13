#!/bin/bash
# JAY-62: list which Wan2.2 Python dependencies are present in the WSL venv /opt/sp (read-only check).
source /opt/sp/bin/activate
for p in torch torchvision opencv-python diffusers transformers tokenizers accelerate tqdm imageio easydict ftfy dashscope imageio-ffmpeg decord numpy xfuser; do
  v=$(python -c 'import importlib.metadata as m,sys; print(m.version(sys.argv[1]))' "$p" 2>/dev/null) && echo "$p $v" || echo "MISSING $p"
done
