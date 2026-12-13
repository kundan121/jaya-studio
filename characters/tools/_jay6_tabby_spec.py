"""JAY-6 (7 Dec 2026): write the upload spec for the archived Hollis tabby sheets (30 Nov 2026 set). Usage: <python> -I _jay6_tabby_spec.py <out.json>"""
import json, sys
A = "D:/youtube_channel/characters/hollis/_archive_v1_tabby/model_sheet"
items = [
    ("tabby_1_turnaround", "hollis_1_turnaround.jpg", "Hollis WITH stripes: sheet 1 of 5, turnaround (30 Nov draft set, archived)"),
    ("tabby_2_expressions", "hollis_2_expressions.jpg", "Hollis WITH stripes: sheet 2 of 5, 16 expressions (30 Nov draft set, archived)"),
    ("tabby_3_poses", "hollis_3_poses.jpg", "Hollis WITH stripes: sheet 3 of 5, 12 poses (30 Nov draft set, archived)"),
    ("tabby_4_hands_mouths", "hollis_4_hands_mouths.jpg", "Hollis WITH stripes: sheet 4 of 5, hands and mouths (30 Nov draft set, archived)"),
    ("tabby_5_dos_donts", "hollis_5_dos_donts.jpg", "Hollis WITH stripes: sheet 5 of 5, do and don't (30 Nov draft set, archived)"),
]
json.dump([dict(key=k, path=f"{A}/{f}", title=t, summary="The tabby Hollis set from 30 Nov 2026 (41 chosen views), proposed for restoring after the owner's 6 Dec answer 'Keep the stripes'.") for k, f, t in items],
          open(sys.argv[1], "w", encoding="utf-8"), indent=1)
print("spec written")
