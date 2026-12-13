r"""Hollis stripe-free master candidates (JAY-16, 1 Dec 2026). Run with D:\studio_media\envs\comfy\python.exe -I -X utf8.
usage: hollis_nostripes_master.py <port> <n_takes>

Why: the user picked concept c036 (tabby stripes on the head and tail), then on 1 Dec 2026 chose to follow the Channel A Story Bible
section 3.1 ("one warm single tone, no stripes, patches or tuxedo markings"). This edits the approved pick, never modifying it, to
remove every stripe, spot and dark marking, and keep everything else. Candidates land in sheets/ as
hollis_master_nostripe_s<seed>.png; seed + settings go to sheets/log.jsonl (edit_view2.py). The chosen one is promoted to
master_nostripes/ by hand, with its checksum.
"""
import subprocess
import sys

EDIT = r"D:\youtube_channel\characters\tools\edit_view2.py"

INSTR = (
    "Remove every stripe, spot and dark marking from this cat character. All of her fur becomes one plain, smooth, even, warm oatmeal-tan "
    "colour, the same tan as the fur on her arms and hands: the forehead, cheeks, face, neck, outer ears and the whole tail. The tail has "
    "no rings, no stripes and no dark tip: it is plain oatmeal-tan from the base to the tip. The ears have plain tan outer edges and tips "
    "and keep their blush-pink inner ears. Keep everything else exactly the same: the same pale lime-green eyes with slit pupils and the "
    "same black eyeliner wings, the same pink nose and whiskers, the same calm closed-mouth smile, the same pose and framing, the same "
    "white collared shirt, the same dark forest-green open cardigan, the same black trousers, the same painterly 2D style and the same "
    "plain light grey background."
)
NEG = (
    "stripes, tabby markings, spots, rings on the tail, dark tail tip, dark ear tips, dark patches, two-tone fur, blurry, text, letters, "
    "writing, watermark, extra limbs, deformed hands, different outfit, different colours, oversaturated, neon"
)

# v2 (1 Dec 2026, 09:55 local): the first six candidates (INSTR above) all drifted the iris colour (best dE 3.4 but the one with the right face had dE 17:
# pale mint instead of the pick's lime), so a second round adds an explicit eye and expression lock.
INSTR2 = (
    INSTR
    + " Keep the eyes exactly as in the input image: the same large round eyes with vivid pale lime-green irises (not grey, not mint, not paler than "
    "the input), the same vertical slit pupils, and the same thin black eyeliner wing at each outer corner. Keep her expression exactly as in the "
    "input: calm, with a small closed mouth and only the faintest smile."
)

if __name__ == "__main__":
    port, n = int(sys.argv[1]), int(sys.argv[2])
    v2 = len(sys.argv) > 3 and sys.argv[3] == "v2"
    for k in range(n):
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", EDIT, "hollis", "master_nostripe" + ("2" if v2 else ""), INSTR2 if v2 else INSTR, "--port", str(port), "--src", "pick", "--neg", NEG],
                           capture_output=True, text=True, timeout=1800)
        last = [ln for ln in r.stdout.strip().splitlines() if ln.strip()]
        print(f"take {k + 1}/{n}: rc={r.returncode} {last[-1] if last else ''} {r.stderr[-300:] if r.returncode else ''}", flush=True)
    print("master candidates done", flush=True)
