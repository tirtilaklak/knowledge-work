"""Small exhaustive checks, a SQL replay on archived timings and table invariants."""
import csv
import hashlib
import sqlite3
import sys
import unittest
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import intervals as i
import match_total as mt
import radius as r
import segments as s


def read(file):
    with (HERE/file).open(newline='') as f:
        return list(csv.DictReader(f))


def enumerate_max(groups):
    return max(F(sum(e for u,e in opts),sum(u for u,e in opts))
               for opts in product(*groups))


class Exact(unittest.TestCase):
    def test_clamps_and_mixing(self):
        self.assertEqual(i.clipped([25,-7,8],20000,10),(26000,11000,15000,0,0))
        self.assertEqual(i.clipped([-7,20],5000,5),(13000,0,5000,1,1))
        mixed = i.mix([1,9],[1,1])
        self.assertEqual(F(mixed[0],sum(mixed)),F(3,10))
        self.assertNotEqual(F(mixed[0],sum(mixed)),F(2,12))
        with self.assertRaises(ValueError):
            i.mix([1],[0])

    def test_ties(self):
        flat = F(),F(),{}
        self.assertEqual(i.ties(flat,flat),[(0,1)])
        self.assertEqual(i.ties(flat,(1,0,{})),[])
        self.assertEqual(i.ties(flat,(0,1,{})),[(0,0)])
        self.assertEqual(i.ties(flat,(1,-1,{})),[(1,1)])
        self.assertEqual(i.ties(flat,(F(1,4),-1,{F(1,2):2})),
                         [(F(1,4),F(1,4)),(F(3,4),F(3,4))])
        self.assertEqual(i.ties(flat,(F(1,4),-1,{F(1,4):1,F(3,4):1})),
                         [(F(1,4),F(3,4))])
        self.assertEqual(i.ties(flat,(F(1,2),-1,{F(1,2):2})),[(F(1,2),F(1,2))])

    def test_full_profile(self):
        for a,b,c in product(range(3),repeat=3):
            if not (a+b+c):
                continue
            case = [([7,2,5],[5,0,1],{'w':[a,b,c]},None)]
            intercept,slope,changes = i.profile(case,'w')
            for f in [*changes,*(F(q,8) for q in range(9))]:
                value = intercept + slope*f + sum(z*max(f-u,0) for u,z in changes.items())
                self.assertEqual(value,i.direct(case,'w',f))

    def test_adaptive_allocations(self):
        self.assertEqual(mt.predict([60,30],[20,10],60),[40,20])
        self.assertEqual(mt.predict([0,0],[0,0],3),[F(3,2)]*2)
        self.assertEqual(mt.predict([60,30],[30,30],45),[F(45,2)]*2)
        self.assertEqual(mt.predict([60,30],[30,30],120),[80,40])
        self.assertEqual(mt.predict([60,30],[30,30],75),[45,30])
        for full,cap,total in [([],[],1),([1],[2],2),([2],[1],0),([2],[1,1],1)]:
            with self.assertRaises(ValueError):
                mt.predict(full,cap,total)
        with self.assertRaises(ValueError):
            mt.positions([1],[5],[1])
        with self.assertRaises(ValueError):
            mt.gap([5],[2])

    def test_endpoint_search(self):
        options = [[(10,1),(5,2)],[(7,6),(3,0)],[(5,3),(5,3)],[(4,1),(4,2)]]
        for n in range(1,5):
            for groups in product(options,repeat=n):
                pairs = [(u,e,v,w) for ((u,e),(v,w)) in groups]
                self.assertEqual(i.independent_worst(pairs),enumerate_max(groups))
                self.assertEqual(mt.worst(groups),enumerate_max(groups))
        for invalid in ([],[(2,0,0,0)],[(1,2,1,0)]):
            with self.assertRaises(ValueError):
                i.independent_worst(invalid)

    def test_corners(self):
        groups = []
        for a in range(1,5):
            for b in range(4,8):
                start = [a,b]
                full = [2,5]
                cap = [1,1]
                if a+b==5:
                    with self.assertRaises(ValueError):
                        mt.positions(start,full,cap)
                    continue
                opts, bound, half, sep, x, y = mt.positions(start,full,cap)
                self.assertLessEqual(sep,x+y)
                self.assertEqual(half[0],F(2*(a+b)-5,2))
                for f in [F(j,10) for j in range(11)]:
                    v = [a-f,b-4*f]
                    err = mt.gap(mt.predict(full,cap,sum(v)),v)
                    self.assertLessEqual(err,bound)
                    self.assertLessEqual(err/sum(v),mt.worst([opts]))
                groups.append(opts)
        for subset in combinations(groups,3):
            self.assertEqual(mt.worst(subset),enumerate_max(subset))

    def test_exact_radius(self):
        # Measure cuts in half-units so the required total is always integral.
        for q in range(1,5):
            for d in product(range(4),repeat=q):
                allowed = [v for v in product(*(range(2*x+1) for x in d)) if sum(v)==sum(d)]
                center = d
                self.assertIn(center,allowed)
                far = max(sum(abs(x-y) for x,y in zip(center,v)) for v in allowed)
                self.assertEqual(F(far,2),r.diameter(d))
                for v in allowed:
                    reflected = tuple(2*a-b for a,b in zip(center,v))
                    self.assertIn(reflected,allowed)
                if q <= 3:
                    # Distances are twice the original movement in these units.
                    distance = max(mt.gap(v,w) for v,w in product(allowed,repeat=2))
                    self.assertEqual(distance,2*r.diameter(d))
                    best = min(max(mt.gap(v,w) for v in allowed) for w in allowed)
                    self.assertEqual(best,r.diameter(d))
        for bad in ([],[2,-1],[0,True],[1,0.5]):
            with self.assertRaises(ValueError):
                r.diameter(bad)


class Tables(unittest.TestCase):
    def test_frozen_plans(self):
        for prefix, expected in [('interval',i.PLAN),('match',mt.PLAN),('radius',r.PLAN),('segments',s.PLAN)]:
            file = prefix+'-plan.md'
            self.assertEqual(hashlib.sha256((HERE/file).read_bytes()).hexdigest(),expected)
            self.assertEqual((HERE/(prefix+'-time.txt')).read_text().splitlines()[1],expected+'  '+file)

    def test_scenarios_and_ordering(self):
        index = {(r['language'],int(r['limit_s']),r['method']):r for r in read('intervals.csv')}
        self.assertEqual(set(index),set(product(('de','fr'),i.LIMITS,i.METHODS)))
        self.assertEqual(len(read('intervals.csv')),30)
        roots = read('interval-ties.csv')
        counts = Counter((x['language'],int(x['limit_s']),x['against']) for x in roots)
        self.assertEqual(len(roots),19)
        for key,row in index.items():
            self.assertEqual(int(row['ties'] or 0),counts[key])
            orig,half,full,common,separate = [F(row[k]) for k in
                ('original_pct','half_pct','removed_pct','common_worst_pct','separate_worst_pct')]
            self.assertEqual(max(orig,full),common)
            self.assertTrue(0<=half<=common<=separate<=100)
        def read_pairs(file):
            records = read(file)
            self.assertEqual(len(records),6)
            return {(x['language'],int(x['limit_s'])):x for x in records}
        coverage = read_pairs('interval-coverage.csv')
        adaptive = read_pairs('match-total.csv')
        sharp = read_pairs('radius.csv')
        for key in product(('de','fr'),i.LIMITS):
            a,b,c = coverage[key],adaptive[key],sharp[key]
            original,adjusted = int(a['recorded']),int(a['remaining'])
            self.assertEqual(original-adjusted,int(c['removable']))
            self.assertEqual(F(original+adjusted,2),F(c['adjusted']))
            self.assertEqual(F(c['diameter']),2*F(c['radius']))
            self.assertAlmostEqual(float(100*F(c['radius'])/F(c['adjusted'])),float(c['best_worst_pct']),9)
            self.assertTrue(F(b['any_rule_lower_pct'])<=F(c['best_worst_pct']))
            self.assertTrue(F(b['separate_worst_pct'])<=F(b['discrepancy_bound_pct']))
            if key[1]==10:
                loss = lambda name: F(index[(*key,name)]['separate_worst_pct'])
                self.assertLess(loss('half'),min(loss('full'),loss('capped')))
                self.assertLess(F(b['separate_worst_pct']),loss('half'))

    def test_two_document_example(self):
        # Fictional seconds. Columns mirror segments.score, including both clocks.
        a = (1,105,105,150,90,2)
        b = (2,55,55,40,40,4)
        t, losses = s.score([a,b])
        self.assertEqual(t,160)
        self.assertEqual(losses['match'],15)
        self.assertEqual(losses['by_segment'],5)
        self.assertEqual(mt.predict([150,40],[90,40],160),[120,40])
        bad = [(1,50,50,150,90,2),(2,40,40,40,40,4)]
        with self.assertRaises(ValueError):
            s.score(bad)

    def test_independent_sql(self):
        conn = sqlite3.connect(':memory:')
        conn.execute('create table timing(a,d,g,u,y)')
        conn.execute('create table docs(a,d,n,z)')
        with (s.SRC/'qe_clock_replay.csv').open(newline='') as f:
            conn.executemany('insert into timing values (?,?,?,?,?)',
                [(x['account'],x['doc'],int(x['segments_us']),int(x['union_us']),int(x['filtered_us']))
                 for x in csv.DictReader(f)])
        with (s.SRC/'qe_documents.csv').open(newline='') as f:
            conn.executemany('insert into docs values (?,?,?,?)',
                [(x['account'],x['doc'],int(x['segments']),int(x['units'])*1000000)
                 for x in csv.DictReader(f)])
        records = read('segments.csv')
        self.assertEqual(len(records),18)
        for lang in ('ita','nld','both'):
            for clock,col in [('y','error_pct'),('z','whole_seconds_pct')]:
                row = conn.execute(f"""
                with data as (
                    select a, d, g, u, n, {clock} as actual,
                           sum(g*1.0) over w as gross, sum(u*1.0) over w as net,
                           sum({clock}*1.0) over w as total, sum(n*1.0) over w as segs,
                           count(*) over w as files
                    from timing join docs using(a,d)
                    where ?='both' or substr(a,1,3)=?
                    window w as (partition by a)
                )
                select sum(total),
                       sum(abs(actual-total*g/gross)),
                       sum(abs(actual-total*u/net)),
                       sum(abs(actual-case
                         when total >= gross then total*g/gross
                         when total <= net then total*u/net
                         else u+(total-net)*(g-u)/(gross-net) end)),
                       sum(abs(actual-u-(total-net)/files)),
                       sum(abs(actual-u-(total-net)*n/segs)),
                       sum(abs(actual-total*n/segs)),sum(actual)
                from data""",(lang,lang)).fetchone()
                for key,delta in zip(('gross','union','match','by_document','by_segment','count'),row[1:-1]):
                    value, = [x for x in records if x['language']==lang and x['method']==key]
                    self.assertAlmostEqual(50*delta/row[-1],float(value[col]),places=8)
        conn.close()

    def test_document_outputs(self):
        for file,data in s.outputs():
            self.assertEqual((HERE/file).read_bytes(),i.t.render(data))


if __name__ == '__main__':
    unittest.main()
