#!/usr/bin/env bash
# JAY-9: install the LTX-2 trainer inside WSL studio-sp (owner card 9c9f206f, 9 Dec 2026).
# Scope approved: uv (one binary), git clone Lightricks/LTX-2 at a fixed commit into /opt/ltx2, `uv sync` (own env).
# Nothing on Windows changes. Run as root inside studio-sp:
#   wsl -d studio-sp -- bash /mnt/d/youtube_channel/pipeline/lora/wsl_install_ltx_trainer.sh
set -euo pipefail
UV_VER=0.13.13
LTX_COMMIT=c3a7efb18256cba2d76cc32f5b47811d7c9ad642   # Lightricks/LTX-2 main, 24 Nov 2026
LOG=/mnt/d/studio_media/logs/lora
mkdir -p "$LOG"
exec >>"$LOG/ltx_install.log" 2>&1
echo "== $(date -Is) start"

# 1. uv binary, sha256 checked against the release's own .sha256 file
if ! command -v uv >/dev/null || [ "$(uv --version | awk '{print $2}')" != "$UV_VER" ]; then
  tmp=$(mktemp -d)
  cd "$tmp"
  base=https://github.com/astral-sh/uv/releases/download/$UV_VER/uv-x86_64-unknown-linux-gnu.tar.gz
  curl -fsSLO "$base"
  curl -fsSLO "$base.sha256"
  sha256sum -c uv-x86_64-unknown-linux-gnu.tar.gz.sha256
  tar xzf uv-x86_64-unknown-linux-gnu.tar.gz
  install -m 755 uv-x86_64-unknown-linux-gnu/uv uv-x86_64-unknown-linux-gnu/uvx /usr/local/bin/
  cd /; rm -rf "$tmp"
fi
uv --version

# 2. trainer source at the pinned commit
if [ ! -d /opt/ltx2/.git ]; then
  git clone https://github.com/Lightricks/LTX-2 /opt/ltx2
fi
cd /opt/ltx2
git fetch --quiet origin
git checkout --quiet "$LTX_COMMIT"
git log -1 --format='%H %cI %s'

# 3. environment (uv.lock if present), cache inside the distro disk (on D:)
export UV_CACHE_DIR=/opt/uv-cache UV_PYTHON_INSTALL_DIR=/opt/uv-python UV_HTTP_TIMEOUT=120 UV_HTTP_RETRIES=8
# 9 Dec 2026: the first run hung 25 min on one dead GitHub connection with no timeout
# No uv.lock at this commit, so `uv sync` resolves the whole workspace including optional extras; it hung twice on
# the natten extra's wheel (GitHub release asset, streamed for metadata). The trainer needs only ltx-core + ltx-trainer,
# so install just those two packages (no natten extra, no ltx-pipelines / videoseal), with the repo's torch indexes and
# its cuDNN override.
[ -x .venv/bin/python ] || uv venv --python /usr/bin/python3 .venv
echo 'nvidia-cudnn-cu13==9.24.0.43' > /opt/ltx2-overrides.txt
uv pip install --python .venv/bin/python --index-strategy unsafe-best-match \
  --index-url https://pypi.org/simple \
  --extra-index-url https://download.pytorch.org/whl/cu132 \
  --extra-index-url https://download.pytorch.org/whl/test/cu132/ \
  --override /opt/ltx2-overrides.txt \
  -e packages/ltx-core -e packages/ltx-trainer
uv pip freeze --python .venv/bin/python > "$LOG/ltx2_env_freeze_$(date +%Y%m%d).txt"

# 4. smoke test: imports and both GPUs
export WANDB_MODE=disabled
.venv/bin/python - <<'EOF'
import torch, accelerate, peft, optimum.quanto, bitsandbytes
print('torch', torch.__version__, 'cuda', torch.version.cuda, 'gpus', torch.cuda.device_count(),
      [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())])
print('accelerate', accelerate.__version__, 'peft', peft.__version__, 'bitsandbytes', bitsandbytes.__version__)
import ltx_trainer; print('ltx_trainer import OK')
EOF
echo "== $(date -Is) done"
