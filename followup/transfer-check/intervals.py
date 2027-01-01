"""Check five ways to divide a known total when teams count long waits differently."""
import argparse
import csv
import hashlib
import sys
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import transfer as t

LIMITS = (10, 5, 30)
METHODS = ('full', 'capped', 'half', 'one', 'transfer')
CHOICES = {'de': ('10', 'actions', 3), 'fr': ('10', 'actions', 2)}
PLAN = 'a545b97a71931df40ee8320d08ba4c694dacc6a26b931b1ed06001e85e833158'


def load_groups(z, lang):
    """Use the original test parsing, exclusions and editor grouping."""
    check, info = t.batches(z, lang, 'test')
    base = f'{lang}/anonymized_test.'
    labels, seqs, times = [z.read(base + ext).splitlines() for ext in ('labels', 'seqs', 'time')]
    by_editor = defaultdict(list)
    for label, seq, time in zip(labels, seqs, times):
        row = t.parse(seq)
        waits = [int(item[2:]) for item in seq.split(b'\t') if item.startswith(b'W:')]
        row.update(time=int(time))
        by_editor[label].append((row, waits))
    groups = [g for g in by_editor.values() if len(g) >= 2 and sum(r['time'] for r, w in g)]
    groups.sort(key=len, reverse=True)
    t.require([[r for r, w in g] for g in groups] == check, 'Different job selection')
    return groups, info


def clipped(values, time, limit):
    """Return both job sums, removable time, and flags for nonnegative bounds."""
    raw = 1000 * sum(values)
    raw_cap = 1000 * sum(min(w, limit) for w in values)
    full, cap = max(0, raw), max(0, raw_cap)
    cut = full - cap
    return full, cap, min(time, cut), int(raw < 0 or raw_cap < 0), int(cut > time)


def mix(a, b):
    """Equal shares of each distribution, up to a common normalizing factor."""
    sa, sb = sum(a), sum(b)
    t.require(sa > 0 and sb > 0 and len(a) == len(b), 'Invalid mix')
    return [x * sb + y * sa for x, y in zip(a, b)]


def batch(items, lang, limit):
    vals = [clipped(w, r['time'], limit) for r, w in items]
    rows = [dict(r, full=v[0], capped=v[1]) for (r, _), v in zip(items, vals)]
    start = [r['time'] for r in rows]
    end = [x - v[2] for x, v in zip(start, vals)]
    t.require(sum(end) > 0 and min(end) >= 0, 'Empty adjusted batch')
    rules = {key: t.weights(rows, key) for key in ('full', 'capped', 'one')}
    rules['half'] = mix(rules['full'], rules['capped'])
    rules['transfer'] = t.weights(rows, CHOICES[lang])
    flags = (sum(v[3] for v in vals), sum(v[4] for v in vals),
             int(not sum(v[0] for v in vals)), int(not sum(v[1] for v in vals)))
    return start, end, rules, flags


def independent_worst(pairs):
    """Maximize the pooled error ratio when each editor chooses an endpoint.

    For candidate ratio q, choose the endpoint with the larger loss - q*time.
    The switch point is (loss0-loss1)/(time0-time1). As q increases, the
    optimal choices always form a prefix of the sorted switch points.
    """
    t.require(bool(pairs), 'No batches')
    numerator = denominator = 0
    changes = []
    for t0, e0, t1, e1 in pairs:
        t.require(t0 >= t1 > 0 and 0 <= e0 <= t0 and 0 <= e1 <= t1, 'Invalid endpoints')
        numerator += e0
        denominator += t0
        if t0 > t1:
            changes.append((F(e0 - e1, t0 - t1), e1 - e0, t1 - t0))
        else:
            numerator += max(e1 - e0, 0)
    best = F(numerator, denominator)
    for _, de, dt in sorted(changes):
        numerator += de
        denominator += dt
        best = max(best, F(numerator, denominator))
    # At the best ratio, no combination can have positive excess over it.
    gap = sum(max(e0 - best*t0, e1 - best*t1) for t0, e0, t1, e1 in pairs)
    t.require(gap == 0, 'Failed worst-case certificate')
    return best


def profile(batches, method):
    """Represent pooled positive excess as a line plus changes in its slope."""
    intercept = slope = F()
    events = defaultdict(F)
    for start, end, rules, _ in batches:
        weights = rules[method]
        scale, total0, total1 = sum(weights), sum(start), sum(end)
        for x, y, w in zip(start, end, weights):
            a = w * total0 - x * scale
            b = w * total1 - y * scale
            intercept += F(max(a, 0), scale)
            if a > 0 or (a == 0 and b > 0):
                slope += F(b-a, scale)
            if a*b < 0:
                events[F(a, a-b)] += F(abs(b-a), scale)
    return intercept, slope, events


def ties(first, second):
    """Return every tie, merging adjacent equal intervals. Fractions are exact."""
    value, slope = first[0]-second[0], first[1]-second[1]
    changes = defaultdict(F, first[2])
    for x, y in second[2].items():
        changes[x] -= y
    prev, spans = F(), []
    for x in sorted(set(changes) | {F(1)}):
        v = value + (x-prev) * slope
        if value*v <= 0:
            if slope:
                left = right = prev - value / slope
            else:
                left, right = prev, x
            if spans and left == spans[-1][1]:
                spans[-1] = (spans[-1][0], right)
            else:
                spans.append((left, right))
        value, prev = v, x
        slope += changes[x]
    return spans


def direct(batches, method, f):
    """Recompute total positive excess from absolute job differences."""
    n, d = f.numerator, f.denominator
    value = F()
    for x, y, rules, _ in batches:
        amounts = [(d-n)*a + n*b for a, b in zip(x, y)]
        weights = rules[method]
        total, base = sum(amounts), sum(weights)
        value += F(sum(abs(ti*base - wi*total) for ti, wi in zip(amounts, weights)), 2*base*d)
    return value


def pct(v):
    return t.fmt(100*v)


def evaluate(z):
    rows, breaks, census = [], [], []
    with (HERE/'shuffle.csv').open(newline='') as f:
        previous = {(r['language'], r['method']): r['observed_pct'] for r in csv.DictReader(f)}
    for lang in t.LANG:
        groups, info = load_groups(z, lang)
        for limit in LIMITS:
            jobs = [batch(g, lang, limit) for g in groups]
            a = sum(sum(x) for x, y, w, k in jobs)
            b = sum(sum(y) for x, y, w, k in jobs)
            h = sum(sum(x) > sum(y) for x, y, w, k in jobs)
            clamped, limited, zero_full, zero_cap = [sum(v) for v in zip(*(r[-1] for r in jobs))]
            header = dict(language=lang, limit_s=limit)
            census.append(dict(**header, jobs=info['jobs'], batches=len(jobs), affected_batches=h,
                               clamped_sum_jobs=clamped, clamped_cut_jobs=limited,
                               zero_full_batches=zero_full, zero_capped_batches=zero_cap,
                               recorded=a, adjusted_half_pct=pct(F(a-b, 2*a)),
                               adjusted_full_pct=pct(F(a-b, a)), remaining=b))
            baseline = profile(jobs, 'full')
            for method in METHODS:
                endpoints = [(sum(x),t.error(x,w[method]),sum(y),t.error(y,w[method]))
                             for x,y,w,_ in jobs]
                e0, e1 = [sum(v[i] for v in endpoints) for i in (1,3)]
                half = direct(jobs,method,F(1,2))
                worst = independent_worst(endpoints)
                r0, r1 = e0/a, e1/b
                rh = 2*half/(a+b)
                t.require(rh <= max(r0,r1) <= worst, 'Convexity error')
                if method in ('one','transfer','full'):
                    old = 'duration' if method == 'full' else method
                    t.require(pct(r0) == previous[lang,old], 'Mismatch against original allocation')
                candidate = baseline if method == 'full' else profile(jobs,method)
                intercept, slope, changes = candidate
                t.require(intercept == e0 and
                          intercept + slope + sum((1-k)*v for k,v in changes.items()) == e1,
                          'Endpoint profile mismatch')
                rs = [] if method == 'full' else ties(baseline, candidate)
                rows.append(dict(**header, method=method, original_pct=pct(r0),
                                 half_pct=pct(rh), removed_pct=pct(r1),
                                 common_worst_pct=pct(max(r0,r1)), separate_worst_pct=pct(worst),
                                 ties=len(rs) if method != 'full' else ''))
                for j, (low, high) in enumerate(rs):
                    for point in {low, high}:
                        t.require(direct(jobs,'full',point) == direct(jobs,method,point),
                                  'Recount of tied allocation failed')
                    delta = F(1,1_000_000)
                    def better(f):
                        if f < 0 or f > 1:
                            return 'outside'
                        gap = direct(jobs,'full',f) - direct(jobs,method,f)
                        return 'full' if gap < 0 else method if gap > 0 else 'tie'
                    breaks.append(dict(**header, against=method, number=j+1,
                                       from_pct=pct(low), to_pct=pct(high),
                                       total_removed_at_start_pct=pct(low*(a-b)/a),
                                       better_before=better(low-delta), better_after=better(high+delta)))
    return [('intervals.csv',rows),('interval-ties.csv',breaks),('interval-coverage.csv',census)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path)
    parser.add_argument('--out',type=Path,help='Write to a new directory instead of comparing')
    args = parser.parse_args()
    t.require(hashlib.sha256((HERE/'interval-plan.md').read_bytes()).hexdigest()==PLAN, 'Plan changed')
    if args.out:
        args.out.mkdir()
    with t.load(args.archive) as z:
        for name, rows in evaluate(z):
            t.emit(name, rows, args.out)


if __name__ == '__main__':
    main()
