"""Offline cross-checks. With --archive, independently score the original test jobs."""
import argparse
import csv
import hashlib
import math
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from fractions import Fraction as F
from itertools import product
from pathlib import Path

import transfer as x


def table(name):
    with (x.HERE / (name+'.csv')).open(encoding='utf-8', newline='') as source:
        return list(csv.DictReader(source))


def check_plan():
    dates = []
    for stem, name in [('plan','plan.md'), ('mapping','mapping.md'),
                       ('choice','training.csv'), ('exceptions','exceptions.md')]:
        stamp, entry = (x.HERE / (stem+'-time.txt')).read_text().splitlines()
        dates.append(datetime.strptime(stamp,'%Y-%m-%dT%H:%M:%SZ'))
        digest = hashlib.sha256((x.HERE/name).read_bytes()).hexdigest()
        x.require(entry==digest+'  '+name, 'Receipt mismatch')
    x.require(dates==sorted(set(dates)), 'Local chronology')
    selections = {}
    for target, source in x.LANG.items():
        rows = [r for r in table('training') if r['test']==target]
        x.require(len(rows)==80 and all(r['train']==source for r in rows),'Training source')
        grid = [(r['threshold_s'], r['base'], int(r['wait_pct'])//25) for r in rows]
        x.require(grid==x.CANDIDATES, 'Candidate coverage')
        best = min(rows,key=lambda r: Decimal(r['pooled_pct']))
        x.require([r for r in rows if r['selected']=='1']==[best], 'Training selection')
        selections[target] = (int(best['threshold_s']), best['base'], F(int(best['wait_pct']),100))
    x.require(selections=={'de':(10,'actions',F(3,4)),'fr':(10,'actions',F(1,2))},'Chosen weights')
    return selections


def indices(rows, keys):
    index = {tuple(r[k] for k in keys):r for r in rows}
    x.require(len(rows)==len(index), 'Duplicate rows')
    return index


def offline():
    counts = indices(table('coverage'),['language','split'])
    x.require(counts.keys()==x.EXPECTED.keys(),'Split coverage')
    for k, r in counts.items():
        x.require(x.EXPECTED[k]==int(r['source'])==sum(int(r[s]) for s in
                  ('singletons','zero_batch_jobs','jobs')), 'Excluded jobs')
    rows = table('groups')
    summary = table('results')
    detail = indices(rows,['language','clock','method','block'])
    results = indices(summary,['language','clock','method'])
    clocks = indices(table('clocks'),['language'])
    expected = set(product(x.LANG, x.CASES, x.RULES))
    x.require(results.keys()==expected and len(detail)==5*len(expected),'Coverage')
    for lang, case, method in expected:
        record = results[lang,case,method]
        coverage = counts[lang,'test']
        diagnostic = clocks[lang,]
        selection = [detail[lang,case,method,str(i)] for i in range(1,6)]
        for row in selection:
            ref = detail[lang,case,'one',row['block']]
            x.require(all(row[key]==ref[key] for key in ('batches','jobs','time')), 'Different batches')
            x.require(0<=Decimal(row['excess'])<=int(row['time']), 'Excess time')
            x.require(0<=Decimal(row['sum_batch_fractions'])<=int(row['batches']), 'Batch sum')
            x.require(0<=int(row['ties'])<=int(row['batches'])-int(row['one_wins']) and
                      int(row['one_wins'])>=0, 'Win counts')
        def total(key):
            return sum(Decimal(r[key]) for r in selection)
        x.require(total('batches')==int(coverage['batches']) and
                  total('jobs')==int(coverage['jobs'])==int(diagnostic['jobs']), 'Test count')
        if case=='cap':
            x.require(total('time')<int(diagnostic['time']),'Cap')
        else:
            x.require(total('time')==int(diagnostic['time']),'Clock total')
        for column,num,den in [('pooled_pct','excess','time'),
                               ('macro_pct','sum_batch_fractions','batches')]:
            x.require(abs(Decimal(record[column])-100*total(num)/total(den))<=Decimal('0.0000005'),
                      'Published percentage')
        x.require(int(record['one_wins'])==total('one_wins') and int(record['ties'])==total('ties')
                  and total('batches')-total('one_wins')-total('ties')==int(record['one_losses']),
                  'Batch summary')
    for lang in x.LANG:
        def pct(method, case='observed'):
            return Decimal(results[lang,case,method]['pooled_pct'])
        x.require(pct('equal')==pct('equal','rotate')<pct('one','rotate'), 'Rotation control')
        passed = pct('one')<min(map(pct,x.SIMPLE)) and pct('one')<=pct('transfer')
        x.require(not passed and pct('duration')<pct('transfer')<pct('one'), 'Transfer test')
        print(lang,'fixed rule passes:',passed)
    return results


def eligible(groups):
    """Keep zero-time jobs when their batch has a positive total."""
    for items in groups:
        if len(items) >= 2 and sum(row[0] for row in items) > 0:
            yield items


def normalize(v):
    total = sum(v)
    return [F(a,total) for a in v] if total else [F(1,len(v))]*len(v)


def direct_loss(clock, shares):
    total = sum(clock)
    return sum(abs(t-total*p) for t,p in zip(clock,shares))/2


def shuffled_loss(clock, shares):
    """Compare every pair of different jobs on a common integer scale."""
    total = sum(clock)
    scale = math.lcm(*(p.denominator for p in shares))
    assigned = [total*p.numerator*(scale//p.denominator) for p in shares]
    actual = [t*scale for t in clock]
    distance = sum(abs(v-t) for i,v in enumerate(assigned)
                   for j,t in enumerate(actual) if i != j)
    return F(distance,2*(len(clock)-1)*scale)


def direct(path, selected, results):
    """Separate token scan and absolute errors, without using transfer.py's parser or scorer."""
    with x.load(path) as z:
        for lang in x.LANG:
            groups = defaultdict(list)
            threshold,base,share = selected[lang]
            x.require(base=='actions','Unexpected base')
            def lines(field):
                return z.read(lang+'/anonymized_test.'+field).decode('ascii').splitlines()
            for ident, time, seq in zip(lines('labels'), lines('time'), lines('seqs')):
                events = [item.split(':',1) for item in seq.split('\t')]
                waits = [int(value) for key,value in events if key=='W']
                edits = sum(key in ('R','I','D','BD','BI') for key,_ in events)
                groups[ident].append((int(time), 1, edits, len(events)-len(waits)-1, len(waits),
                                      sum(v>=1 for v in waits),sum(waits),sum(v>=threshold for v in waits)))
            losses = defaultdict(list)
            shuffled = defaultdict(list)
            exact = within = no_edits = no_edit_time = 0
            assigned = []
            diagnostic = next(r for r in table('clocks') if r['language']==lang)
            for items in eligible(groups.values()):
                time, *vectors = zip(*items)
                total = sum(time)
                names = ['equal','edits','actions','waits','one','duration','long']
                parts = dict(zip(names,map(normalize,vectors)))
                parts['transfer'] = [a*share+b*(1-share) for a,b in zip(parts['long'],parts['actions'])]
                for t, edits, duration, probability in zip(time, vectors[1], vectors[5], parts['one']):
                    delta = abs(t-1000*duration)
                    exact += delta==0
                    within += 20*delta<=t
                    if edits==0:
                        no_edits += 1
                        no_edit_time += t
                        assigned.append(total*probability)
                # Independent O(n²) comparison. Each other job is equally likely.
                for method in x.RULES:
                    shuffled[method].append(shuffled_loss(time,parts[method]))
                cases = {'observed':time, 'rotate':time[1:]+time[:1], 'cap':[min(t,300000) for t in time]}
                for case, clock in cases.items():
                    total = sum(clock)
                    for method in x.RULES:
                        diff = direct_loss(clock,parts[method])
                        losses[case,method].append((diff,total))
            x.require([exact,within,no_edits,no_edit_time]==[int(diagnostic[k]) for k in
                      ('exact','within_5pct','no_edits','no_edit_time')], 'Raw clock diagnostic')
            x.require(abs(sum(assigned)-F(diagnostic['no_edit_assigned']))<F('1e-6'),
                      'Raw no-edit allocation')
            clock_total = int(diagnostic['time'])
            for row in table('shuffle'):
                if row['language'] == lang:
                    computed = 100*sum(shuffled[row['method']])/clock_total
                    x.require(abs(computed - F(row['shuffled_pct'])) < F('5.1e-11'),
                              'Raw shuffle comparison')
            for (case,method), pairs in losses.items():
                result = results[lang,case,method]
                pooled = 100*sum(e for e,_ in pairs)/sum(t for _,t in pairs)
                macro = 100*sum(e/t for e,t in pairs)/len(pairs)
                x.require(abs(pooled-F(result['pooled_pct']))<F('5.01e-7') and
                          abs(macro-F(result['macro_pct']))<F('5.01e-7'), 'Raw scoring discrepancy')


def examples():
    groups = [[(0,), (0,)], [(1,), (3,)], [(0,), (4,)], [(9,)]]
    x.require(list(eligible(groups))==groups[1:3],'Batch eligibility including zero-time jobs')
    x.require(direct_loss([1,3],normalize([0,0]))==1,'No-action batch')
    x.require(direct_loss([1,48],normalize([1,48]))==0,'Exact proportional allocation')
    large = [2**53+1,2**53-1]
    x.require(direct_loss(large,normalize([1,1]))==1,'Exact large job times')
    x.require(shuffled_loss(large,normalize([1,1]))==1,'Exact large shuffled times')
    x.require(shuffled_loss([1,48],normalize([1,48]))==47,'Distinct-job averaging')
    row = x.parse(b'W:0\tW:1\tW:10\tW:-2\tMC:8\tBD:t\tR:t\tS:None')
    x.require([row[k] for k in ('one','actions','edits','duration','waits',0,10)]==[2,3,2,9000,4,3,1],
              'Action definitions')
    blank = x.parse(b'S:None')
    x.require(x.weights([blank,blank],'one')==[1,1], 'Empty fallback')
    w = x.weights([row,blank],('10','equal',2))
    x.require(F(w[0],sum(w))==F(3,4),'Mix normalized shares')
    for sample in product(range(3),repeat=6):
        t,w = sample[:3],sample[3:]
        if sum(w) and sum(t):
            expected = sum(abs(F(a)-F(sum(t)*b,sum(w))) for a,b in zip(t,w))/2
            x.require(expected==x.error(t,w),'Half absolute error')
    for bad in (b'W:2',b'Q:1\tS:None',b'W:0.5\tS:None',b'W:-2\tS:None'):
        try:
            x.parse(bad)
        except ValueError:
            continue
        raise ValueError('Accepted invalid record')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path)
    args = parser.parse_args()
    examples()
    selected = check_plan()
    results = offline()
    print('Verified local receipts, rule choices, aggregate arithmetic and edge cases.')
    if args.archive:
        direct(args.archive,selected,results)
        print('Verified 42 raw comparisons and 14 shuffle averages independently.')
