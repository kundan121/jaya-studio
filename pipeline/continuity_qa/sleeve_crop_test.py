r"""JAY-168 (13 Dec 2026): second M-O2d probe. One standalone question (not inside the check-5 set) on (a) the Mosh
crop and (b) a tight crop of his torso and arms (top 15-60 % of the Mosh box, upscaled 2x), pos/neg frames, 2 runs.
Read-only. Run: D:\studio_media\envs\comfy\python.exe -I sleeve_crop_test.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import vlm

FR = {'pos': r'D:\studio_media\tmp\kfqa\v3_sleeves\pos_kf_s700401_v2d2_00001_.png',
      'neg': r'D:\studio_media\tmp\kfqa\v3_sleeves\neg_kf_s700401_v2c16_00001_.png'}
Q = ("Look at Mosh's arms between the shoulder and the elbow, on both sides. Is that part of each arm covered by the "
     "mustard hoodie fabric, or is grey fur showing there? Answer 'fabric' only if no grey fur shows between the shoulder "
     "and the elbow on either arm.")
SCHEMA = {"type": "object", "properties": {"why": {"type": "string"}, "upper_arms": {"type": "string", "enum": ["fabric", "fur"]}},
          "required": ["why", "upper_arms"]}


def main():
    sc = [json.loads(l) for l in open(r'D:\studio_media\logs\lora\sleeves_m_o2d_scores.jsonl', encoding='utf-8-sig') if l.strip()]
    boxes = {r['model'].split('_')[0]: r['bbox'] for r in sc if r['lead'] == 'mosh'}
    for k, p in FR.items():
        x, y, w, h = boxes[k]
        im = Image.open(p).convert('RGB')
        crops = {'mosh': im.crop((x, y, x + w, y + h))}
        t = im.crop((x, y + int(.15 * h), x + w, y + int(.60 * h)))
        crops['arms2x'] = t.resize((t.width * 2, t.height * 2), Image.LANCZOS)
        for ck, c in crops.items():
            for run in (1, 2):
                r, _ = vlm.ask(c, f"This image shows Mosh, a raccoon man. {Q}", SCHEMA)
                print(json.dumps({'frame': k, 'crop': ck, 'run': run, **(r if isinstance(r, dict) else {'raw': str(r)[:200]})}), flush=True)


if __name__ == '__main__':
    main()
