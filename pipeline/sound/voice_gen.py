"""JAY-78: designed non-verbal voice takes for Hollis and Mosh with Qwen3-TTS 1.7B VoiceDesign.
Voice = the Character Bible section 6 voice-design text (v1.0, unchanged) plus a per-sound delivery note.
No reference audio is ever given, so no real person can be cloned. Each take's seed and settings go to <name>.json.
usage: audio_tts\\python.exe -I voice_gen.py <cuda_index> [id_prefix ...]"""
import json, os, sys, time
import numpy as np, soundfile as sf, torch
from qwen_tts import Qwen3TTSModel

DEV = f'cuda:{sys.argv[1]}'
WEIGHTS = r'D:\studio_media\models\audio\qwen3_tts_voicedesign'
OUT = r'D:\studio_media\output\jay78\voice'
GEN = dict(do_sample=True, temperature=0.9, top_p=1.0, top_k=50, repetition_penalty=1.05, max_new_tokens=240)
SEEDS = [7701, 7702, 7703, 7704, 7705, 7706]
# Bible v1.0 section 6 voice-design text, verbatim.
HOLLIS = ("A woman in her late twenties, dry and precise, slightly tense, clipped delivery, mezzo-soprano range. "
          "Closed-mouth nasal 'hm' sounds and sharp breaths. No words.")
MOSH = ("A man in his late twenties, warm and a little husky, easygoing and playful, baritone range. "
        "Chittering giggles and closed-mouth humming. No words.")
# id: (voice, text to vocalise, delivery note)
ITEMS = {
    'H02_hm': (HOLLIS, 'Hm!', 'One tight, clipped closed-mouth "hm" of disapproval, rising slightly at the end. Very short.'),
    'H03_intake_hiss': (HOLLIS, 'Sss—!', 'A sharp, alarmed breath sucked in through the teeth, a bright hiss, no voice.'),
    'H05_yowl': (HOLLIS, 'Mrrrraaaaooww!', 'An explosive, furious yowl like an outraged cat, swooping very high then down. Adult, never cute.'),
    'M01_chitter_giggle': (MOSH, 'Heh-heh-heh-heh-heh-heh-heh!', 'A fast, mischievous chittering giggle in short staccato bursts, scheming and delighted.'),
    'M04_hum_raw': (MOSH, 'Mm, mm, mm, mmmm.', 'Four short closed-mouth hummed notes, low and bouncy, sneaky, lips closed, no words.'),
    'M05_gulp': (MOSH, '*gulp* —eep.', 'A dry nervous throat gulp of someone just caught, ending in a tiny crack of the voice. Adult, not a squeak.'),
}


def main():
    want = sys.argv[2:]
    items = {k: v for k, v in ITEMS.items() if not want or any(k.startswith(w) for w in want)}
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    tts = Qwen3TTSModel.from_pretrained(WEIGHTS, device_map=DEV, dtype=torch.bfloat16, attn_implementation='sdpa')
    print(f'loaded in {time.time()-t0:.0f}s defaults={tts.generate_defaults}', flush=True)
    try:
        for name, (voice, text, note) in items.items():
            instruct = f'{voice} {note}'
            for seed in SEEDS:
                dest = os.path.join(OUT, f'{name}_s{seed}.wav')
                if os.path.exists(dest):
                    continue
                torch.manual_seed(seed); torch.cuda.manual_seed_all(seed); np.random.seed(seed)
                t1 = time.time()
                wavs, sr = tts.generate_voice_design(text=text, instruct=instruct, language='English', **GEN)
                sf.write(dest, wavs[0], sr)
                meta = dict(take=os.path.basename(dest), item=name, seed=seed, text=text, instruct=instruct,
                            bible_voice_design_text=voice, delivery_note=note, language='English', settings=GEN,
                            dtype='bfloat16', attn='sdpa', device=DEV, sample_rate=sr,
                            model='Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign@5ecdb673', code='qwen-tts 0.1.1',
                            reference_audio=None, render_s=round(time.time() - t1, 1),
                            made=time.strftime('%Y-%m-%d %H:%M:%S'), task='JAY-78')
                json.dump(meta, open(dest[:-4] + '.json', 'w'), indent=1)
                with open(os.path.join(OUT, 'takes.jsonl'), 'a') as fh:
                    fh.write(json.dumps(meta) + '\n')
                print(f'ok {dest} {len(wavs[0])/sr:.2f}s audio, {meta["render_s"]}s', flush=True)
    finally:
        del tts
        torch.cuda.empty_cache()
    print('VOICE DONE', flush=True)


if __name__ == '__main__':
    main()
