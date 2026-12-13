r"""JAY-168 (13 Dec 2026): M-O2d wording test. The Art Director's wording answered "yes" on the v2d e2 s700401 frame,
which clearly shows bare shaggy fur upper arms. Asks the full check-5 set (same as QA) with M-O2d replaced by each
variant, on the Mosh crop of the positive (should be "no") and negative (should be "yes") frame, 2 runs each.
Read-only; prints and writes logs\continuity_qa\sleeve_wording_test.jsonl.
Run: D:\studio_media\envs\comfy\python.exe -I sleeve_wording_test.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import vlm

POS = r'D:\studio_media\tmp\kfqa\v3_sleeves\pos_kf_s700401_v2d2_00001_.png'
NEG = r'D:\studio_media\tmp\kfqa\v3_sleeves\neg_kf_s700401_v2c16_00001_.png'
BOX = {'pos': (798, 138, 798 + 579, 138 + 749), 'neg': None}   # QA box (x, y, w, h) of the positive; neg uses its own
VARIANTS = {
    'AD_v1': "Do the hoodie sleeves cover his upper arms down to at least the forearm (pushed up to the forearm is fine), with no bare or furry upper arms?",
    'V2': "Is the area between each shoulder and elbow covered by the mustard hoodie fabric (no grey fur visible between the shoulder and the elbow)?",
    'V3': "Are the hoodie sleeves long sleeves that reach at least to the elbow (not short sleeves showing bare fur on the upper arms)?",
}
OUT = r'D:\studio_media\logs\continuity_qa\sleeve_wording_test.jsonl'


def qa_box(name):
    rep = rf'D:\studio_media\logs\continuity_qa\shots\KFQA__v3_sleeves__{name}__mosh.json'
    return None


def main():
    base = vlm.load_questions('mosh')['check5']
    rows = json.load(open(r'D:\youtube_channel\pipeline\continuity_qa\questions\mosh.json', encoding='utf-8'))
    sc = [json.loads(l) for l in open(r'D:\studio_media\logs\lora\sleeves_m_o2d_scores.jsonl', encoding='utf-8-sig') if l.strip()]
    boxes = {r['model'].split('_')[0]: r['bbox'] for r in sc if r['lead'] == 'mosh'}
    imgs = {}
    for k, p in (('pos', POS), ('neg', NEG)):
        x, y, w, h = boxes[k]
        imgs[k] = Image.open(p).convert('RGB').crop((x, y, x + w, y + h))
    with open(OUT, 'a', encoding='utf-8') as f:
        for vk, vq in VARIANTS.items():
            qs = [dict(q, q=vq) if q['id'] == 'M-O2d' else q for q in base]
            for k, im in imgs.items():
                for run in (1, 2):
                    ans, _ = vlm.questions(im, 'Mosh, a raccoon man', qs)
                    a = ans.get('M-O2d', {})
                    rec = {'variant': vk, 'frame': k, 'run': run, 'answer': a.get('answer'), 'why': a.get('why')}
                    print(json.dumps(rec), flush=True)
                    f.write(json.dumps(rec) + '\n')


if __name__ == '__main__':
    main()
