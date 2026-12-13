"""Validate a Channel A premise registry (Story Bible section 5 rules).

Usage: python -I check_premise_registry.py <registry.csv> [--blocklist <file>]

Checks:
  - required columns present, ids unique
  - outcome / winner codes valid and consistent with each other
  - no (situation, outcome) pair repeats
  - no outcome pattern twice in a row (by id order)
  - house rule numbers unique and new_element unique
  - running scoreboard recomputes to score_after_H_M_House
  - Hollis vs Mosh tally gap never exceeds 3
  - premise reuse: same situation+prize text not reused within 8 weeks
  - optional blocklist: no blocklisted term (case-insensitive) in any field
Exit code 0 = valid, 1 = problems found.
"""
import csv
import sys

OUTCOMES = {
    "UR": {"H", "M"},        # underdog reversal
    "PW": {"H", "M"},        # pyrrhic win
    "HV": {"H", "M"},        # hollow victory
    "BL": {"HOUSE"},         # both lose
    "TP": {"HOUSE"},         # third party wins
    "TU": {"BOTH"},          # team-up win
}
REQUIRED = ["id", "situation", "outcome", "winner", "new_element",
            "house_rule_broken", "score_after_H_M_House", "planned_week", "prize"]
MAX_GAP = 3
REUSE_WEEKS = 8


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    path = argv[1]
    blocklist = []
    if "--blocklist" in argv:
        with open(argv[argv.index("--blocklist") + 1], encoding="utf-8") as f:
            blocklist = [l.strip().lower() for l in f if l.strip() and not l.startswith("#")]

    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    errors = []
    missing = [c for c in REQUIRED if c not in (rows[0].keys() if rows else [])]
    if missing:
        print(f"FAIL missing columns: {missing}")
        return 1

    ids, pairs, rules, elements = set(), {}, {}, {}
    h = m = house = 0
    prev_outcome = None
    for r in rows:
        rid = r["id"]
        if rid in ids:
            errors.append(f"{rid}: duplicate id")
        ids.add(rid)
        o, w = r["outcome"], r["winner"]
        if o not in OUTCOMES:
            errors.append(f"{rid}: unknown outcome {o}")
        elif w not in OUTCOMES[o]:
            errors.append(f"{rid}: winner {w} not allowed for outcome {o}")
        pair = (r["situation"], o)
        if pair in pairs:
            errors.append(f"{rid}: situation+outcome {pair} repeats {pairs[pair]}")
        pairs[pair] = rid
        if prev_outcome == o:
            errors.append(f"{rid}: outcome {o} twice in a row")
        prev_outcome = o
        rule = r["house_rule_broken"]
        if rule in rules:
            errors.append(f"{rid}: house rule #{rule} already broken in {rules[rule]}")
        rules[rule] = rid
        el = r["new_element"].strip().lower()
        if el in elements:
            errors.append(f"{rid}: new element repeats {elements[el]}")
        elements[el] = rid
        if w == "H":
            h += 1
        elif w == "M":
            m += 1
        elif w == "BOTH":
            h += 1
            m += 1
        else:
            house += 1
        if abs(h - m) > MAX_GAP:
            errors.append(f"{rid}: Hollis/Mosh gap {h}-{m} exceeds {MAX_GAP}")
        expected = f"{h}-{m}-{house}"
        if r["score_after_H_M_House"] != expected:
            errors.append(f"{rid}: score {r['score_after_H_M_House']} != recomputed {expected}")
        text = " ".join(v for v in r.values() if v).lower()
        for term in blocklist:
            if term in text:
                errors.append(f"{rid}: blocklisted term '{term}'")

    seen = {}
    for r in rows:
        key = (r["situation"], r["prize"].strip().lower())
        wk = int(r["planned_week"])
        if key in seen and wk - seen[key] < REUSE_WEEKS:
            errors.append(f"{r['id']}: premise reused within {REUSE_WEEKS} weeks")
        seen[key] = wk

    for e in errors:
        print("FAIL", e)
    counts = {}
    for r in rows:
        counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    print(f"{len(rows)} premises; outcomes {counts}; final score H-M-House {h}-{m}-{house}")
    print("OK" if not errors else f"{len(errors)} problem(s)")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
