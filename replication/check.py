"""Independent DivEMT calculation and external QE4PE check. Python 3.9+, stdlib.
python3 check.py --divemt path/to/main.tsv --qe4pe path/to/processed_main.csv --out path/to/tables
"""
import argparse, csv, hashlib, itertools, json
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

DIV_HASH="d54867ff860c36a24649266b54d7638a7d503d74ce98a71627af180d92b2f8d9"
QE_HASH="2514cc0d6bc2a47bef85395e5dc3e386a5b90dd979d1d57c1cb08b1ec60bc02d"
DROP={1003,541,1001,1021,1061,1072,1074,132,243,284,31,32,331,332,403,503,412}
BAD={28,13,17,18,51}
def require(ok,reason):
    if not ok: raise ValueError(reason)

def rows(path,digest,n,sep):
    require(hashlib.sha256(path.read_bytes()).hexdigest()==digest, 'wrong input hash')
    with path.open(encoding='utf-8',newline='') as stream:
        data=list(csv.DictReader(stream,delimiter=sep))
    require(n==len(data)==len({r['unit_id']for r in data}),'coverage or duplicate')
    return data

def lev(a,b):
    """Unit insertion, deletion or replacement. No shifts or normalization."""
    x,y=a.split(),b.split()
    old=list(range(len(y)+1))
    for i,w in enumerate(x,1):
        new=[i]
        for j,v in enumerate(y,1):
            new.append(min(new[-1]+1,old[j]+1,old[j-1]+(w!=v)))
        old=new
    return old[-1]

def dim(n,weight):
    t=sum(weight)
    return (weight,t) if t else ([1]*n,n)

def excess(account,edits=20,other='words'):
    # Sum ONLY surpluses. No floating arithmetic or per-document rounding.
    n=len(account)
    a,A=dim(n,[r[other]for r in account])
    b,B=dim(n,[r['edits']for r in account])
    nums=[(20-edits)*x*B+edits*y*A for x,y in zip(a,b)]
    den=20*A*B
    times=[r['units']for r in account];total=sum(times)
    require(sum(nums)==den and min(nums)>=0 and min(times)>=0 and total>0,'bad weights or clock')
    resid=[total*w-den*t for w,t in zip(nums,times)]
    require(sum(resid)==0,'time conservation')
    return F(sum(r for r in resid if r>0),den)

def separate(R):
    acc=defaultdict(list)
    for r in R:acc[r['account']].append(r)
    require(len({tuple(sorted(u['doc']for u in v)) for v in acc.values()})==1,'unpaired groups')
    for g in acc.values():
        require(len({r['doc']for r in g})==len(g),'repeated document')
    return acc

def score(R):
    acc=separate(R)
    times=sum(r['units']for r in R)
    s={'accounts':len(acc),'documents':len({r['doc']for r in R}),'account_documents':len(R),'units':times,
       'zero_timers':sum(r['units']==0 for r in R),'zero_edits':sum(r['edits']==0 for r in R),
       'zero_edit_units':sum(r['units']for r in R if not r['edits'])}
    methods={'words':(0,'words'),'edits':(20,'words'),'equal':(0,'one'),'mix50':(10,'words'),'chars':(0,'chars')}
    losses={key:sum(excess(a,*args)for a in acc.values())/times for key,args in methods.items()}
    losses['edits_minus_words']=losses['edits']-losses['words']
    diffs=[(excess(a)-excess(a,0))/sum(r['units']for r in a) for a in acc.values()]
    s.update({k:round(float(v),10)for k,v in losses.items()})
    s['edits_better']=sum(x<0 for x in diffs)
    s['tied']=sum(x==0 for x in diffs)
    s['edits_worse_5pp']=sum(x>=F(1,20)for x in diffs)
    s['edits_better_5pp']=sum(x<=-F(1,20)for x in diffs)
    return s

def div_rows(path):
    D=rows(path,DIV_HASH,7740,'\t')
    modes={'pe1','pe2','ht'}; languages={'ita','nld','ara','vie','tur','ukr'}
    expected=set(itertools.product(languages,modes, {r['item_id']for r in D}))
    require(len(expected)==7740 and expected=={(r['lang_id'],r['task_type'],r['item_id'])for r in D},'DivEMT assignments')
    ix=lambda r:int(r['item_id'].split('-')[-1])
    require({ix(r)for r in D if int(r['event_time'])>=2700000}==DROP,'DivEMT exclusions')
    require(all(int(r['event_time'])>=0 for r in D),'negative event')
    agg=defaultdict(list)
    for r in D:
        if r['task_type']!='ht' and ix(r) not in DROP:
            agg[r['lang_id']+'_'+r['task_type'],int(r['doc_id'])].append(r)
    require(len(agg)==1284 and sum(map(len,agg.values()))==4956,'DivEMT coverage')
    return [dict(account=a,doc=d,one=1,units=sum(int(r['event_time'])for r in v),
      words=sum(int(r['src_len_wrd'])for r in v),chars=sum(int(r['src_len_chr'])for r in v),
      edits=sum(int(float(r['tot_edits']))for r in v),lev=sum(lev(r['mt_text'],r['tgt_text'])for r in v))
      for (a,d),v in sorted(agg.items())]

def qe_rows(path):
    D=rows(path,QE_HASH,8100,',')
    acc=lambda r:r['tgt_lang']+'_'+r['translator_main_id']
    slots={acc(r)for r in D};qa={acc(r)for r in D if r['qa_pe_annotator_id']}
    require(len(slots)==25 and len(qa)==24 and slots-qa=={'nld_no_highlight_t4'},'QE4PE slot counts')
    ids={(acc(r),int(r['segment_id']))for r in D}
    require(ids==set(itertools.product(slots,range(1,325))),'QE4PE segment coverage')
    require({int(r['doc_id'])for r in D if r['has_issue']=='True'}==BAD,'issue flag')
    agg=defaultdict(list);checks=defaultdict(set)
    for r in D:
        d=int(r['doc_id']);agg[acc(r),d].append(r)
        if d not in BAD:checks[r['tgt_lang'],r['segment_id']].add((d,r['mt_text'],r['src_text'],r['src_num_words']))
    require(all(len(z)==1 for z in checks.values()),'draft or source mismatch')
    out=[]
    for (a,d),v in sorted(agg.items()):
        def timer(field):
            t={int(r[field]) for r in v}
            require(len(t)==1 and min(t)>=0,'document clock')
            return min(t)
        out.append(dict(account=a,doc=d,one=1,units=timer('doc_edit_time_filtered'),raw=timer('doc_edit_time'),
          segment=sum(int(r['segment_edit_time_filtered'])for r in v),supplied=sum(int(r['tot_words_edits'])for r in v),
          words=sum(int(r['src_num_words'])for r in v),chars=sum(int(r['src_num_chars'])for r in v),
          edits=sum(lev(r['mt_text'],r['pe_text'])for r in v),clean=d not in BAD,
          core=a in qa,challenge=any(r['has_added_critical_error']=='True'for r in v),segments=len(v)))
    require(len(out)==1275,'QE4PE accounts')
    return out

def pool(R):
    p=defaultdict(list)
    for r in R:p[r['account'].rsplit('_',1)[0],r['doc']].append(r)
    return [dict(account=a,doc=d,one=1,**{k:sum(r[k]for r in s)for k in ('units','edits','chars','words')})
       for (a,d),s in sorted(p.items())]

def folds(Q):
    outputs=[]
    for test in (0,1):
        train=separate([r for r in Q if r['doc']%2!=test])
        hold=separate([r for r in Q if r['doc']%2==test])
        weight=min(range(21),key=lambda w:sum(excess(a,w)for a in train.values()))
        t=sum(r['units']for a in hold.values()for r in a)
        outputs.append(dict(test_parity=test,edit_share=weight/20,seconds=t,**{
           k:round(float(sum(excess(a,w)for a in hold.values())/t),10)
           for k,w in [('words',0),('edits',20),('held_mix',weight)]}))
    return outputs

def save(path,records):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');w.writeheader();w.writerows(records)

def run(div,qe,out):
    require(lev('a x c','a b c')==lev('a b','b')==lev('a','a b')==1 and lev('a b','b a')==2,'lev test')
    require(excess([{'units':5,'words':1,'edits':0},{'units':1,'words':1,'edits':0}])==2,'fallback')
    out.mkdir(exist_ok=True,parents=True)
    A=div_rows(div);B=qe_rows(qe)
    C=[r for r in B if r['core'] and r['clean']]
    require(len(C)==1104,'primary documents')
    zero={r['doc']for r in C if r['units']==0};challenge={r['doc']for r in C if r['challenge']}
    variants={'DivEMT_ms':A,'DivEMT_lev_ms':[dict(r,edits=r['lev'])for r in A],
     'QE4PE_s':C,'no_challenge_docs':[r for r in C if r['doc']not in challenge],
     'positive_docs':[r for r in C if r['doc']not in zero],
     'raw_doc':[dict(r,units=r['raw'])for r in C],
     'summed_segments':[dict(r,units=r['segment'])for r in C],
     'supplied_edits':[dict(r,edits=r['supplied'])for r in C],
     'all_editors':[r for r in B if r['clean']],
     'all_documents':[r for r in B if r['core']],
     'all_rows':B,'pool_editors':pool(C)}
    for cut in ('ita','nld','no_highlight','oracle','supervised','unsupervised'):
        variants[cut]=[r for r in C if cut==r['account'][:3] or cut==r['account'][4:-3]]
    summary=[dict(case=k,**score(v))for k,v in variants.items()]
    save(out/'comparisons.csv',summary)
    save(out/'qe_accounts.csv',[dict(account=a,**score(v))for a,v in sorted(separate(C).items())])
    save(out/'qe_documents.csv',C)
    save(out/'qe_omit.csv',[dict(omitted=d,**score([r for r in C if r['doc']!=d]))for d in sorted({r['doc']for r in C})])
    save(out/'qe_worker_drop.csv',[dict(omitted=a,**score([r for r in C if r['account']!=a]))for a in sorted(separate(C))])
    save(out/'qe_folds.csv',folds(C))
    save(out/'qe_group_drop.csv',[dict(omitted=k,**score([r for r in C if r not in variants[k]]))
         for k in ['ita','nld','oracle','supervised','unsupervised','no_highlight']])
    print('seconds QE4PE / milliseconds DivEMT. Gaps in percentage points')
    for r in summary: print(r['case'],r['units'],r['words'],r['edits'],round(100*r['edits_minus_words'],4),r['edits_better'])
    print('Excluded challenge documents in sensitivity', sorted(challenge),'zero clock documents',sorted(zero))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['divemt','qe4pe','out']:p.add_argument('--'+name,type=Path,required=True)
    args=p.parse_args()
    run(args.divemt,args.qe4pe,args.out)
