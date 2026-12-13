#!/bin/bash
# JAY-62: sequence-parallel video test (Ulysses 2 + FSDP) with the official Wan2.2 I2V-A14B code on both 3090s.
# Same keyframe, prompt, seed, size, frames and steps as the ComfyUI v1 test. Output and log on D:.
# usage: bash wsl_sp_test.sh <seed> [extra generate.py args]
set -uo pipefail
SEED=${1:-620201}; shift || true
OUT=/mnt/d/studio_media/output/mr_wsl/jay62/v1_i2v_hollis; mkdir -p $OUT
LOG=/mnt/d/studio_media/logs/model_refresh/wsl_sp_${SEED}.log
PROMPT=$(cat /mnt/d/youtube_channel/pipeline/model_refresh/v1_prompt.txt)
source /opt/sp/bin/activate
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
( while true; do nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader,nounits | tr '\n' ' '; echo; sleep 2; done ) > ${LOG%.log}.smi &
SMI=$!
/usr/bin/time -v torchrun --nproc_per_node=2 /mnt/d/youtube_channel/pipeline/model_refresh/wan_sp_runner.py \
  --task i2v-A14B --size '832*480' --frame_num 81 --ckpt_dir /opt/ckpt/Wan2.2-I2V-A14B \
  --image /mnt/d/studio_media/comfyui/input/jay62/kf_hollis_start.png --prompt "$PROMPT" \
  --base_seed $SEED --sample_steps 20 --sample_shift 8 --sample_guide_scale 3.5 \
  --dit_fsdp --t5_fsdp --ulysses_size 2 --offload_model True --convert_model_dtype \
  --save_file $OUT/wan22_fp16_sp2_s${SEED}.mp4 "$@" > $LOG 2>&1
RC=$?
kill $SMI
echo "RC=$RC" >> $LOG
echo "SP_DONE rc=$RC"
