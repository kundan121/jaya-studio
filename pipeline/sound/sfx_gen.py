"""JAY-78: generate E05 sound effects and the Bible prop/vocal sounds with MOSS-SoundEffect v2.0.
Each take's seed and settings go into <name>.json beside the WAV and into takes.jsonl.
usage: audio_sfx\\python.exe -I sfx_gen.py <cuda_index> [id_prefix ...]"""
import json, os, sys, time
os.environ.setdefault('TORCHDYNAMO_DISABLE', '1')   # README: avoids torch.compile/Triton trouble (Windows)
import soundfile as sf
import torch
from moss_soundeffect_v2 import MossSoundEffectPipeline

DEV = f'cuda:{sys.argv[1]}'
WEIGHTS = r'D:\studio_media\models\audio\moss_soundeffect_v2'
OUT = r'D:\studio_media\output\jay78\sfx'
SET = dict(num_inference_steps=100, cfg_scale=4.0, sigma_shift=5.0)   # model card recommended values
NEG = 'music, melody, singing, speech, words, talking, background noise, hum, low quality, distorted, clipping'
SEEDS = [7901, 7902, 7903]
CLOSE = 'Close-miked, dry, clean studio Foley recording in a small apartment, no music, no speech.'
# id: (seconds requested, prompt)
ITEMS = {
    # --- E05 effects named in the task ---
    'e05_pipe_knock_x1': (2.0, 'A single heavy metallic knock inside an old exposed hot-water pipe, one deep resonant clunk with a short metal ring and a small hiss of steam. ' + CLOSE),
    'e05_pipe_knock_x2': (2.5, 'Two heavy metallic knocks in quick succession inside an old hot-water pipe under a kitchen sink, clunk-clunk with a metal ring and a puff of steam. ' + CLOSE),
    'e05_pipe_dunk': (3.0, 'One huge booming DUNK from an old hot-water pipe, a deep violent water-hammer bang that rattles the pipe brackets, followed by a sharp jet of escaping steam. ' + CLOSE),
    'e05_shower_full': (6.0, 'A hot shower running at full strength in a small tiled bathroom, steady dense water spray hitting the tiles, even and continuous. ' + CLOSE),
    'e05_shower_weak': (5.0, 'A weak, sputtering shower running low on hot water in a small tiled bathroom, thin uneven spray and a faint gurgle in the pipe. ' + CLOSE),
    'e05_steam_hiss': (3.0, 'A soft continuous hiss of steam escaping from a pipe joint, airy and even. ' + CLOSE),
    'e05_tap_gush': (4.0, 'A single-lever kitchen tap flipped fully open, water gushes hard into a metal sink with splashing. ' + CLOSE),
    'e05_radiator_clank': (2.0, 'One loud metallic clank from an old cast-iron radiator in the next room, a single hollow bang with a short ring, slightly distant. No music.'),
    'e05_strike_sting': (1.5, 'A quick bright marker-pen swipe across a whiteboard with a crisp comedic whoosh, short and punchy. ' + CLOSE),
    # --- other E05 shot-list sounds (for the edit, JAY-81) ---
    'e05_frame_creak': (2.0, 'Wooden door frame creaking under strain as two people squeeze through at once. ' + CLOSE),
    'e05_cork_pop': (1.5, 'A loud comedic cork pop, like something stuck suddenly popping free. ' + CLOSE),
    'e05_muffin_pluff': (1.0, 'A soft muffin dropping into a plastic shower caddy full of bottles, a soft pluff with a tiny bottle clink. ' + CLOSE),
    'e05_door_click': (1.0, 'A bathroom door swinging shut with a soft latch click. ' + CLOSE),
    'e05_bottle_clinks': (2.0, 'Small plastic and glass toiletry bottles being lined up neatly on a bathroom shelf, little clinks and taps. ' + CLOSE),
    'e05_toothbrush_tok': (1.0, 'A plastic toothbrush handle jamming against the bottom edge of a wooden door, a single hollow tok. ' + CLOSE),
    'e05_belly_squeak': (1.0, 'A fur-covered body sliding on a smooth wooden floor, a short rubbery squeak. ' + CLOSE),
    'e05_floor_scrape': (1.5, 'Something being slowly dragged back under a door across a wooden floor, a soft scrape. ' + CLOSE),
    'e05_door_creak': (2.0, 'A wooden apartment door opening a crack with a short creak. ' + CLOSE),
    'e05_muffin_whoosh': (1.0, 'A small soft object thrown fast past the camera, a quick airy whoosh. ' + CLOSE),
    'e05_scamper': (2.0, 'Small clawed animal feet scampering fast down a wooden hallway. ' + CLOSE),
    'e05_sink_splash': (1.5, 'A muffin bouncing into a metal kitchen sink with a wet splash. ' + CLOSE),
    'e05_gurgle': (2.0, 'A thin gurgle of air and water in an old shower pipe. ' + CLOSE),
    'e05_runner_shhff': (1.5, 'A fabric hall runner rug sliding and bunching up on a wooden floor, a quick shhff. ' + CLOSE),
    'e05_paw_skid': (1.5, 'Paws skidding on a polished wooden floor, a short squealing skid. ' + CLOSE),
    'e05_fabric_smooth': (2.0, 'Hands smoothing and tugging a fabric rug straight on a wooden floor, soft brushing strokes. ' + CLOSE),
    'e05_door_shut_lock': (1.5, 'A bathroom door shutting firmly, then a small lock bolt clicking. ' + CLOSE),
    'e05_crank_squeak': (1.5, 'An old shower knob cranked hard all the way round, a sharp metal squeak. ' + CLOSE),
    'e05_teeth_chatter': (2.0, 'Teeth chattering fast from cold, a dry rapid clicking. ' + CLOSE),
    'e05_drip': (2.0, 'Water dripping from wet fur onto a tiled floor, a few slow drips. ' + CLOSE),
    'e05_soggy_crunch': (1.5, 'One big bite of a soggy wet muffin, a squelchy crunch. ' + CLOSE),
    'e05_marker_scritch': (1.0, 'A marker pen scratching one quick tally line on a whiteboard, a short scritch. ' + CLOSE),
    'e05_bottle_rattle': (1.5, 'A plastic shower caddy full of bottles shoved into someone\'s hands, a quick rattle. ' + CLOSE),
    'e05_headset_click': (1.0, 'A plastic headset being straightened with a small click. ' + CLOSE),
    'e05_pocket_rustle': (1.5, 'A hand pulling something out of a hoodie pocket, a soft cotton rustle. ' + CLOSE),
    'e05_floor_creaks': (2.0, 'Two separate creaks of old wooden floorboards as people step backwards. ' + CLOSE),
    'e05_thud': (1.0, 'Two bodies hitting a wooden door frame side by side, one dull thud. ' + CLOSE),
    # --- Bible section 6 prop sounds ---
    'H01_label_zip_click': (1.0, 'A handheld label maker printing: a quick ratchet zip of tape feeding out, ending in one crisp mechanical click. ' + CLOSE),
    'H04_teacup_clink': (1.0, 'A porcelain teacup set down on its saucer, one bright ceramic clink with a short ring. ' + CLOSE),
    'H06_tail_swish_x2': (1.0, 'Two very soft quick cloth whooshes a quarter of a second apart, like a furry tail flicking twice. ' + CLOSE),
    'M02_big_crunch': (1.0, 'One big crisp close-miked bite into a crunchy cracker. ' + CLOSE),
    'M03_rummage': (2.5, 'Rapid rhythmic rummaging through a box of tin cans, cutlery and plastic containers, rattling and clattering. ' + CLOSE),
    # --- Bible section 6 vocal sounds (MOSS versions, compared with the Qwen3-TTS takes) ---
    'H03_intake_hiss': (1.0, 'An adult woman sucks in a sharp, alarmed breath through clenched teeth, a bright short hiss. No words. ' + CLOSE),
    'H05_yowl': (2.0, 'An explosive, frustrated yowl from an adult woman blended with an angry cat yowl, rising sharply then falling, no words, not cute. ' + CLOSE),
    'M01_chitter_giggle': (2.0, 'A raccoon chittering blended with a warm adult man\'s mischievous giggle, fast staccato pulses, no words. ' + CLOSE),
    'M05_squeaky_gulp': (1.0, 'An adult man swallows nervously, a dry throat gulp ending in a small crack in his voice, no words. ' + CLOSE),
}


def main():
    want = sys.argv[2:]
    items = {k: v for k, v in ITEMS.items() if not want or any(k.startswith(w) for w in want)}
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    pipe = MossSoundEffectPipeline.from_pretrained(WEIGHTS, torch_dtype=torch.bfloat16, device=DEV)
    print(f'loaded in {time.time()-t0:.0f}s', flush=True)
    try:
        for name, (sec, prompt) in items.items():
            for seed in SEEDS:
                dest = os.path.join(OUT, f'{name}_s{seed}.wav')
                if os.path.exists(dest):
                    continue
                t1 = time.time()
                audio = pipe(prompt=prompt, seconds=sec, seed=seed, negative_prompt=NEG, progress_bar_cmd=lambda x, **k: x, **SET)
                # soundfile, not pipe.save_audio (torchaudio.save needs torchcodec, not installed)
                sf.write(dest, audio[0].float().cpu().numpy().T, pipe.sample_rate, subtype='PCM_24')
                meta = dict(take=os.path.basename(dest), item=name, seed=seed, seconds=sec, prompt=prompt, negative_prompt=NEG,
                            append_duration_suffix=True, settings=SET, dtype='bfloat16', device=DEV,
                            model='OpenMOSS-Team/MOSS-SoundEffect-v2.0@517659da', code='OpenMOSS/MOSS-TTS@6d24d68',
                            sample_rate=pipe.sample_rate, render_s=round(time.time() - t1, 1),
                            made=time.strftime('%Y-%m-%d %H:%M:%S'), task='JAY-78')
                json.dump(meta, open(dest[:-4] + '.json', 'w'), indent=1)
                with open(os.path.join(OUT, 'takes.jsonl'), 'a') as fh:
                    fh.write(json.dumps(meta) + '\n')
                print(f'ok {dest} {meta["render_s"]}s', flush=True)
    finally:
        del pipe
        torch.cuda.empty_cache()
    print('SFX DONE', flush=True)


if __name__ == '__main__':
    main()
