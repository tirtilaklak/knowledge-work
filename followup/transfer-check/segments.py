"""Allocate the part of a document timer left outside all its segment intervals."""
import argparse
import csv
import hashlib
import sys
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import match_total as mt
import transfer as t

SRC = HERE.parents[1]/'replication'/'tables'
PLAN = '7ec5696a4148ac7a10757fb0d79bdeb20f191aa47ab6c908f1cc13c28da8be8b'
PINS = {'qe_clock_replay.csv':'e56b353d3f622b4edca531a52cb9eae238454fd461d89f5fae6e785ebd75a70f',
        'qe_documents.csv':'0a51ca0a2ccb60326879009cd6b00213cd70428b9e7e1c87b286442256cbb5b8'}
METHODS = ('gross','union','match','by_document','by_segment','count')


def inputs():
    def read(name):
        p = SRC/name
        t.require(hashlib.sha256(p.read_bytes()).hexdigest()==PINS[name],'Changed QE4PE input')
        with p.open(newline='') as f:
            rows = list(csv.DictReader(f))
        table = {(r['account'],int(r['doc'])):r for r in rows}
        t.require(len(table)==len(rows)==1104,'Assignment keys')
        return table
    times, docs = map(read, PINS)
    t.require(set(times) == set(docs),'Document coverage')
    groups = defaultdict(list)
    for key, r in times.items():
        y, gross, union = (int(r[k]) for k in ('filtered_us','segments_us','union_us'))
        n, seconds = (int(docs[key][k]) for k in ('segments','units'))
        t.require(0 <= union <= y and gross-union==int(r['overlap_us']) and
                  y-union==int(r['uncovered_us']) and y//1_000_000==seconds and n>0,
                  'Clock identity')
        groups[key[0]].append((key[1],y,seconds*1_000_000,gross,union,n))
    t.require(len(groups)==24 and len({key[1] for key in times})==46 and
              all(len(g)==46 for g in groups.values()),'Unbalanced cohorts')
    return groups


def split(weights, total):
    n = sum(weights)
    t.require(n>0 and total>=0,'Allocation totals')
    return [F(total*w,n) for w in weights]


def score(g, units=1, all_rules=True):
    goal = [r[units] for r in g]
    gross, net, counts = zip(*(r[3:] for r in g))
    total = sum(goal)
    remainder = total-sum(net)
    t.require(remainder>=0 and total>0, 'Negative remainder')
    def add(w):
        return [u+v for u,v in zip(net,split(w,remainder))]
    # A one-document omission can leave no measured interval at all.
    # The only remaining file must receive the total. For larger zero
    # coverage groups we do not invent proportions.
    if len(g) == 1 and not sum(net):
        errors = dict(union=F(0), match=F(0), by_segment=F(0))
        if all_rules:
            errors.update(gross=F(0), by_document=F(0), count=F(0))
        return total, errors
    rules = dict(union=split(net,total),match=mt.predict(gross,net,total),by_segment=add(counts))
    if all_rules:
        rules.update(gross=split(gross,total),by_document=add([1]*len(g)),count=split(counts,total))
    return total, {k:mt.gap(v,goal) for k,v in rules.items()}


def pooled(scores, k):
    return 100*sum(e[k] for n,e in scores)/sum(n for n,e in scores)


def outputs():
    groups = inputs()
    results, stress, coverage = [],[],[]
    for lang in ('ita','nld','both'):
        subset = [v for k,v in groups.items() if lang=='both' or k.startswith(lang+'_')]
        t.require(len(subset)==(24 if lang=='both' else 12),'Language selection')
        rows = [r for g in subset for r in g]
        times = sum(r[1] for r in rows)
        left = sum(r[1]-r[4] for r in rows)
        coverage.append(dict(language=lang,accounts=len(subset),documents=len(rows),total_us=times,
                             uncovered_us=left,uncovered_pct=t.fmt(F(100*left,times)),
                             over_gross_documents=sum(r[1]>r[3] for r in rows),
                             over_gross_accounts=sum(sum(r[1]-r[3] for r in g)>0 for g in subset)))
        primary = [score(g) for g in subset]
        rounded = [score(g,2) for g in subset]
        omit_account = [primary[:i]+primary[i+1:] for i in range(len(primary))]
        omit_doc = [[score([r for r in g if r[0]!=doc],1,False) for g in subset]
                    for doc in sorted({r[0] for r in rows})]
        for k in METHODS:
            wins = sum(e['by_segment'] < e[k] for n,e in primary)
            ties = sum(e['by_segment'] == e[k] for n,e in primary)
            results.append(dict(language=lang,method=k,error_pct=t.fmt(pooled(primary,k)),
                                whole_seconds_pct=t.fmt(pooled(rounded,k)),
                                segment_remainder_wins=wins,ties=ties,losses=len(subset)-wins-ties))
        for k in ('match','union'):
            for omission, sets in [('account',omit_account),('document',omit_doc)]:
                gaps = [pooled(s,k)-pooled(s,'by_segment') for s in sets]
                stress.append(dict(language=lang,against=k,omitted=omission,comparisons=len(gaps),
                                   segment_remainder_wins=sum(x>0 for x in gaps),
                                   ties=gaps.count(0),losses=sum(x<0 for x in gaps),
                                   smallest_gain_pp=t.fmt(min(gaps)),largest_gain_pp=t.fmt(max(gaps))))
    return [('segments.csv',results),('segments-stress.csv',stress),('segments-coverage.csv',coverage)]


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path)
    args = parser.parse_args()
    if args.out:
        args.out.mkdir()
    t.require(hashlib.sha256((HERE/'segments-plan.md').read_bytes()).hexdigest()==PLAN,'Plan changed')
    for file,data in outputs():
        t.emit(file,data,args.out)
