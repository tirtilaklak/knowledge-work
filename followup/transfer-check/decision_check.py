"""Compare both alternatives on the same accounts using unrounded durations."""
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from segments import inputs, score

if score([(2, 2, 2, 0, 0, 1)], 1, False) != (2, {"union":0, "match":0, "by_segment":0}):
    raise ValueError("Single remaining file must receive its entire clock")
n, singleton = score([(2, 2, 2, 0, 0, 1)])
if n != 2 or len(singleton) != 6 or any(singleton.values()):
    raise ValueError("Singleton must receive the same total under all six rules")
groups = inputs()
clock = remaining = improvement = 0
wins = Counter()
for rows in groups.values():
    total, error = score(rows)
    clock += total
    remaining += sum(r[1] - r[4] for r in rows)
    gain = error["by_document"] - error["by_segment"]
    alt = error["union"] - error["by_segment"]
    if not gain or not alt:
        raise ValueError("Unexpected tie")
    wins[alt > 0, gain > 0] += 1
    improvement += gain
if dict(wins) != {(True, True): 13, (True, False): 7, (False, True): 2, (False, False): 2}:
    raise ValueError("Unexpected joint counts")
if not F(13745, 1000) <= improvement / 60_000_000 < F(13746, 1000):
    raise ValueError("Unexpected change in pooled allocation error")
if sum(wins.values()) != 24 or sum(v for (a,b),v in wins.items() if a) != 20 or sum(
        v for (a,b),v in wins.items() if b) != 15:
    raise ValueError("Check marginal counts")
print("Beat merged shares, beat equal remainder:", sorted(wins.items()))
print("Fewer minutes requiring reassignment:", float(improvement / 60_000_000))
for label, n in [("whole clock", clock), ("uncovered time", remaining)]:
    print(label, "difference in percentage points:", float(100 * F(improvement, n)))
