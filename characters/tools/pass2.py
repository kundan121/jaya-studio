r"""Model-sheet pass 2 for one lead (JAY-16). Run with D:\studio_media\envs\comfy\python.exe -I.
usage: pass2.py <hollis|mosh> <port> <set> [--takes N] [--plan]
sets:  test   three expressions from the head reference (framing / face check)
       expr   16 expressions, head-and-shoulders, from the head reference
       mouth  8 mouth shapes, from the head reference
       turn   turnaround: front, 3/4, side, back (N takes each, default 2)
       extra  pose fixes + hands
       all    test, expr, mouth, turn, extra in that order
Why pass 2: pass 1 let the model pick its own framing (many 'close-ups' came out full-body) and the hex-quoted
colour lock pushed Hollis's cardigan toward emerald. Here expressions and mouths use a head-and-shoulders crop of the
approved pick as the source, so framing and head size stay fixed; Hollis's turnaround uses a bottom-padded copy of the
pick so legs and feet can be drawn; and the colour lock is descriptive, not a hex code.
Nothing is overwritten. Takes are named <who>_<view>__v2_s<seed>.png; every seed + setting goes to sheets/log.jsonl.
Re-running skips views that already have enough takes.
"""
import argparse
import glob
import subprocess
import sys

EDIT = r"D:\youtube_channel\characters\tools\edit_view2.py"

EXPR = [
    ("expr_00_happy", "Happy: a warm open-mouth smile, bright eyes"),
    ("expr_01_sad", "Sad: eyes downcast and glossy, ears drooping a little, mouth turned down"),
    ("expr_02_angry", "Angry: brows pulled down hard, narrowed glaring eyes, teeth slightly bared, ears pinned back"),
    ("expr_03_surprised", "Surprised: wide eyes with small pupils, a small round open mouth, ears straight up"),
    ("expr_04_scared", "Scared: wide eyes with tiny pupils, mouth open in a gasp, ears flattened"),
    ("expr_05_smug", "Smug: half-lidded eyes, a closed-mouth smirk, chin slightly raised"),
    ("expr_06_embarrassed", "Embarrassed: eyes glancing away, a small sheepish smile, ears slightly down"),
    ("expr_07_bored", "Bored: half-lidded flat eyes, mouth a flat line, no emotion"),
    ("expr_08_sleepy", "Sleepy: eyes nearly closed, a small yawn, relaxed drooping face"),
    ("expr_09_excited", "Excited: wide sparkling eyes, a big open smile, ears perked"),
    ("expr_10_confused", "Confused: one brow raised, head tilted slightly, mouth a little open"),
    ("expr_11_disgusted", "Disgusted: nose wrinkled, mouth curled down, eyes squinting"),
    ("expr_12_determined", "Determined: steady focused eyes, brows level and low, jaw set, a firm closed mouth"),
    ("expr_13_smirking", "Smirking: a sly lopsided grin, eyes narrowed and looking to the side"),
    ("expr_14_crying", "Crying: tears running down both cheeks, mouth trembling, eyes scrunched"),
    ("expr_15_laughing", "Laughing hard: eyes squeezed shut, mouth wide open, head tipped back slightly"),
]
MOUTH = [
    ("mouth_closed", "mouth closed with the lips together, relaxed neutral face"),
    ("mouth_A-open", "mouth open wide with the jaw dropped, tongue visible"),
    ("mouth_E-wide", "mouth stretched wide and flat, showing the teeth in a broad grin"),
    ("mouth_O-round", "the mouth shaped into a small round 'O' like saying the word oh, the lips pushed forward into a circle, the rest of the face relaxed"),  # 19:00 UTC: first takes were a plain small smile
    ("mouth_M-pressed", "lips pressed firmly together in a tight flat line"),
    ("mouth_F-teeth", "upper teeth resting on the lower lip"),
    ("mouth_L-tongue", "mouth slightly open with the tongue tip raised behind the upper teeth"),
    ("mouth_rest-smile", "a gentle relaxed closed-mouth smile"),
]
TURN = [
    ("turn_front", "Front view: the character faces the camera straight on, body and head symmetrical, feet together"),
    ("turn_34", "Three-quarter view: body and head both turned about 45 degrees toward the right edge of the image, face in three-quarter profile"),
    ("turn_side", "Side view: the character faces the right edge of the image, body and head in full profile with only one eye visible"),
    ("turn_back", "Back view: the character faces away from the camera, seen from directly behind"),
]

LEAD = {
    "hollis": dict(
        dn=0.75,  # denoise for head-reference jobs: 0.60 barely changes the face, 0.75 gives a clear expression and keeps framing/colour (sweep 2026-11-30)
        # 1 Dec 2026: stripe-free redesign (user: follow Story Bible 3.1, "one warm single tone, no stripes, patches or tuxedo markings").
        # Every source below is derived from master_nostripes/ (the approved pick with the stripes removed), not from the pick.
        keep="Keep the exact same cat character: same face shape, same lime-green eyes with slit pupils and a thin black eyeliner wing (the iris colour must not get paler or greyer), same plain oatmeal-tan fur in one even tone with no stripes, no spots, no rings and no markings anywhere on the face, ears, neck, hands, feet or tail, same white collared shirt, same dark forest-green open cardigan with ribbed hem and cuffs, same dark trousers, same painterly 2D style, plain light grey background.",
        lock="Colour lock: keep the cardigan the same muted dark forest green as the input image, with the same soft lighter highlights. Do not make it bluer, brighter or more saturated, and do not recolour anything.",
        neg="blurry, text, letters, writing, watermark, extra limbs, deformed hands, different outfit, different colours, oversaturated, neon, stripes, tabby markings, spots, rings on the tail, dark tail tip, dark ear tips, patches, two-tone fur, extra eyes",
        turn_src="full",
        turn_base="Full body character turnaround, whole body from the ears to the bare feet in frame, standing relaxed with arms at the sides, neutral expression, bare cat feet, the long plain oatmeal-tan tail with no rings visible curving out to one side.",
        extra=[
            ("pose_00_running", "full", "Full body, running toward the left of the image, bare feet, tail streaming behind, mid-stride with one foot off the ground."),
            ("hands", "master", "Close-up reference of only the character's two hands filling the frame: one open palm facing the viewer with fingers spread, one clenched fist, smooth plain tan hands with no stripes and no claws, no face and no body, plain light grey background."),
        ],
    ),
    "mosh": dict(
        dn=0.80,  # provisional until the Mosh sweep (0.65 / 0.80) is reviewed
        keep="Keep the exact same raccoon character: same round face, same symmetrical black bandit mask with cream markings, same warm grey fur, same oversized mustard hoodie with the hood down, drawstrings and pushed-up sleeves, same bare feet, same ringed tail, same painterly 2D style, plain light grey background.",
        lock="Colour lock: keep the hoodie the same muted mustard yellow (#ECB358) as the input image, not brighter, not neon, not more saturated, and do not recolour anything.",
        turn_src="pick",
        turn_base="Full body character turnaround, whole body from the ears to the bare feet in frame, standing relaxed with arms at the sides, neutral expression, the big ringed tail visible.",
        extra=[
            ("pose_02_falling", "pick", "Full body, tumbling backwards through the air with arms flung up, head and body connected naturally, hoodie and tail flying, tail visible."),
            ("hands", "pick", "Close-up reference of only the character's two hands filling the frame: one open palm facing the viewer with fingers spread, one clenched fist, dark grey fur-covered hands with small claws, no face and no body, plain light grey background."),
        ],
    ),
}


# ---- pass 3: pose re-rolls (added 2026-11-30) -------------------------------------------------------------------
# Why: pass-1 poses came from the knee-cut pick, so several were cropped at the thighs; Hollis's falling and slipping
# poses had black shoes (she is barefoot, locked); the slipping prompt itself asked for a banana peel (a prop that would
# leak into training captions); 'shrugging' and 'facepalming' did not read. Poses now start from the full-body source
# (Hollis: the bottom-padded full ref; Mosh: the pick), carry no props except the ones a pose needs (a plain box), and the
# lying pose starts from a wide canvas (refs/<lead>_land_ref.png, made by mk_land_ref.py) so the figure fills the frame.
FULLBODY = "Full body, the whole body from the ears to the feet inside the frame: "
FEET = {"hollis": " She is barefoot: bare cat feet, no shoes and no socks. Her hands and bare feet are smooth plain tan with no stripes and no fur.", "mosh": ""}
# (tag, source, description, takes); source 'turn' = the lead's turnaround source, 'land' = refs/<lead>_land_ref.png (wide canvas)
POSES = {
    "hollis": [
        ("pose_02_falling", "turn", "falling over backwards, the body tilted about 45 degrees, both arms flung up and out, one foot kicked high, mouth open in alarm, the tail flailing.", 2),
        ("pose_03_slipping", "turn", "slipping on a smooth floor, one foot skidding far forward and the other knee bent, leaning back off balance with both arms flung out, a startled face. Nothing on the floor.", 2),
        ("pose_05_pointing", "turn", "standing and pointing one arm straight at the viewer with a stern accusing look, the other hand on her hip.", 2),
        # 18:57 UTC review: shrug take b had four eyes (head tipped up) and take a cropped the feet -> n=4 asks for two more, head level
        ("pose_06_shrugging", "turn", "standing with both shoulders raised and both palms turned up in a clear shrug, head level and facing the viewer, eyebrows raised, a small flat mouth, the whole body including both bare feet inside the frame.", 4),
        ("pose_07_facepalming", "turn", "standing with one hand pressed flat over her face in a facepalm, head bowed, shoulders slumped.", 2),
        # 18:57 UTC review: the pass-1 sitting take had furry striped feet; feet are smooth plain tan
        ("pose_09_sitting", "turn", "sitting upright on a plain wooden chair, knees together, both bare feet flat on the floor, hands resting on her lap, a calm look.", 2),
        ("pose_08_carrying", "turn", "standing and carrying a plain brown cardboard box with no markings and no text in both arms in front of her.", 2),
        ("pose_10_lying", "land", "Wide landscape image. Lying on her side on the floor propped up on one elbow, legs stretched out, relaxed, looking at the viewer, the tail curled on the floor.", 2),
        ("pose_11_celebrating", "turn", "standing with both arms raised high and both fists clenched in celebration, a big happy open-mouth smile, the tail up.", 2),
        # 1 Dec 2026 redesign: the pass-1 jumping and sneaking takes were striped, so both are re-made
        ("pose_01_jumping", "turn", "jumping straight up into the air with both knees bent and both arms raised, both bare feet clear of the floor, the tail up, a startled wide-eyed look.", 2),
        ("pose_04_sneaking", "turn", "creeping forward on tiptoe, hunched slightly with knees bent and one bare foot raised mid-step, one finger held up to her lips, glancing back over her shoulder with a wary, sly look.", 2),
    ],
    "mosh": [
        ("pose_03_slipping", "turn", "slipping on a smooth floor, one foot skidding far forward, leaning back off balance with both arms flung out, a startled face. Nothing on the floor.", 2),
        ("pose_06_shrugging", "turn", "standing with both shoulders raised and both palms turned up in a clear shrug, head tilted, eyebrows raised, a cheeky smirk.", 2),
        ("pose_07_facepalming", "turn", "standing with one hand pressed flat over his face in a facepalm, head bowed, shoulders slumped.", 2),
        ("pose_08_carrying", "turn", "standing and carrying a plain brown cardboard box with no markings and no text in both arms in front of him, a happy grin.", 1),
        ("pose_10_lying", "land", "Wide landscape image. Lying on his side on the floor propped up on one elbow, legs stretched out, relaxed, looking at the viewer, the tail curled on the floor.", 2),
        # 18:57 UTC review: falling a/b read as flying (horizontal); ask for a clear backwards fall, body about 45 degrees
        ("pose_02_falling", "turn", "falling over backwards, the body tilted about 45 degrees and not horizontal, both arms flung up and out, one leg kicked high, mouth open in alarm, the tail flailing.", 4),
        # 18:30 UTC: the pass-1 sneaking take reads as a cheerful stride
        ("pose_04_sneaking", "turn", "creeping forward on tiptoe, hunched over with knees bent and one foot raised mid-step, one finger held up to his lips, glancing back over his shoulder with a wary, sly look.", 2),
    ],
}


# Stronger three-quarter prompt (added 17:30 UTC): Mosh's first two 3/4 takes kept a frontal body with only the head turned.
STRONG34 = ("Three-quarter view from the front-right: the whole body is rotated about 45 degrees to the right, so the near shoulder and the near side of "
            "the belly are closer to the camera and the far arm is partly hidden behind the body; both feet point toward the right edge of the image; "
            "the head is turned the same way, in three-quarter profile with the far eye smaller and the muzzle pointing right.")


# Clearer wording for expression views whose first take read badly (added 17:35 UTC). Used by the 'again' set with --views,
# and --takes = existing takes + new ones (e.g. 3 when one exists and two more are wanted).
EXPR_FIX = {
    "hollis": {
        "expr_06_embarrassed": "Embarrassed: eyes glancing to the side, a small sheepish closed-mouth smile, both ears slightly lowered and symmetric",
        "expr_08_sleepy": "Sleepy: both eyes closed, a wide yawn with the mouth open, the head tilted a little, a relaxed face",
        # 18:25 UTC: take a had one ear flopped sideways (asymmetric); take a of determined read as a pleasant smile
        "expr_01_sad": "Sad: eyes downcast and glossy, brows tilted up in the middle, both ears laid flat and low against the head and exactly alike on both sides, no folded ear tips, the mouth turned down in a small frown",
        # 18:57 UTC review: take a of surprised lost the lime iris (white eyes with black dots)
        "expr_03_surprised": "Surprised: very wide eyes with the pale lime-green iris still clearly visible around a small black pupil, a small round open mouth, both ears upright",
        "expr_12_determined": "Determined: brows pulled low and level, narrowed eyes fixed straight ahead, lips pressed into a firm flat line, no smile, jaw set, both ears upright",
        # 1 Dec 2026 (stripe-free rebuild review): take a of laughing was a closed-mouth smile like happy; take a of sleepy read as a smirk
        "expr_15_laughing": "Laughing hard: both eyes squeezed shut, the mouth wide open in a big belly laugh showing the tongue, the head tipped back a little, cheeks pushed up",
    },
    "mosh": {
        "expr_08_sleepy": "Sleepy: both eyes closed, a wide yawn with the mouth open, the head tilted a little, a relaxed face",
        # 18:25 UTC: take a of laughing was the same toothy grin as happy and smirking
        "expr_15_laughing": "Laughing hard: both eyes squeezed shut, the mouth wide open in a big belly laugh showing the tongue, the head tipped back a little, cheeks pushed up",
    },
}


def jobs_for(who, which, takes):
    c = LEAD[who]
    keep, lock = c["keep"], c["lock"]
    head = "Head and shoulders portrait, front view, same framing and head size as the input image. "
    J = {}
    J["test"] = [(t, "head", f"{head}Expression: {d}. {keep} {lock}", 1) for t, d in EXPR if t in ("expr_00_happy", "expr_02_angry", "expr_03_surprised")]
    J["expr"] = [(t, "head", f"{head}Expression: {d}. {keep} {lock}", 1) for t, d in EXPR]
    J["mouth"] = [(t, "head", f"{head}Eyes looking at the viewer, mouth shape: {d}. {keep} {lock}", 1) for t, d in MOUTH]
    J["turn"] = [(t, c["turn_src"], f"{c['turn_base']} {d}. {keep} {lock}", takes) for t, d in TURN]
    J["extra"] = [(t, s, f"{p} {keep} {lock}", takes) for t, s, p in c["extra"]]
    J["poses"] = [(t, "land" if s == "land" else c["turn_src"], f"{FULLBODY}{d}{FEET[who]} {keep} {lock}", n) for t, s, d, n in POSES[who]]
    J["t34"] = [("turn_34", c["turn_src"], f"{c['turn_base']} {STRONG34} {keep} {lock}", takes)]  # use with --takes <existing + new>, e.g. 5 when 2 exist
    J["again"] = [(t, "head", f"{head}Expression: {EXPR_FIX[who].get(t, d)}. {keep} {lock}", takes) for t, d in EXPR] + [
        (t, "head", f"{head}Eyes looking at the viewer, mouth shape: {d}. {keep} {lock}", takes) for t, d in MOUTH
    ]  # extra takes of chosen expression / mouth views: always pass --views and --takes
    order = ["test", "expr", "mouth", "turn", "extra"] if which == "all" else ["expr", "mouth"] if which == "head" else [which]
    out = []
    for k in order:
        out += J[k]
    return out


def have(who, tag):
    return len(glob.glob(rf"D:\youtube_channel\characters\{who}\sheets\{who}_{tag}__v2_s*.png"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("who", choices=LEAD)
    ap.add_argument("port", type=int)
    ap.add_argument("which", choices=["test", "expr", "mouth", "head", "turn", "extra", "poses", "t34", "again", "all"])
    ap.add_argument("--takes", type=int, default=2)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--views", default="", help="comma-separated tags: only queue these views (used to split a set across both GPUs)")
    a = ap.parse_args()
    jobs = jobs_for(a.who, a.which, a.takes)
    seen = set()
    todo = []
    for tag, src, instr, n in jobs:
        if tag in seen:
            continue  # 'all' repeats the test views inside expr
        seen.add(tag)
        if a.views and tag not in a.views.split(","):
            continue
        todo.append((tag, src, instr, n))
    print(f"{a.who}: {len(todo)} views queued ({a.which})", flush=True)
    for tag, src, instr, n in todo:
        for k in range(max(0, n - have(a.who, tag))):
            if a.plan:
                print(f"  {tag} [{src}] {instr[:140]}...")
                continue
            extra = ["--denoise", str(LEAD[a.who]["dn"])] if src == "head" else []
            if "neg" in LEAD[a.who]:
                extra += ["--neg", LEAD[a.who]["neg"]]
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", EDIT, a.who, f"{tag}__v2", instr, "--port", str(a.port), "--src", src] + extra, capture_output=True, text=True, timeout=1800)
            last = [ln for ln in r.stdout.strip().splitlines() if ln.strip()]
            print(f"{tag} take: rc={r.returncode} {last[-1] if last else ''} {r.stderr[-200:] if r.returncode else ''}", flush=True)
    print("pass2 done", flush=True)
