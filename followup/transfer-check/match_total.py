"""Test what a known total can recover under shared and varying reductions."""
import argparse
import hashlib
import sys
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import intervals as intervals
import transfer as t

PLAN = '7e4871cfbd2f5007376350e89d7ca16debafb833bfba81a7b2d45acdd350d6cb'


def predict(full, capped, total):
    """Use only per-job wait sums and one supplied total. All units match."""
    t.require(len(full) == len(capped) > 0 and total > 0 and
              all(x >= y >= 0 for x, y in zip(full, capped)), 'Bad wait summaries')
    upper, lower = sum(full), sum(capped)
    if lower < total < upper:
        fraction = F(upper-total, upper-lower)
        return [x - fraction*(x-y) for x, y in zip(full, capped)]
    weights = full if total >= upper else capped
    if not sum(weights):
        weights = [1]*len(full)
    scale = sum(weights)
    return [F(total*x,scale) for x in weights]


def gap(x, y):
    """Distance between two nonnegative allocations of the same total."""
    t.require(len(x) == len(y) > 0 and sum(x) == sum(y) and min(x) >= 0 and min(y) >= 0,
              'Incompatible allocations')
    return sum(max(a-b, 0) for a,b in zip(x,y))


def worst(groups):
    """Largest pooled loss / time over one finite choice per batch."""
    t.require(groups and all(groups) and all(0 <= e <= u and u > 0 for g in groups for u,e in g),
              'Bad ratio input')
    ratio = F()
    # Each batch can switch at most len(g)-1 times as the penalty on time rises.
    for _ in range(2 + sum(len(g) for g in groups)):
        chosen = [max(g, key=lambda p: p[1]-ratio*p[0]) for g in groups]
        value = F(sum(e for u,e in chosen), sum(u for u,e in chosen))
        if value == ratio:
            return value
        t.require(value > ratio, 'Ratio decreased')
        ratio = value
    raise ValueError('Ratio did not converge')


def cuts(original, excess):
    """Remove half the available time, starting at one end of the archive."""
    t.require(len(original) == len(excess) and all(0 <= d <= a for a,d in zip(original,excess)),
              'Invalid reduction')
    remaining = F(sum(excess),2)
    result = []
    for a,d in zip(original,excess):
        cut = min(remaining,d)
        result.append(a-cut)
        remaining -= cut
    t.require(remaining == 0, 'Incomplete cut')
    return result


def positions(original, full, capped):
    """Evaluate all corners and give a discrepancy certificate in original units."""
    t.require(len(original) == len(full) == len(capped), 'Mismatched job counts')
    costs = [x-y for x,y in zip(full,capped)]
    t.require(all(0 <= c <= a for c,a in zip(costs,original)), 'Clamping invalidates certificate')
    t0, d = sum(original), sum(costs)
    points = {F(),F(1)}
    if d:
        for threshold in (sum(full),sum(capped)):
            f = F(t0-threshold,d)
            if 0 < f < 1:
                points.add(f)
    residual = [a-u for a,u in zip(original,full)]
    bound = max(sum(max(x,0) for x in residual), sum(max(-x,0) for x in residual))
    def at(f):
        goal = [x - f*y for x,y in zip(original,costs)]
        total = sum(goal)
        value = gap(predict(full,capped,total),goal)
        t.require(value <= bound, 'Residual bound exceeded')
        return total,value
    candidates = [at(f) for f in sorted(points)]
    uniform = at(F(1,2))
    a = cuts(original,costs)
    b = cuts(original[::-1],costs[::-1])[::-1]
    allocated = predict(full,capped,uniform[0])
    return candidates, bound, uniform, gap(a,b), gap(a,allocated), gap(b,allocated)


def table(z):
    records = []
    for lang in t.LANG:
        groups, info = intervals.load_groups(z,lang)
        for limit in intervals.LIMITS:
            samples = []
            for group in groups:
                full, capped, cut, floor, clip = zip(*(intervals.clipped(w,r['time'],limit)
                                                      for r,w in group))
                t.require(not any(floor) and not any(clip), 'Unexpected clamping')
                samples.append(positions([r['time'] for r,w in group],full,capped))
            cases,bounds,half,separation,front,back = zip(*samples)
            cert = F(sum(bounds),sum(g[-1][0] for g in cases))
            optimum = worst(cases)
            t.require(optimum <= cert, 'Combined certificate failed')
            def pooled(pairs):
                return F(sum(e for u,e in pairs),sum(u for u,e in pairs))
            at_zero, at_one = (pooled([g[i] for g in cases]) for i in (0,-1))
            scale = sum(u for u,e in half)
            t.require(sum(front)+sum(back) >= sum(separation), 'Triangle inequality')
            pct = intervals.pct
            records.append(dict(language=lang, limit_s=limit, jobs=info['jobs'], batches=len(groups),
                                inner_corners=sum(len(g)-2 for g in cases),
                                original_pct=pct(at_zero), half_pct=pct(pooled(half)), removed_pct=pct(at_one),
                                separate_worst_pct=pct(optimum), discrepancy_bound_pct=pct(cert),
                                front_pct=pct(sum(front)/scale), back_pct=pct(sum(back)/scale),
                                separation_pct=pct(sum(separation)/scale),
                                any_rule_lower_pct=pct(sum(separation)/(2*scale))))
    return records


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path)
    parser.add_argument('--out',type=Path,help='Write to a new directory instead of comparing')
    args = parser.parse_args()
    t.require(hashlib.sha256((HERE/'match-plan.md').read_bytes()).hexdigest()==PLAN,'Plan changed')
    if args.out:
        args.out.mkdir()
    with t.load(args.archive) as z:
        t.emit('match-total.csv',table(z),args.out)
