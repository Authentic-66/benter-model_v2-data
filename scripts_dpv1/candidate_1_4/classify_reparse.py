"""1.4: classify every change in reparse_identity.py *_detail.jsonl files (read-only).

  python -I classify_reparse.py <detail.jsonl> [...]

Kinds: final time recovered, distance recovered, W/P/S payout re-filed, no-Odds race
(runners load); anything else is printed as OTHER for a manual look.
"""
import json, sys, collections
for fn in sys.argv[1:]:
    races = 0; rf = collections.Counter(); ef = collections.Counter(); kinds = collections.Counter(); ex = collections.defaultdict(list); top = []
    for l in open(fn, encoding="utf-8"):
        d = json.loads(l)
        if d["detail"]["top"]: top.append((d["pdf"][-32:], list(d["detail"]["top"])))
        for r in d["detail"]["races"]:
            races += 1
            if r.get("only_in"): kinds["race only in one parse"] += 1; ex["race only in one parse"].append((d["track"], d["pdf"][-32:], r)); continue
            f = set(r["fields"])
            for k in f: rf[k] += 1
            eds = r.get("entry_diffs", [])
            for p, k, a, b in eds: ef[k] += 1
            rows_added = [e for e in eds if e[1] == "_row"]
            pay = {e[1] for e in eds} <= {"win_payout", "place_payout", "show_payout"} and eds
            if rows_added and all(e[1] == "_row" and e[2] == "absent" for e in eds) and f <= {"call_labels", "field_size", "warnings"}:
                k = "no-Odds race: runners load"
            elif pay and not (f - {"warnings"}):
                k = "W/P/S payout re-filed"
            elif not eds and f <= {"final_time"}:
                k = "final time recovered"
            elif not eds and f <= {"distance_yards"}:
                k = "distance recovered"
            elif not eds and f <= {"final_time", "distance_yards"}:
                k = "final time + distance"
            else:
                k = "OTHER"
            kinds[k] += 1
            if len(ex[k]) < 6: ex[k].append((d["track"], d["pdf"][-32:], r["race"], sorted(f), eds[:4]))
    print(f"===== {fn.split('/')[-1]}: races changed {races}")
    print("  kinds:", dict(kinds)); print("  race fields:", dict(rf)); print("  entry fields:", dict(ef)); print("  top-level:", top[:3])
    for k in ("OTHER", "W/P/S payout re-filed", "no-Odds race: runners load", "race only in one parse"):
        for e in ex.get(k, [])[:6]: print("   ", k, "|", e)
