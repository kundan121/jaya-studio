#!/bin/bash
# JAY-62: sequence-parallel test environment inside the WSL2 distro "studio-sp" (owner approved, card 0efd026e, 7 Dec 2026).
# Installs only inside the distro (D:\studio_media\wsl\studio-sp): apt packages, a venv at /opt/sp, PyTorch cu128, the official
# Wan2.2 repo (Apache-2.0) and xfuser (xDiT, Apache-2.0). Nothing on Windows changes.
# run: wsl -d studio-sp -u root -- bash /mnt/d/youtube_channel/pipeline/model_refresh/wsl_setup.sh
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3-venv python3-dev git build-essential ffmpeg >/dev/null
[ -d /opt/sp ] || python3 -m venv /opt/sp
. /opt/sp/bin/activate
pip install -q --upgrade pip wheel
pip install -q torch torchvision --index-url https://download.pytorch.org/whl/cu128
[ -d /opt/Wan2.2 ] || git clone -q https://github.com/Wan-Video/Wan2.2.git /opt/Wan2.2
cd /opt/Wan2.2 && git log -1 --format='Wan2.2 repo %h %cd'
grep -v -i 'flash_attn' requirements.txt > /tmp/req_noflash.txt
pip install -q -r /tmp/req_noflash.txt
pip install -q xfuser
python - <<'EOF'
import torch, torch.distributed as d
print('torch', torch.__version__, 'cuda', torch.version.cuda, 'gpus', torch.cuda.device_count(), 'nccl', d.is_nccl_available())
try:
    import xfuser; print('xfuser', getattr(xfuser, '__version__', '?'))
except Exception as e: print('xfuser import failed', e)
try:
    import flash_attn; print('flash_attn present')
except Exception: print('flash_attn absent (torch SDPA fallback)')
EOF
echo SETUP_DONE
