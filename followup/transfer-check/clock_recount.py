"""Second calculation from the source ZIP. No imports from the study code."""
import argparse
import csv
import hashlib
import io
import math
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
URL = 'https://github.com/Unbabel/translator2vec/releases/download/v1.0/keystrokes_dataset.zip'
DIGEST = '20cd6e4aaac6d2bc43131c57691509c07e12c2c69df61e564b1fb73475434a3b'


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def close(value, printed):
    check(abs(value - float(printed)) < 1e-8, f'Recount {value} vs published {printed}')


def read(name):
    with (HERE/name).open(newline='') as f:
        return list(csv.DictReader(f))


def groups(z, lang):
    def lines(ext):
        return z.read(lang+'/anonymized_test.'+ext).splitlines()
    result = defaultdict(list)
    ids, times, seqs = map(lines,('labels','time','seqs'))
    check(len(ids)==len(times)==len(seqs)=={'de':9724,'fr':9441}[lang], 'Counts')
    for key, clock, stream in zip(ids,times,seqs):
        values = stream.split(b'\t')
        check(values.pop()==b'S:None','No stop')
        waits = [int(v.split(b':')[1]) for v in values if v[:2]==b'W:']
        result[key].append((int(clock), waits, len(values)-len(waits)))
    return [g for g in result.values() if len(g)>1 and sum(x for x,_,_ in g)]


def shares(v):
    s = sum(v)
    return [x/s for x in v] if s else [1/len(v)]*len(v)


def blend(x,y,w):
    return [(1-w)*a+w*b for a,b in zip(x,y)]


def norm(x,y):
    return math.fsum(abs(u-v) for u,v in zip(x,y))/2


def worst(pairs):
    """Bisection on loss/time, independent of the main exact optimizer."""
    low, high = 0,1
    for _ in range(55):
        mid = (low+high)/2
        gap = math.fsum(max(e-mid*t for e,t in choices) for choices in pairs)
        if gap > 0:
            low = mid
        else:
            high = mid
    return 100*low


def possible(d):
    """Enumerate attainable sums using a set of counts in seconds."""
    check(all(x%1000==0 for x in d),'Unexpected units')
    stop = sum(d)//2000
    values = {0}
    for step in sorted(set(d)):
        if step == 0 or step > stop*1000:
            continue
        step_s = step//1000
        count = d.count(step)
        # At most count jobs of this size can appear on the smaller side.
        before = list(values)
        for j in range(1,count+1):
            delta = j*step_s
            values.update(x+delta for x in before if x+delta <= stop)
            if stop in values:
                return 1000*stop
    return 1000*max(values)


def check_case(records, lang, limit):
    rows = [r for r in read('intervals.csv') if (r['language'],int(r['limit_s']))==(lang,limit)]
    ties = [r for r in read('interval-ties.csv') if (r['language'],int(r['limit_s']))==(lang,limit)]
    def data(name):
        hit, = [r for r in read(name) if (r['language'],int(r['limit_s']))==(lang,limit)]
        return hit
    adaptive = data('match-total.csv')
    cap_data = data('interval-coverage.csv')
    radius = data('radius.csv')
    ends = defaultdict(list)
    errors = defaultdict(float)
    targets = defaultdict(int)
    separation, front, back, diam, cert = 0,0,0,0,0
    points = {0,0.5,1}
    for r in ties:
        points.add(float(r['from_pct'])/100)
    for batch in records:
        original, events, actions = zip(*batch)
        u = [1000*sum(ws) for ws in events]
        rem = [1000*sum(max(0,x-limit) for x in ws) for ws in events]
        c = [x-y for x,y in zip(u,rem)]
        check(min(c)>=0 and all(x>=d for x,d in zip(original,rem)),'Check clamping')
        weights = dict(full=shares(u), capped=shares(c), half=blend(shares(u),shares(c),0.5),
                       one=shares([sum(w>0 for w in ws) for ws in events]),
                       transfer=blend(shares(actions),shares([sum(w>=10 for w in ws) for ws in events]),
                                      .75 if lang=='de' else .5))
        d, raw = sum(rem), sum(original)
        times = [raw,raw-d] + [v for v in [sum(c),sum(u)] if raw-d < v < raw]
        def estimate(total):
            fraction = min(1,max(0,(sum(u)-total)/d)) if d else 0
            return [total*x for x in shares(blend(u,c,fraction))]
        losses = {k:[] for k in [*weights,'match']}
        for total in times:
            base = [x - ((raw-total)/d if d else 0)*y for x,y in zip(original,rem)]
            losses['match'].append((norm(estimate(total),base),total))
            if total in (raw,raw-d):
                for k,w in weights.items():
                    losses[k].append((norm([total*x for x in w],base),total))
        for k,v in losses.items():
            ends[k].append(v)
        for f in points:
            goal = [x-f*y for x,y in zip(original,rem)]
            total = raw-f*d
            targets[f] += total
            errors[f,'match'] += norm(estimate(total),goal)
            for k,w in weights.items():
                errors[f,k] += norm([total*x for x in w],goal)
        # Intersect each job's cumulative excess interval with the two halves.
        before = 0
        first, last = [], []
        for x,y in zip(original,rem):
            cut = max(0,min(before+y,d/2)-before)
            first.append(x-cut)
            last.append(x-(y-cut))
            before += y
        assigned = estimate(raw-d/2)
        separation += norm(first,last)
        front += norm(first,assigned)
        back += norm(last,assigned)
        diam += possible(rem)
        cert += norm(u,original)+abs(sum(u)-raw)/2
    check(int(cap_data['jobs'])==sum(map(len,records)), 'Job count')
    check(int(cap_data['batches'])==len(records),'Batch count')
    for f,k in [(0,'recorded'),(1,'remaining')]:
        close(targets[f],cap_data[k])
    for r in rows+[dict(adaptive,method='match')]:
        k = r['method']
        close(worst(ends[k]),r['separate_worst_pct'])
        for f,key in [(0,'original_pct'),(0.5,'half_pct'),(1,'removed_pct')]:
            close(100*errors[f,k]/targets[f],r[key])
    for r in ties:
        f = float(r['from_pct'])/100
        close(100*errors[f,'full']/targets[f],100*errors[f,r['against']]/targets[f])
    close(100*cert/targets[1],adaptive['discrepancy_bound_pct'])
    for x,k in [(separation,'separation_pct'),(front,'front_pct'),(back,'back_pct')]:
        close(100*x/targets[.5],adaptive[k])
    close(diam,radius['diameter'])
    close(50*diam/targets[.5],radius['best_worst_pct'])
    print(lang,limit,'seconds. Independent recount passed.',flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path)
    args = parser.parse_args()
    if args.archive:
        raw = args.archive.read_bytes()
    else:
        with urlopen(URL,timeout=90) as stream:
            raw = stream.read(6_100_000)
    check(hashlib.sha256(raw).hexdigest()==DIGEST,'Archive changed')
    with ZipFile(io.BytesIO(raw)) as z:
        for lang in ('de','fr'):
            records = groups(z,lang)
            for limit in (10,5,30):
                check_case(records,lang,limit)


if __name__ == '__main__':
    main()
