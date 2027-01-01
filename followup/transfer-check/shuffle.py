"""Expected allocation loss over every within-batch permutation with no fixed job."""
import argparse
import csv
import io
import sys
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import transfer as t


def expected(times, weights):
    """Average positive excess. Each job gets each other time with probability 1/(n-1)."""
    n, total, scale = len(times), sum(times), sum(weights)
    if n < 2 or total <= 0 or scale <= 0 or len(weights) != n or min(times) < 0 or min(weights) < 0:
        raise ValueError('Invalid batch')
    # Sum the positive gaps using prefix sums. Exclude the job's own time once,
    # even when several other jobs have the same recorded duration.
    from bisect import bisect_left
    from itertools import accumulate
    clock = sorted(x*scale for x in times)
    prefix = list(accumulate(clock, initial=0))
    numerator = 0
    for original, weight in zip(times, weights):
        assigned = weight*total
        i = bisect_left(clock, assigned)
        numerator += i*assigned - prefix[i] - max(0, assigned - original*scale)
    return F(numerator, scale*(n-1))


def render(z):
    with (HERE/'training.csv').open(newline='') as f:
        choices = {r['test']:(r['threshold_s'],r['base'],int(r['wait_pct'])//25)
                   for r in csv.DictReader(f) if r['selected']=='1'}
    t.require(choices == {'de': ('10', 'actions', 3), 'fr': ('10', 'actions', 2)}, 'Frozen rules')
    rows = []
    for lang in t.LANG:
        groups, info = t.batches(z, lang, 'test')
        clocks = [[r['time'] for r in g] for g in groups]
        total = sum(map(sum, clocks))
        for name in t.RULES:
            rule = choices[lang] if name == 'transfer' else name
            weights = [t.weights(g,rule) for g in groups]
            observed = sum(t.error(c,w) for c,w in zip(clocks,weights))
            shuffled = sum(expected(c,w) for c,w in zip(clocks,weights))
            rows.append(dict(language=lang, method=name, batches=info['batches'], jobs=info['jobs'],
                             observed_pct=t.fmt(100*observed/total),
                             shuffled_pct=t.fmt(100*shuffled/total),
                             increase_pp=t.fmt(100*(shuffled-observed)/total)))
    return t.render(rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path)
    parser.add_argument('--print',action='store_true')
    args = parser.parse_args()
    with t.load(args.archive) as archive:
        output = render(archive)
    if args.print:
        sys.stdout.buffer.write(output)
    else:
        t.require(output == (HERE/'shuffle.csv').read_bytes(), 'Shuffle comparison differs')
        print('Verified 14 within-batch comparisons.')
