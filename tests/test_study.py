import csv
from collections import defaultdict, Counter
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import sys
import unittest

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/'src'),str(P/'replication')]
import replay, margin, clocks, check


def csv_rows(path):
    with (P/path).open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def confirm(entries, transfers):
    """Read a certificate without invoking the program that chose the transfers."""
    y={}; w={}; e={}
    for name,group in entries.items():
        t=sum(row[0]for row in group.values())
        for i,row in group.items():
            y[name,i]=row[0]
            for m,k in ((w,1),(e,2)):
                m[name,i]=t*row[k]/sum(v[k] for v in group.values())
    z=y.copy()
    for record in transfers:
        key=record['account'],record['source']
        dest=record['account'],record['destination']
        amount=Q(record['seconds'])
        if key==dest or amount<=0 or amount>z[key]:
            raise ValueError('invalid transfer')
        z[key]-=amount
        z[dest]+=amount
    def over(a,b):
        return sum(max(0,a[i]-b[i]) for i in a)
    if over(z,w)!=over(z,e) or 2*over(y,z)!=abs(over(y,w)-over(y,e)):
        raise ValueError('unproved bound')
    return over(y,z)


class Study(unittest.TestCase):
    def test_ledger(self):
        g={('a',):{1:Counter(t=20,edits=0,words=5,chars=10),2:Counter(t=40,edits=0,words=5,chars=10)}}
        s=replay.summarize(replay.allocate(g),'test')
        self.assertAlmostEqual(s['words'],100/6)
        self.assertEqual(s['words'],s['edits'])

    def test_no_time(self):
        with self.assertRaises(ValueError):
            replay.allocate({'a':{1:Counter()}})

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            replay.validate([])

    def test_bad_hash(self):
        with self.assertRaises(ValueError):
            replay.read(P/'README.md')

    def test_duplicate_grid(self):
        row=dict(item='1',lang='ita',mode='ht')
        with self.assertRaises(ValueError):
            replay.validate([row]*7740)

    def test_edit_operations(self):
        self.assertEqual(check.lev('One two','one two'),1)
        self.assertEqual(check.lev('a b c','a c'),1)
        self.assertEqual(check.lev('a b','b a'),2)
        self.assertEqual(check.lev('','a'),1)

    def test_gaps(self):
        self.assertEqual(clocks.intervals([0,300000000,600000001]),[(0,300000000)])
        self.assertEqual(clocks.union([(0,5),(3,9),(9,12),(14,15)]),[(0,12),(14,15)])

    def test_two_implementations(self):
        a=csv_rows('results/sensitivity.csv')[0]
        b=csv_rows('replication/tables/comparisons.csv')[0]
        for method in ['words','edits','chars','equal']:
            self.assertAlmostEqual(float(a[method])/100,float(b[method]),places=8)
        self.assertEqual(Q(a['seconds'])*1000,int(b['units']))

    def test_certificates_and_mutations(self):
        obj=json.loads((P/'results/margin.json').read_text())
        for name,q,s in [('DivEMT',False,False),('QE4PE',True,False),('segments',True,True)]:
            path='replication/tables/qe_documents.csv' if q else 'results/documents.csv'
            ledger=margin.load(P/path,q,s)
            r=obj[name]
            self.assertAlmostEqual(float(confirm(ledger,r['transfers'])),r['lower_seconds'])
            with self.assertRaises(ValueError):
                confirm(ledger,r['transfers'][:-1])
            with self.assertRaises(ValueError):
                confirm(ledger,r['transfers']+[r['transfers'][0]])

    def test_nonattainment(self):
        # No time lies between the two predictions on either coordinate.
        a=margin.audit({'X':{'1':(10,6,3),'2':(0,4,7)}})
        self.assertFalse(a['tied'])
        self.assertEqual(a['transfers'],[])

    def test_clocks(self):
        rs=csv_rows('replication/tables/qe_clock_replay.csv')
        self.assertEqual(len(rs),1104)
        self.assertEqual(len({(r['account'],r['doc'])for r in rs}),1104)
        for row in rs:
            self.assertEqual(int(row['segments_us'])-int(row['overlap_us'])+int(row['uncovered_us']),int(row['filtered_us']))
            self.assertTrue(all(int(v)==0 for k,v in row.items()if k.endswith('_diff_s')))
        self.assertEqual(sum(int(r['overlap_us'])for r in rs),144008196000)
        self.assertEqual(sum(int(r['uncovered_us'])for r in rs),73190458000)

    def test_total_and_scale(self):
        a=csv_rows('results/documents.csv')
        self.assertEqual(len(a),1284)
        self.assertEqual(sum(int(r['observed_ms'])for r in a),474372543)
        for k in ['words_ms','edits_ms','half_ms','equal_ms','chars_ms']:
            d=defaultdict(float)
            for r in a:
                d[r['language'],r['system']]+=float(r[k])-int(r['observed_ms'])
            self.assertEqual(len(d),12)
            self.assertLess(max(map(abs,d.values())),0.0001)

if __name__=='__main__':
    unittest.main()
