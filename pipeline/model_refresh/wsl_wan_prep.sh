#!/bin/bash
# JAY-62: build the official-format checkpoint folder for the Wan2.2 sequence-parallel test (WSL distro studio-sp).
# Large files live on D:\studio_media\models\wan_official (mounted at /mnt/d); /opt/ckpt only holds symlinks and tiny configs.
set -euo pipefail
M=/mnt/d/studio_media/models
O=$M/wan_official
R=https://huggingface.co/Wan-AI/Wan2.2-I2V-A14B/resolve/206a9ee1b7bfaaf8f7e4d81335650533490646a3
mkdir -p $O/google/umt5-xxl $O/high_noise_model $O/low_noise_model
get(){ curl -sSL --fail -C - --retry 5 -o "$O/$1" "$R/$1"; }
for f in configuration.json high_noise_model/config.json low_noise_model/config.json \
         google/umt5-xxl/special_tokens_map.json google/umt5-xxl/spiece.model google/umt5-xxl/tokenizer.json google/umt5-xxl/tokenizer_config.json; do get $f; done
get Wan2.1_VAE.pth
get models_t5_umt5-xxl-enc-bf16.pth
echo "38071ab59bd94681c686fa51d75a1968f64e470262043be31f7a094e442fd981  $O/Wan2.1_VAE.pth" | sha256sum -c
echo "7cace0da2b446bbbbc57d031ab6cf163a3d59b366da94e5afe36745b746fd81d  $O/models_t5_umt5-xxl-enc-bf16.pth" | sha256sum -c
C=/opt/ckpt/Wan2.2-I2V-A14B
mkdir -p $C/high_noise_model $C/low_noise_model $C/google
ln -sfn $O/google/umt5-xxl $C/google/umt5-xxl
for f in configuration.json Wan2.1_VAE.pth models_t5_umt5-xxl-enc-bf16.pth; do ln -sfn $O/$f $C/$f; done
for n in high low; do
  cp -f $O/${n}_noise_model/config.json $C/${n}_noise_model/config.json
  ln -sfn $M/diffusion_models/wan2.2_i2v_${n}_noise_14B_fp16.safetensors $C/${n}_noise_model/diffusion_pytorch_model.safetensors
done
ls -la $C $C/high_noise_model
echo PREP_DONE
