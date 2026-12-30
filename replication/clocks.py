"""Replay QE4PE logs. Data stay in memory unless --logs selects a local directory.
Public slot labels are retained. Translated text and event timestamps are omitted.
"""
import argparse, csv, hashlib, io, time, urllib.request
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from check import require,save,score,QE_HASH
BASE=Path(__file__).resolve().parent
SEC=1_000_000

def payload(r,folder):
    if folder is None:
        for attempt in range(3):
            try:
                with urllib.request.urlopen(r['url'],timeout=90)as f:data=f.read()
                break
            except OSError:
                if attempt==2:raise
                time.sleep(attempt+1)
    else:data=(folder/r['name']).read_bytes()
    require(len(data)==int(r['bytes']) and hashlib.sha256(data).hexdigest()==r['sha256'],'source bytes')
    return data

def intervals(seq):
    p=sorted(seq)
    return [(a,b)for a,b in zip(p,p[1:])if 0<b-a<=300*SEC]

def microseconds(seq):
    return sum(b-a for a,b in seq)

def union(seq):
    merged=[]
    for a,b in sorted(seq):
        if merged and a<=merged[-1][1]: merged[-1]=(merged[-1][0],max(merged[-1][1],b))
        else:merged.append((a,b))
    return merged

def parse(row):
    events=defaultdict(list); starts=defaultdict(int); prior=defaultdict(int)
    for rec in csv.DictReader(io.StringIO(row.decode('utf-8-sig'))):
        d=int(rec['filename'].removeprefix('doc'))
        if rec['event_type']=='start':
            if starts[d]: prior[d]+=microseconds(intervals([t for t,_ in events[d]]))
            events[d]=[];starts[d]+=1
        t=datetime.fromisoformat(rec['time'])
        us=(t.toordinal()*86400+t.hour*3600+t.minute*60+t.second)*SEC+t.microsecond
        events[d].append((us,rec['text_id']))
    return events,starts,prior

def run(path,folder,processed):
    require(hashlib.sha256(processed.read_bytes()).hexdigest()==QE_HASH,'QE4PE hash')
    segment={}
    with open(processed,encoding='utf-8',newline='') as f:
        for r in csv.DictReader(f):
            key=(r['tgt_lang']+'_'+r['translator_main_id'],int(r['doc_id']),int(r['segment_in_doc_id'])-1)
            require(key not in segment,'duplicate input segment')
            segment[key]=int(r['segment_edit_time_filtered'])
    with open(path/'qe_documents.csv',newline='')as f:
        docs=[{k:int(v)if k not in ('account','challenge','clean','core')else v for k,v in r.items()} for r in csv.DictReader(f)]
    with open(BASE/'sources.csv')as f: files=[r for r in csv.DictReader(f) if r['name'].startswith('main_')]
    require(len(files)==24,'log count')
    output=[];alt=[]
    for r in files:
        account=r['name'].removeprefix('main_eng-').removesuffix('_logs.csv')
        events,starts,prior=parse(payload(r,folder))
        for a in [r for r in docs if r['account']==account]:
            d=a['doc'];alltimes=[];byseg=defaultdict(list)
            for t,seg in events[d]:
                alltimes.append(t)
                if seg:
                    i=int(float(seg))
                    require(0<=i<a['segments'],'segment outside document')
                    byseg[i].append(t)
            timed=intervals(alltimes)
            pieces=[intervals(byseg[i])for i in range(a['segments'])]
            for i,seq in enumerate(pieces):
                require(microseconds(seq)//SEC==segment[account,d,i],'segment replay mismatch')
            summed=sum(microseconds(p)//SEC for p in pieces)
            gross=sum(microseconds(p)for p in pieces)
            net=microseconds(union([i for p in pieces for i in p]))
            filtered=microseconds(timed)
            raw=max(alltimes)-min(alltimes)
            require(0<=net<=filtered<=raw and starts[d]>0,'event coverage')
            output.append(dict(account=account,doc=d,starts=starts[d],prior_us=prior[d],all_visits_us=prior[d]+filtered,filtered_us=filtered,segments_us=gross,
              overlap_us=gross-net,uncovered_us=filtered-net,union_us=net,doc_diff_s=filtered//SEC-a['units'],
              segments_diff_s=summed-a['segment'],raw_diff_s=raw//SEC-a['raw']))
            alt.append(dict(a,units=net//SEC))
    require(len(output)==len(docs)==1104 and len({(r['account'],r['doc']) for r in output})==1104,'matched editor-documents')
    save(path/'qe_clock_replay.csv',output)
    save(path/'qe_clock_union.csv',[score(alt)])
    # Exact microseconds isolate the influence of integer-second rounding.
    variants=[]
    idx={(r['account'],r['doc']):r for r in output}
    for field in ('filtered_us','segments_us','union_us','all_visits_us'):
        rows=[dict(a,units=idx[a['account'],a['doc']][field])for a in docs]
        variants.append(dict(clock=field,**score(rows)))
    save(path/'qe_clock_microseconds.csv',variants)
    save(path/'qe_clock_worker_drop.csv',[
        dict(clock=k,omitted=account,**score([r for r in vals if r['account']!=account]))
        for k,vals in [('segments',[dict(r,units=r['segment'])for r in docs]),('union',alt)]
        for account in sorted({r['account']for r in docs})])
    print('editor-docs',len(output),'extra starts',sum(r['starts']-1 for r in output))
    for key in ['doc_diff_s','segments_diff_s','raw_diff_s','overlap_us','uncovered_us','union_us']:
        print(key,'nonzero',sum(r[key]!=0 for r in output),'sum',sum(r[key] for r in output))
    require(not any(r[k] for r in output for k in ('doc_diff_s','segments_diff_s','raw_diff_s')), 'raw replay mismatch')
    print('segment interval union',score(alt))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True,help='check.py output directory')
    p.add_argument('--qe4pe',type=Path,required=True,help='path to processed_main.csv')
    p.add_argument('--logs',type=Path,help='local log files, downloaded in memory when omitted')
    args=p.parse_args();run(args.out,args.logs,args.qe4pe)
