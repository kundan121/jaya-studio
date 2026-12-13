"""Throwaway: build a layout-test selection (best available take per view) and render all five sheets to review/layout_test/.
Never writes sheets/selected.json."""
import glob, json, os, sys
sys.path.insert(0, r"D:\youtube_channel\characters\tools")
import mk_pick as mp, mk_sheets as ms
who = sys.argv[1]
D = rf"D:\youtube_channel\characters\{who}"
real = json.load(open(rf"{D}\sheets\selected.json", encoding="utf-8"))
views = [k for k, _ in ms.TURN] + ms.EXPR + ms.POSE + ["hands"] + ms.MOUTH
sel = {}
for v in views:
    if v in real:
        sel[v] = real[v]; continue
    c = mp.candidates(who, v, False)
    if not c:
        c = mp.candidates(who, v, True)
    if not c:
        print("NO CANDIDATE", v); continue
    last = list(c.values())[-1]
    sel[v] = os.path.basename(last)
rows = json.load(open(rf"{D}\review\palette_stats.json", encoding="utf-8"))["rows"]
bad = sorted([r for r in rows if r["fail"] and r["kind"] in ("rr", "pass1")], key=lambda r: -r["dE"])
sel["_dos"] = [["turn_front", "Right: approved colours, symmetric face, bare feet"], ["expr_02_angry", "Right: head and shoulders, same face, same colours"], ["pose_00_running", "Right: full body in frame"], ["hands", "Right: five digits, fur colour"]]
sel["_donts"] = [[b["file"], f"Wrong: colour drift, dE {b['dE']:.0f} from the approved hoodie or cardigan"] for b in bad[:4]]
os.makedirs(rf"{D}\review\layout_test", exist_ok=True)
tp = rf"{D}\review\layout_test\selected_test.json"
json.dump(sel, open(tp, "w", encoding="utf-8"), indent=1)
print(len(sel), "entries")
