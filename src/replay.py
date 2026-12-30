"""Python 3.10+. No uploaded texts or individual participant identifiers in results."""
import argparse
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import median
from urllib.request import urlopen

URL = "https://huggingface.co/datasets/GroNLP/divemt/resolve/9abd1d1cea118ad7a9946e7f1f5a1a29c2a01762/main.tsv"
DIGEST = "d54867ff860c36a24649266b54d7638a7d503d74ce98a71627af180d92b2f8d9"
MODES = ("pe1", "pe2", "ht")
LANG = ("ara", "ita", "nld", "tur", "ukr", "vie")
APPENDIX = set("541 1003 31 32 243 284 331 332 403 412 503 1001 1021 1061 1072 1074".split())
METHODS = ("words", "edits", "equal", "chars", "half")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    if path is None:
        with urlopen(URL, timeout=150) as resp:
            data = resp.read(85514665)
    else:
        data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == DIGEST, "Wrong snapshot or incomplete file")
    out = []
    for row in csv.DictReader(io.TextIOWrapper(io.BytesIO(data), encoding="utf-8", newline=""), delimiter="\t"):
        unit = row["unit_id"].split("-")
        i = row["item_id"].removeprefix("flores101-main-")
        d, l, m = row["doc_id"], row["lang_id"], row["task_type"]
        require(unit[2:5] == [l, d, m] and d + unit[5] == i and len(unit)==6, "id mismatch")
        t = int(row["event_time"])
        e = Decimal(row["edit_time"])*1000
        require(e == int(e) and min(t,e) >= 0 and Decimal(row["time_s"])*1000 == t, "clock mismatch")
        v = Decimal(row["tot_edits"]) if m!="ht" else 0
        require(v == int(v) and v>=0, "bad edit count")
        out.append(dict(doc=int(d), item=i, lang=l, mode=m, person=row["subject_id"], t=t, edit_clock=int(e),
                        words=int(row["src_len_wrd"]), chars=int(row["src_len_chr"]), edits=int(v),
                        same=row["mt_text"]==row["tgt_text"], source=row["flores_id"]))
    validate(out)
    return out


def validate(rows):
    counts = Counter((r["item"], r["lang"], r["mode"]) for r in rows)
    ids = set(x[0] for x in counts)
    require(len(ids) == 430 and len(rows)==7740 and
            all(counts[i,l,m]==1 for i in ids for l in LANG for m in MODES), "assignment grid")
    require(len({(r["source"],r["item"],r["words"],r["chars"]) for r in rows})==430
            and len({r["source"] for r in rows})==430, "source disagreement")
    require(len({r["person"] for r in rows})==18 and
            len({(r["lang"],r["doc"],r["mode"],r["person"]) for r in rows})==107*18, "worker grid")
    require(all(r["words"]>0 and r["chars"]>0 for r in rows), "invalid length")


def aggregate(rows, sentence=False, by_person=False):
    ledger = defaultdict(lambda: defaultdict(Counter))
    for r in rows:
        account = (r["lang"],r["mode"]) + ((r["person"],) if by_person else ())
        unit = int(r["item"]) if sentence else r["doc"]
        c = ledger[account][unit]
        for name in ("words","edits","chars","t"):
            c[name] += r[name]
        c["items"] += 1
        c["same"] += int(r["same"])
    return ledger


def allocate(ledger):
    projects = []
    for key, docs in sorted(ledger.items()):
        totals = sum(docs.values(),Counter())
        time = totals["t"]
        require(time>0, "empty account")
        assigned = Counter()
        for unit, c in sorted(docs.items()):
            a = {"equal":time/len(docs)}
            for k in ("words","edits","chars"):
                a[k] = time*c[k]/totals[k] if totals[k] else a["equal"]
            a["half"] = (a["words"]+a["edits"])/2
            assigned.update(a)
            projects.append((key,unit,c,a))
        require(all(math.isclose(assigned[k],time,rel_tol=1e-12) for k in METHODS), "unbalanced")
    return projects


def loss(projects, weight):
    return math.fsum(abs(c["t"]-((1-weight)*a["words"]+weight*a["edits"])) for _,_,c,a in projects)/2


def summarize(projects, label):
    total = sum(c["t"] for _,_,c,_ in projects)
    require(total>0, "no time")
    p = {k:math.fsum(abs(c["t"]-a[k]) for _,_,c,a in projects)*50/total for k in METHODS}
    floor = sum(c["t"] for _,_,c,a in projects if a["edits"]==0)
    require(p["edits"]+1e-8>=100*floor/total, "lower bound")
    return dict(sample=label,units=len(projects),seconds=total/1000, **{k:round(v,7) for k,v in p.items()},
                gap_pp=round(p["edits"]-p["words"],7),zero_weight_s=floor/1000)


def folding(rows):
    trials = []
    for parity in [0,1]:
        train, test = [allocate(aggregate([r for r in rows if r["doc"]%2==p])) for p in (1-parity,parity)]
        best=min(range(21),key=lambda n:loss(train,n/20))
        trials.append(dict(test="odd" if parity else "even", edit_share=best/20,**summarize(test,"fold"),
                           fitted_s=round(loss(test,best/20)/1000,6),
                           words_s=round(loss(test,0)/1000,6),edits_s=round(loss(test,1)/1000,6)))
    return trials


def table(out,name,rows):
    with (out/(name+".csv")).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def run(rows,out):
    out.mkdir(parents=True,exist_ok=True)
    omit={r["item"] for r in rows if r["t"]>=2700000}
    alt={r["item"] for r in rows if r["edit_clock"]>=2700000}
    broken={r["doc"] for r in rows if r["item"] in omit}
    pe=[r for r in rows if r["mode"]!="ht"]
    base=[r for r in pe if r["item"] not in omit]
    ledger=aggregate(base)
    projects=allocate(ledger)
    stats=[summarize(projects,"event")]
    for name,rs in [("other_clock_and_filter",[dict(r,t=r["edit_clock"]) for r in pe if r["item"] not in alt]),
                    ("other_clock_same_filter",[dict(r,t=r["edit_clock"]) for r in base]),
                    ("printed_list",[r for r in pe if r["item"] not in APPENDIX]),
                    ("all",pe), ("capped",[dict(r,t=min(300000,r["t"])) for r in base]),
                    ("complete_docs",[r for r in pe if r["doc"] not in broken])]:
        stats.append(summarize(allocate(aggregate(rs)),name))
    stats += [summarize(allocate(aggregate(base,sentence=True)),"sentence"),
              summarize(allocate(aggregate(base,by_person=True)),"person")]
    table(out,"sensitivity",stats)
    table(out,"accounts",[summarize(allocate({k:v}),"-".join(k)) for k,v in sorted(ledger.items())])
    table(out,"documents",[dict(language=k[0],system=k[1],document=u,items=c["items"],unchanged=c["same"],
            source_words=c["words"],source_chars=c["chars"],edits=c["edits"],observed_ms=c["t"],
            **{m+"_ms":round(a[m],6) for m in METHODS}) for k,u,c,a in projects])
    dropped=[]
    for field in ("lang","doc"):
        for value in sorted({r[field] for r in base}):
            reduced=[r for r in base if r[field]!=value]
            dropped.append(summarize(allocate(aggregate(reduced)),field+"-"+str(value)))
    table(out,"omissions",dropped)
    table(out,"folds",folding(base))
    facts={"input_sha256":DIGEST, "event_exclusions":sorted(omit),"timer_exclusions":sorted(alt),
           "printed_exclusions":sorted(APPENDIX),"excluded_docs":sorted(broken),
           "account_count":len(ledger),"source_documents":len({r["doc"]for r in base}),
           "worker_count":len({r["person"]for r in base}),"pe_rows":len(base),
           "zero_edit_documents":sum(c["edits"]==0 for _,_,c,a in projects),
           "clock_disagreements":sum(r["t"]!=r["edit_clock"]for r in rows)}
    for label,f in [("exact",lambda r:r["same"]),("no_edits",lambda r:r["edits"]==0),
                    ("both",lambda r:r["edits"]==0 and r["same"])]:
        ts=[r["t"] for r in base if f(r)]
        facts[label]={"n":len(ts),"ms":sum(ts),"median_ms":median(ts)}
    (out/"coverage.json").write_text(json.dumps(facts,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print(stats[0])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,help="main.tsv from the exact DivEMT revision, downloaded if omitted")
    p.add_argument("--output",type=Path,default=Path("results"))
    args=p.parse_args()
    run(read(args.source),args.output)
