"""Omit one document ID across all accounts and compare both ways of allocating uncovered time."""
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
from hashlib import sha256
import csv

import io
if not __debug__:
    raise RuntimeError('Run without -O for digest checks')
here = Path(__file__).resolve().parent
src = here.parents[1] / 'replication/tables'
def read(name, expected):
    file = src / name
    assert sha256(file.read_bytes()).hexdigest() == expected
    with file.open() as f:
        records = list(csv.DictReader(f))
    d = {(r["account"],int(r["doc"])): r for r in records}
    assert len(d) == len(records) == 1104
    return d

times = read("qe_clock_replay.csv", "e56b353d3f622b4edca531a52cb9eae238454fd461d89f5fae6e785ebd75a70f")
docs = read("qe_documents.csv", "0a51ca0a2ccb60326879009cd6b00213cd70428b9e7e1c87b286442256cbb5b8")
assert docs.keys() == times.keys()
groups = defaultdict(dict)
for (account, doc), t in times.items():
    y = int(t["filtered_us"])
    net = int(t["union_us"])
    n = int(docs[account,doc]["segments"])
    assert n > 0 and 0 <= net <= y
    groups[account][doc] = (y, y-net, n)
ids = sorted({d for name,d in times})
assert len(groups)==24 and len(ids)==46 and all(sorted(g)==ids for g in groups.values())
output = io.StringIO()
writer = csv.writer(output,lineterminator="\n")
writer.writerow(["cohort","omit_doc","assignments","account_wins","equal_error_pct","segment_error_pct","segment_gain_pp"])
for lang in ("ita","nld","both"):
    for omit in [None,*ids]:
        total = equal = segment = wins = assignments = 0
        for name, g in groups.items():
            if lang != "both" and not name.startswith(lang+"_"):
                continue
            a = [v for d,v in g.items() if d != omit]
            assignments += len(a)
            total += sum(y for y,r,n in a)
            left = sum(r for y,r,n in a)
            ns = sum(n for y,r,n in a)
            # Half of absolute error equals the sum of positive excesses
            # because each rule conserves the total after the omission.
            e = sum(max(0,F(left,len(a))-r) for _,r,n in a)
            s = sum(max(0,F(n*left,ns)-r) for _,r,n in a)
            wins += s < e
            equal += e
            segment += s
        assert assignments==(46-bool(omit))*(24 if lang=="both" else 12)
        writer.writerow([lang,omit or "none",assignments,wins]+[f"{float(v*100/total):.10f}" for v in (equal,segment,equal-segment)])

if output.getvalue().encode() != (here / 'document-omissions.csv').read_bytes():
    raise ValueError('Changed omission result')
print('Matched 141 full and reduced comparisons in two languages and the pooled series.')
