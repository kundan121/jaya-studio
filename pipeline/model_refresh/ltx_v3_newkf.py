r"""JAY-9 (11 Dec 2026): re-run the round-2 LTX-2.5 two-character test (v3_two_chars, ltx25_distilled) from the new LoRA keyframe.
The old keyframe jay62/kf_both_start.png fails Continuity QA (Mosh's sleeves), so no v3 frame of any model could pass. The new one,
kf_s700306_h1_x (kf_two_chars.py: Edit-2511 + Hollis ws2-000012 @1.0 + Mosh final, cardigan line), passes checks 1-6 for both leads.
Everything else is video_tests_r2.py unchanged (same prompt, seeds, settings); only the keyframe, output prefix and take tag differ.
usage: python.exe -I ltx_v3_newkf.py --port 8197 [--seeds 620201,620202,620203] [--dry]
Output: D:\studio_media\output\r2_<port>\jay9_v3kf\v3_two_chars\ltx25_distilled_s<seed>_00001_.mp4 (take tag jay9_v3kf)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
NEW_KF = 'jay9/kf_both_lora_s700306.png'
KTAG = ''   # --kf <tag> (11 Dec): keyframe jay9/kf_both_lora_<tag>.png, outputs ..._<tag>_s<seed> (s700306 Mosh is 20 % too narrow, comment f72bc012)
if '--kf' in sys.argv:
    i = sys.argv.index('--kf'); KTAG = sys.argv[i + 1]; del sys.argv[i:i + 2]
    NEW_KF = f'jay9/kf_both_lora_{KTAG}.png'; KTAG = '_' + KTAG
src = open(os.path.join(HERE, 'video_tests_r2.py'), encoding='utf-8').read()
# --two (JAY-231, 13 Dec): the s700403cA clips grew a second, four-legged raccoon out of Mosh's floor tail on 2/3 seeds.
# The distilled model runs at CFG 1.0, so LNEG does nothing; add one positive line instead. Outputs get tag suffix 'two'.
if '--two' in sys.argv:
    sys.argv.remove('--two')
    _o = "'on the right shrugs with an innocent smile and slowly backs away. Both keep"
    assert src.count(_o) == 1, _o
    src = src.replace(_o, "'on the right shrugs with an innocent smile and slowly backs away. Only these two characters are in the hallway, "
                          "and the raccoon man\\'s ringed tail stays attached behind him. Both keep")
    KTAG += 'two'
for old, new in ((" 'both': 'jay62/kf_both_start.png'}", f" 'both': '{NEW_KF}'}}"),
                 ("f'jay83/{tid}/{mid}_s{seed}'", f"f'jay9_v3kf/{{tid}}/{{mid}}{KTAG}_s{{seed}}'"),
                 ("'--tag', 'video_r2'", "'--tag', 'jay9_v3kf'"),
                 ("f'{tid}__{mid}__{seed}.json'", f"f'{{tid}}__{{mid}}__{{seed}}__kf2{KTAG}.json'"),
                 ("'--note', f'seed={seed}'", f"'--note', f'seed={{seed}}; keyframe {NEW_KF}'")):
    assert src.count(old) == 1, old
    src = src.replace(old, new)
if '--full' in sys.argv:   # 1664x896 = keyframe width (928 high is not /64, stage 1 runs at half size) (Hollis is small at 1280x704); output names get _full
    sys.argv.remove('--full')
    for old, new in (('LW, LH, LN, LFPS = 1280, 704, 121, 24', 'LW, LH, LN, LFPS = 1664, 896, 121, 24'),
                     (f"f'jay9_v3kf/{{tid}}/{{mid}}{KTAG}_s{{seed}}'", f"f'jay9_v3kf/{{tid}}/{{mid}}_full{KTAG}_s{{seed}}'"),
                     (f"f'{{tid}}__{{mid}}__{{seed}}__kf2{KTAG}.json'", f"f'{{tid}}__{{mid}}__{{seed}}__kf2_full{KTAG}.json'"),
                     ("'--model', mid,", f"'--model', mid + '_full{KTAG}',")):
        assert src.count(old) == 1, old
        src = src.replace(old, new)
sys.argv = [sys.argv[0], '--only', 'ltx25_distilled', '--tests', 'v3_two_chars'] + sys.argv[1:]
exec(compile(src, os.path.join(HERE, 'video_tests_r2.py') + ' (v3 new keyframe)', 'exec'), {'__file__': os.path.join(HERE, 'video_tests_r2.py'), '__name__': '__main__'})
