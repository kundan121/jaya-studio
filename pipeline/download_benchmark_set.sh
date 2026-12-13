#!/bin/bash
# Benchmark model set. Every model has a row in ../licence_register.csv first. Resumable.
M=/d/studio_media/models
W=Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files
Q=Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files
get(){ # repo-path dest
  echo "get $2"; curl -sL -C - --fail -o "$M/$2" "https://huggingface.co/$1" || echo "FAILED $2"; }
get $W/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors
get $W/diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors
get $W/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors
get $W/vae/wan_2.1_vae.safetensors vae/wan_2.1_vae.safetensors
get $Q/diffusion_models/qwen_image_fp8_e4m3fn.safetensors diffusion_models/qwen_image_fp8_e4m3fn.safetensors
get $Q/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors
get $Q/vae/qwen_image_vae.safetensors vae/qwen_image_vae.safetensors
get OnomaAIResearch/Illustrious-xl-early-release-v0/resolve/main/Illustrious-XL-v0.1.safetensors checkpoints/Illustrious-XL-v0.1.safetensors
echo DONE
