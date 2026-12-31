"""Apply a fixed wait-count rule to the original Translator2Vec test sets."""
import argparse
import csv
import hashlib
import io
from collections import defaultdict
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
URL = 'https://github.com/Unbabel/translator2vec/releases/download/v1.0/keystrokes_dataset.zip'
SHA256 = '20cd6e4aaac6d2bc43131c57691509c07e12c2c69df61e564b1fb73475434a3b'
EXPECTED = {('de','train'):17403, ('fr','train'):17464, ('de','test'):9724, ('fr','test'):9441}
EDIT = {'R','D','I','BD','BI'}
OTHER = {'J','JB','NJ','NJB','MC','MS'}
LANG = {'de':'fr', 'fr':'de'}
CANDIDATES = list(product(('0','0.3','0.5','1','2','3','5','10'), ('equal','actions'), range(5)))
CASES = ('observed','rotate','cap')
SIMPLE = ('equal','edits','actions','waits')
RULES = SIMPLE + ('one','transfer','duration')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    if path:
        data = path.read_bytes()
    else:
        with urlopen(URL, timeout=90) as stream:
            data = stream.read(6_100_000)
    require(hashlib.sha256(data).hexdigest() == SHA256, 'Unexpected archive SHA-256')
    return ZipFile(io.BytesIO(data))


def parse(seq):
    symbols = seq.split(b'\t')
    require(symbols[-1] == b'S:None', 'Missing end marker')
    waits = []
    actions = edits = 0
    for token in symbols[:-1]:
        code, sep, value = token.partition(b':')
        code = code.decode('ascii')
        require(sep and value, 'Bad token')
        if code == 'W':
            require(value.removeprefix(b'-').isdigit(), 'Expected whole seconds')
            waits.append(int(value))
        else:
            require(code in EDIT or code in OTHER, 'Unknown action')
            actions += 1
            edits += code in EDIT
    require(sum(waits)>=0, 'Negative total wait duration')
    counts = {s: sum(v >= s for v in waits) for s in (0,1,2,3,5,10)}
    counts.update(negative=sum(x<0 for x in waits),equal=1, actions=actions, edits=edits, duration=1000*sum(waits),
                  waits=len(waits), one=counts[1])
    return counts


def batches(z, lang, split):
    base = f'{lang}/anonymized_{split}.'
    ids, times, sequences = (z.read(base+s).splitlines() for s in ('labels','time','seqs'))
    require(len(ids)==len(times)==len(sequences)==EXPECTED[lang, split], 'Row count')
    groups = defaultdict(list)
    for label, time, seq in zip(ids, times, sequences):
        require(label.isdigit() and time.isdigit(), 'Invalid label or time')
        groups[label].append(dict(parse(seq), time=int(time)))
    negatives = sum(r['negative'] for g in groups.values() for r in g)
    require(negatives == (0 if split=='train' else (2 if lang=='de' else 1)), 'Unexpected wait signs')
    used = []
    singletons = empty = 0
    for group in groups.values():
        if len(group) == 1:
            singletons += 1
        elif not sum(r['time'] for r in group):
            empty += len(group)
        else:
            used.append(group)
    used.sort(key=len, reverse=True)
    require(len(used)>=10, 'Too few groups for aggregate release')
    meta = dict(language=lang, split=split, source=len(ids), negative_waits=negatives, singletons=singletons,
                zero_batch_jobs=empty, jobs=sum(map(len,used)), batches=len(used),
                zero_job_times=sum(not r['time'] for g in used for r in g))
    return used, meta


def weights(rows, rule):
    """Use integer weights. A zero sum gives equal shares before mixing."""
    if isinstance(rule, tuple):
        threshold, base, q = rule
        a = weights(rows, 1 if threshold in ('0.3','0.5') else int(threshold))
        b = weights(rows, base)
        sa, sb = sum(a), sum(b)
        return [q*x*sb + (4-q)*y*sa for x,y in zip(a,b)]
    values = [r[rule] for r in rows]
    return values if sum(values) else [1]*len(rows)


def error(times, w):
    """Overcharges counted once. Check balance by the absolute-error identity."""
    s, total = sum(w), sum(times)
    require(len(w)==len(times) and s>0 and total>0 and min(w)>=0 and min(times)>=0, 'Bad batch')
    delta = [total*x-s*t for x,t in zip(w,times)]
    loss = sum(d for d in delta if d>0)
    require(2*loss==sum(map(abs,delta)), 'Unbalanced allocation')
    return F(loss,s)


def fmt(x):
    return f'{float(x):.10f}'


def train(z):
    chosen, grid, coverage = {}, [], []
    for source, target in LANG.items():
        groups, meta = batches(z, source, 'train')
        coverage.append(meta)
        clocks = [[r['time'] for r in g] for g in groups]
        pool = sum(map(sum,clocks))
        loss = {}
        for rule in CANDIDATES:
            loss[rule] = sum(error(t,weights(g,rule)) for g,t in zip(groups,clocks))
        best = min(loss,key=loss.get)
        chosen[target] = best
        for (threshold, base, q), value in loss.items():
            grid.append(dict(train=source, test=target, threshold_s=threshold, base=base,
                             wait_pct=25*q, pooled_pct=fmt(100*value/pool),
                             selected=int((threshold,base,q)==best)))
    return chosen, grid, coverage


def render(rows):
    f = io.StringIO()
    writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return f.getvalue().encode()


def emit(name, data, out):
    raw = render(data)
    if out:
        with (out / name).open('xb') as f:
            f.write(raw)
    else:
        require((HERE / name).read_bytes()==raw, 'Changed '+name)
    print(name, len(data), 'rows')


def diagnostic(language, groups):
    rows = [r for g in groups for r in g]
    assigned = F()
    fallback = 0
    for group in groups:
        total = sum(r['time'] for r in group)
        w = weights(group,'one')
        assigned += F(total*sum(v for r,v in zip(group,w) if r['edits']==0), sum(w))
        fallback += not sum(r['one'] for r in group)
    return dict(language=language, jobs=len(rows), time=sum(r['time'] for r in rows),
                exact=sum(r['duration']==r['time'] for r in rows),
                within_5pct=sum(20*abs(r['duration']-r['time'])<=r['time'] for r in rows),
                no_edits=sum(r['edits']==0 for r in rows),
                no_edit_time=sum(r['time'] for r in rows if not r['edits']),
                no_edit_assigned=fmt(assigned), zero_wait_batches=fallback,
                capped_jobs=sum(r['time']>300000 for r in rows))


def parts(language, groups, selected):
    for case in CASES:
        for i in range(5):
            block = groups[i::5]
            clocks = [[r['time'] for r in g] for g in block]
            if case == 'rotate':
                clocks = [t[1:]+t[:1] for t in clocks]
            elif case == 'cap':
                clocks = [[min(t,300000) for t in clock] for clock in clocks]
            totals = list(map(sum,clocks))
            fixed = [error(t,weights(g,'one')) for g,t in zip(block,clocks)]
            for method in RULES:
                rule = selected if method=='transfer' else method
                loss = [error(t,weights(g,rule)) for g,t in zip(block,clocks)]
                yield dict(language=language, clock=case, block=i+1, method=method,
                           batches=len(block), jobs=sum(map(len,block)), time=sum(totals),
                           excess=fmt(sum(loss)), sum_batch_fractions=fmt(sum(x/t for x,t in zip(loss,totals))),
                           one_wins=sum(a<b for a,b in zip(fixed,loss)),
                           ties=sum(a==b for a,b in zip(fixed,loss)))


def aggregate(data):
    grouped = defaultdict(list)
    for r in data:
        grouped[r['language'],r['clock'],r['method']].append(r)
    for (lang,case,method), rows in grouped.items():
        def total(k):
            return sum(F(str(r[k])) for r in rows)
        yield dict(language=lang, clock=case, method=method,
                   pooled_pct=f"{float(100*total('excess')/total('time')):.6f}",
                   macro_pct=f"{float(100*total('sum_batch_fractions')/total('batches')):.6f}",
                   one_wins=total('one_wins'), ties=total('ties'),
                   one_losses=total('batches')-total('one_wins')-total('ties'))


def evaluate(z,choices,coverage,out):
    data, diagnostics = [], []
    for lang in LANG:
        groups, meta = batches(z, lang, 'test')
        coverage.append(meta)
        diagnostics.append(diagnostic(lang,groups))
        data.extend(parts(lang,groups,choices[lang]))
    emit('coverage.csv',coverage,out)
    emit('clocks.csv',diagnostics,out)
    emit('groups.csv',data,out)
    emit('results.csv',list(aggregate(data)),out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,help='Local copy of the authors’ v1.0 ZIP')
    parser.add_argument('--out',type=Path,help='Create tables in a new folder instead of checking')
    parser.add_argument('--train-only',action='store_true')
    args = parser.parse_args()
    if args.out:
        args.out.mkdir()
    with load(args.archive) as z:
        choices, grid, coverage = train(z)
        emit('training.csv',grid,args.out)
        print('Target choices', choices)
        expected_grid = (HERE / 'choice-time.txt').read_text().splitlines()[1].split()[0]
        require(hashlib.sha256(render(grid)).hexdigest()==expected_grid, 'Training freeze mismatch')
        if args.train_only:
            return
        evaluate(z,choices,coverage,args.out)


if __name__=='__main__':
    main()
