"""Print one day's CSV (stdin) as JSON: {"s": {"HHMM": {lot: free}}}. Blank cells are left out."""
import csv, json, sys

print(json.dumps({"s": {r.pop("time"): {k: int(v) for k, v in r.items() if v} for r in csv.DictReader(sys.stdin)}}))
