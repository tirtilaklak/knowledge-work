"""Exact smallest worst error when half the removable time must be taken out."""
import argparse
import hashlib
import sys
from fractions import Fraction as F
from math import gcd
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import intervals
import match_total as mt
import transfer as t

PLAN = '44fbdb8849209db7705003535859226f69035ba84d4cde49f6801b5140ab507b'


def diameter(amounts):
    """Largest subset sum at or below half the total, in original time units."""
    t.require(amounts and all(type(x) is int and x >= 0 for x in amounts), 'Bad capacities')
    unit = gcd(*amounts) or 1
    limit = sum(amounts) // (2*unit)
    # Bit s indicates that a group of jobs could supply exactly s units.
    possible = 1
    mask = (1 << (limit+1)) - 1
    for value in amounts:
        possible |= (possible << (value//unit)) & mask
    return unit*(possible.bit_length()-1)


def table(z):
    rows = []
    for lang in t.LANG:
        groups, info = intervals.load_groups(z, lang)
        for limit in intervals.LIMITS:
            half_total, moved, available, tight = F(), 0, 0, 0
            for group in groups:
                times = [r['time'] for r,w in group]
                cuts = [intervals.clipped(w,r['time'],limit)[2] for r,w in group]
                d = sum(cuts)
                max_distance = diameter(cuts)
                front = mt.cuts(times,cuts)
                back = mt.cuts(times[::-1],cuts[::-1])[::-1]
                t.require(mt.gap(front,back) <= max_distance <= F(d,2), 'Invalid diameter')
                tight += int(2*max_distance == d)
                moved += max_distance
                available += d
                half_total += F(2*sum(times)-d,2)
            rows.append(dict(language=lang, limit_s=limit, batches=info['batches'], jobs=info['jobs'],
                             removable=available, balanced_batches=tight, adjusted=half_total,
                             diameter=moved, radius=F(moved,2),
                             best_worst_pct=intervals.pct(moved/(2*half_total))))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path)
    parser.add_argument('--out',type=Path,help='Write to a new directory instead of comparing')
    args = parser.parse_args()
    t.require(hashlib.sha256((HERE/'radius-plan.md').read_bytes()).hexdigest()==PLAN,'Plan changed')
    if args.out:
        args.out.mkdir()
    with t.load(args.archive) as z:
        t.emit('radius.csv',table(z),args.out)
