"""Batch model-sheet views for one lead (JAY-16). usage: run_sheets.py <who> <port>
Run with D:\studio_media\envs\comfy\python.exe. Skips views already logged."""
import sys, subprocess, json, os
who, port = sys.argv[1], sys.argv[2]
KEEP = "Keep the exact same character, outfit, colours, painterly style, plain light grey background, full body unless stated."
V = {
 'turn_front': "Front view, standing, arms relaxed, neutral expression.",
 'turn_34': "Three-quarter view, standing, arms relaxed, neutral expression.",
 'turn_side': "Side profile view, standing, arms relaxed, neutral expression.",
 'turn_back': "Back view, standing, arms relaxed.",
}
for i, e in enumerate(["happy","sad","angry","surprised","scared","smug","embarrassed","bored","sleepy","excited","confused","disgusted","determined","smirking","crying","laughing"]):
    V[f'expr_{i:02d}_{e}'] = f"Head and shoulders close-up, front view, {e} expression."
for i, p in enumerate(["running","jumping","falling backwards","slipping on a banana peel","sneaking on tiptoe","pointing accusingly","shrugging","facepalming","carrying a heavy box","sitting on a chair","lying on the floor","celebrating with both arms up"]):
    V[f'pose_{i:02d}_{p.split()[0]}'] = f"Full body, {p}."
V['hands'] = "Close-up of both hands, open palms, then a fist, on plain background."
for m in ["closed","A-open","E-wide","O-round","M-pressed","F-teeth","L-tongue","rest-smile"]:
    V[f'mouth_{m}'] = f"Head close-up, front view, mouth shape: {m}."
done = set()
lg = rf'D:\youtube_channel\characters\{who}\sheets\log.jsonl'
if os.path.exists(lg):
    for l in open(lg): done.add(json.loads(l)['file'].split('_s')[0].replace(f'{who}_',''))
for k, v in V.items():
    if k in done: continue
    r = subprocess.run([sys.executable, r'D:\youtube_channel\characters\tools\edit_view.py', who, k, f"{v} {KEEP}", '--port', port])
    print(k, r.returncode, flush=True)
