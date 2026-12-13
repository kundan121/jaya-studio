# pipeline/
Scripts for the local render pipeline. Large files (models, renders, envs) live on the media drive, never here.
Rule: a model gets a row in ../licence_register.csv (status approved-per-plan and commercial_use yes) BEFORE it is downloaded.
Weights status "approved-per-plan" means plan 5.2 listed the licence on 29 Nov 2026. Re-read the model card at download time and record the date/URL in notes.

Rule (JAY-66): every job script releases the GPU memory it used when it ends, error or not. Use `gpu_release.py`:
`with released(comfy_ports=[port]):` around ComfyUI work, `released(ollama=True)` (or `atexit` + `ollama_unload`) around
vision-model batches, and pass `keep_alive=gpu_release.OLLAMA_KEEP_ALIVE` on every Ollama call (`continuity_qa\vlm.py` does).
The idle guard (`start_idle_guard.ps1`, started by the start scripts) frees a ComfyUI server once it has been idle for 3 minutes
(empty queue, no new job). `python.exe -I gpu_release.py --status` shows VRAM per card, the ComfyUI queues and loaded Ollama models.
Actions are logged to `D:\studio_media\logs\gpu_release.jsonl`.
