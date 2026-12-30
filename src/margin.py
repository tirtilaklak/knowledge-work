"""Construct within-account transfers that attain the L1 gap bound, when possible."""
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path
import csv
import json
import argparse


def require(p, why):
    if not p:
        raise ValueError(why)


def load(path, second=False, segment=False):
    groups = defaultdict(dict)
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if second:
                if r['core'] != 'True' or r['clean'] != 'True':
                    continue
                key=r['account']
                doc=r['doc']
                t=F(r['segment'] if segment else r['units'])
                words=int(r['words'])
            else:
                key=r['language']+'-'+r['system']
                doc=r['document']
                t=F(r['observed_ms'])/1000
                words=int(r['source_words'])
            require(doc not in groups[key], "duplicate document")
            groups[key][doc]=(t,words,int(r['edits']))
    require((len(groups),set(map(len,groups.values())))==((24,{46}) if second else (12,{107})), "incomplete groups")
    return groups


def audit(groups):
    times, word, edit = {},{},{}
    for a,g in groups.items():
        t,w,e=map(sum, zip(*g.values()))
        require(min(t,w,e)>0, "empty account")
        for d,(actual,words,edits) in g.items():
            require(min(actual,words,edits)>=0,"negative")
            times[a,d]=F(actual)
            word[a,d]=F(t)*words/w
            edit[a,d]=F(t)*edits/e
    def delta(target):
        return sum(abs(x-edit[k])-abs(x-word[k]) for k,x in target.items())/2
    total=sum(times.values())
    initial=delta(times)
    near,far=(edit,word) if initial<0 else (word,edit)
    target=times.copy()
    need=abs(initial)/2
    capacity=F(0)
    steps=[]
    for a,g in sorted(groups.items()):
        send,receive=[],[]
        for d in sorted(g,key=int):
            u=near[a,d]
            v=far[a,d]
            y=times[a,d]
            if v<y<=u:
                send.append([d,y-v])
            elif u<=y<v:
                receive.append([d,v-y])
        capacity+=min(sum(x[1] for x in lst) for lst in (send,receive))
        while send and receive and need:
            q=min(send[-1][1],receive[-1][1],need)
            src,dst=send[-1][0],receive[-1][0]
            target[a,src]-=q
            target[a,dst]+=q
            steps.append(dict(account=a,source=src,destination=dst,seconds=str(q)))
            for lst in (send,receive):
                lst[-1][1]-=q
                if not lst[-1][1]:
                    lst.pop()
            need-=q
        require(sum(target[a,d] for d in g)==sum(times[a,d] for d in g),"account leak")
    require(min(target.values())>=0 and abs(delta(target))==2*need,"invalid path")
    moved=sum(abs(target[k]-t) for k,t in times.items())/2
    require(moved+need==abs(initial)/2,"cost mismatch")
    return dict(seconds=float(total),gap_pp=100*float(initial/total),lower_pct=50*float(abs(initial)/total),
                lower_seconds=float(abs(initial)/2),capacity_seconds=float(capacity),tied=not need,
                remaining_gap_seconds=float(2*need),transfers=steps)


def main(results, external):
    qe=external/'qe_documents.csv'
    doc=load(qe,True)
    seg=load(qe,True,True)
    data={'DivEMT':audit(load(results/'documents.csv')), 'QE4PE':audit(doc), 'segments':audit(seg)}
    amount=F(0)
    scale=F(0)
    for key,g in doc.items():
        t=sum(x[0] for x in g.values())
        u=sum(x[0] for x in seg[key].values())
        amount+=sum(abs(a-t*seg[key][d][0]/u) for d,(a,w,e) in g.items())/2
        scale+=t
    data['matched_account_clock_distance_pct']=100*float(amount/scale)
    # Keep all 24 account weights fixed, using each document-clock total.
    # Only the distribution within accounts is allowed to change.
    matched={}
    for ix,name in ((1,'source_words'),(2,'word_edits')):
        difference=F(0)
        for a,g in doc.items():
            t=sum(x[0] for x in g.values())
            u=sum(x[0] for x in seg[a].values())
            den=sum(x[ix] for x in g.values())
            difference+=sum(abs(t*x[ix]/den-t*seg[a][d][0]/u) for d,x in g.items())/2
        matched[name]=float(100*difference/scale)
    data['segment_shares_fixed_document_totals_pct']=matched
    (results/'margin.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
    for k,v in data.items():
        print(k,{j:x for j,x in v.items() if j!='transfers'} if isinstance(v,dict) else v)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--results',type=Path,default=Path('results'))
    p.add_argument('--external',type=Path,default=Path('replication/tables'))
    args=p.parse_args()
    main(args.results,args.external)
