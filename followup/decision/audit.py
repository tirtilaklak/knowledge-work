"""Retrospective timer retrieval in completed translation batches."""
import sys
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from compare import panels, require, render

RULES = ('largest', 'gap', 'words', 'edits')
BUDGETS = (0, 10, 20, 50)
DIV, DOC, SEG = 'DivEMT_events', 'QE4PE_documents', 'QE4PE_segments'


def priorities(words, edits):
    """Only count data in source ID order. Return integer weights proportional to shares."""
    n = len(words)
    require(n == len(edits) and n and min(words + edits) >= 0, 'bad counts')
    if not sum(words):
        words = [1] * n
    if not sum(edits):
        edits = [1] * n
    sw, se = sum(words), sum(edits)
    return dict(largest=[w*se + e*sw for w, e in zip(words, edits)],
                gap=[abs(w*se - e*sw) for w, e in zip(words, edits)],
                words=words, edits=edits)


def choices(scores, k):
    n = len(scores['largest'])
    require(0 <= k <= n, 'invalid budget')
    for name, values in scores.items():
        yield name, [sorted(range(n), key=values.__getitem__, reverse=True)[:k]]
    # Each file occurs k times across n equally likely circular starts.
    yield 'spaced', [[(start + j*n//k) % n for j in range(k)] for start in range(n)] if k else [[]]


def error(times, weights, picked):
    """The revealed times are fixed. Divide the residual using the ORIGINAL weights."""
    skip = set(picked)
    require(len(times) == len(weights) and len(skip) == len(picked)
            and all(0 <= i < len(times) for i in skip), 'bad selection')
    require(min(times + weights) >= 0 and sum(times) > 0, 'bad ledger')
    left = [(t, w) for i, (t, w) in enumerate(zip(times, weights)) if i not in skip]
    if not left:
        return F(0)
    T, W = sum(t for t, w in left), sum(w for t, w in left)
    if W == 0:
        W, left = len(left), [(t, 1) for t, w in left]
    return F(sum(max(0, T*w - W*t) for t, w in left), W)


def experiment(round_up=True):
    result = {}
    for name, rows in panels().items():
        grouped = defaultdict(list)
        for (account, doc), row in sorted(rows.items()):
            grouped[account].append(row)
        scale = 1000 if name == DIV else 1
        for pct in BUDGETS:
            rows_out = {}
            for account, items in grouped.items():
                times = [int(r['seconds']*scale) for r in items]
                require(all(r['seconds']*scale == t for r, t in zip(items, times)), 'precision')
                scores = priorities([r['words'] for r in items], [r['edits'] for r in items])
                k = (len(items)*pct+(99 if round_up else 0))//100
                loss = {m: sum(error(times, scores['largest'], a) for a in sets)/(len(sets)*scale)
                        for m, sets in choices(scores, k)}
                rows_out[account] = dict(seconds=F(sum(times), scale), checks=k, **loss)
            result[name, pct] = rows_out
    return result


def pct(x, t):
    return f'{float(100*x/t):.6f}'


def tables(round_up=True):
    data = experiment(round_up)
    pooled, details = [], []
    def total(clock, budget, field):
        return sum(r[field] for r in data[clock, budget].values())
    for (clock, budget), accounts in data.items():
        source = DOC if clock == DIV else DIV
        method = min(RULES, key=lambda m: total(source, budget, m))
        for account, row in accounts.items():
            details.append(dict(clock=clock, budget_pct=budget, account=account,
                                checks=row['checks'], seconds=f"{float(row['seconds']):.3f}",
                                **{m+'_pct': pct(row[m], row['seconds']) for m in (*RULES, 'spaced')}))
        T = total(clock, budget, 'seconds')
        retrieved = total(clock, budget, 'checks')
        lift = total(clock, budget, 'spaced') - total(clock, budget, method)
        pooled.append(dict(clock=clock, budget_pct=budget, checks=retrieved,
                           **{m+'_pct': pct(total(clock, budget, m), T) for m in (*RULES, 'spaced')},
                           train_clock=source, transferred=method if budget else 'none',
                           transferred_pct=pct(total(clock, budget, method), T),
                           gain_vs_spaced_pp=pct(lift, T),
                           gain_s_per_check=f'{float(lift / retrieved):.4f}' if retrieved else '',
                           wins_vs_spaced=sum(r[method] < r['spaced'] for r in accounts.values()),
                           accounts=len(accounts)))
    return {'budgets.csv': render(pooled), 'accounts.csv': render(details)}


if __name__ == '__main__':
    (HERE / 'strict.csv').write_bytes(tables(False)['budgets.csv'])
    for name, contents in tables().items():
        (HERE / name).write_bytes(contents)
