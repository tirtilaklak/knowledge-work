"""Recreate the exhibits and audit them by a second ledger calculation."""
import csv
from collections import Counter, defaultdict
from itertools import product
from math import fsum, isclose
from audit import HERE, tables, require, priorities, choices, error


def normalized(words, edits):
    n = len(words)
    require(n > 0 and len(edits) == n, "empty counts")
    return (words if sum(words) else [1]*n, edits if sum(edits) else [1]*n)


def replay():
    groups = defaultdict(list)
    with (HERE / '../../results/documents.csv').open() as f:
        for r in csv.DictReader(f):
            groups['DivEMT_events', r['language']+'-'+r['system']].append(
                (int(r['document']), int(r['source_words']), int(r['edits']), int(r['observed_ms'])/1000))
    with (HERE / '../../replication/tables/qe_documents.csv').open() as f:
        for r in csv.DictReader(f):
            if r['clean'] == r['core'] == 'True':
                for col, name in [('units','documents'), ('segment','segments')]:
                    groups['QE4PE_'+name, r['account']].append(
                        (int(r['doc']), int(r['words']), int(r['edits']), int(r[col])))
    with (HERE / 'accounts.csv').open() as f:
        for r in csv.DictReader(f):
            items = sorted(groups[r['clock'], r['account']])
            ids, w, e, t = zip(*items)
            n, k = len(t), int(r['checks'])
            require(k == (int(r['budget_pct'])*n+99)//100, 'budget')
            # Normalize word and edit shares before taking their mean.
            w,e = normalized(w,e)
            x = [(a/sum(w)+b/sum(e))/2 for a,b in zip(w,e)]
            g = [abs(a*sum(e)-b*sum(w)) for a,b in zip(w,e)]
            def score(pick):
                keep = set(range(n))-set(pick)
                residual = fsum(t) - fsum(t[i] for i in pick)
                den = fsum(x[i] for i in keep)
                pred = [(residual*x[i]/den if den else residual/len(keep))
                        if i in keep else t[i] for i in range(n)]
                require(isclose(fsum(pred), fsum(t)), 'ledger does not balance')
                return 50*fsum(abs(a-b) for a,b in zip(t,pred))/fsum(t)
            for rule, order in [('largest',x), ('gap',g), ('words',w), ('edits',e)]:
                chosen = sorted(range(n), key=lambda i:(-round(order[i], 13), ids[i]))[:k]
                require(abs(score(chosen)-float(r[rule+'_pct'])) < 5.01e-7, 'ranked retrieval')
            starts = [[(j*n//k + i) % n for j in range(k)] for i in range(n)]
            require(abs(fsum(map(score, starts))/n - float(r['spaced_pct'])) < 5.01e-7, 'spaced')


def aggregate():
    records = defaultdict(list)
    with (HERE / 'accounts.csv').open() as f:
        for r in csv.DictReader(f):
            records[r['clock'], int(r['budget_pct'])].append(r)
    require(len(records)==12 and sum(map(len,records.values()))==240, 'coverage')
    rules = ['largest','gap','words','edits']
    def loss(key, rule):
        return fsum(float(r[rule+'_pct'])*float(r['seconds'])/100 for r in records[key])
    paired = []
    with (HERE / 'budgets.csv').open() as f:
        for r in csv.DictReader(f):
            clock, budget = r['clock'], int(r['budget_pct'])
            key = clock,budget
            total = fsum(float(a['seconds']) for a in records[key])
            checks = sum(int(a['checks']) for a in records[key])
            require(checks == int(r['checks']), 'incorrect retrieval total')
            for rule in rules+['spaced']:
                require(abs(100*loss(key,rule)/total - float(r[rule+'_pct']))<1.01e-6, 'pooling')
            if not budget:
                continue
            source = 'DivEMT_events' if clock.startswith('QE4PE') else 'QE4PE_documents'
            selected = min(rules,key=lambda m: loss((source,budget),m))
            require(r['train_clock']==source and selected==r['transferred'], 'cross-corpus selection')
            gain = loss(key,'spaced') - loss(key,selected)
            require(abs(float(r['gain_vs_spaced_pp'])-100*gain/total)<1.51e-6, 'difference')
            require(abs(float(r['gain_s_per_check'])-gain/checks)<0.00011, 'per check')
            winners = {a['account'] for a in records[key]
                       if float(a[selected+'_pct']) < float(a['spaced_pct'])}
            require(len(winners)==int(r['wins_vs_spaced']), 'account wins')
            if budget==20 and clock.startswith('QE4PE'):
                paired.append(winners)
    require(len(paired)==2 and len(set.intersection(*paired))==19, 'clock pairing')


def falsify():
    w,e = normalized([0,0], [1,1])
    require(w == e == [1,1] and error([1,3], priorities(w,e)["largest"], []) == 1,
            "zero word fallback")
    for n in range(1, 10):
        for k in range(n+1):
            ranks = priorities([1]*n, [0]*n)
            samples = dict(choices(ranks, k))
            require(samples['largest'] == [list(range(k))], 'tie order')
            require(all(len(set(s)) == k for s in samples['spaced']), 'repeated index')
            require(Counter(i for s in samples['spaced'] for i in s) ==
                    Counter({i:k for i in range(n)}) if k else samples['spaced']==[[]], 'inclusion')
    # Fixing an additional exact timer cannot increase total variation.
    for z in product(range(3), repeat=6):
        t, w = list(z[:3]), list(z[3:])
        if sum(t):
            require(error(t,w,[]) >= error(t,w,[1]) >= error(t,w,[0,1]) == 0, 'monotonicity')
    for pick in [[1,1], [-1], [3]]:
        try:
            error([1,2,3], [4,5,6], pick)
        except ValueError:
            continue
        raise ValueError('accepted bad audit')


if __name__ == '__main__':
    for name, output in tables().items():
        require((HERE / name).read_bytes() == output, 'changed '+name)
    require((HERE/'strict.csv').read_bytes() == tables(False)['budgets.csv'], 'hard cap sensitivity')
    replay()
    aggregate()
    falsify()
    print('Verified all three exhibits, 240 account budgets, balanced ledgers, tie and failure cases.')
