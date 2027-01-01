"""Verify the shuffle expectation against every derangement in small synthetic batches."""
import csv
import sys
import unittest
from decimal import Decimal as D
from fractions import Fraction as F
from itertools import permutations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from shuffle import expected
import transfer as t


def brute(times, weights):
    # Use the half absolute error identity rather than positive excess.
    assigned = [F(w*sum(times), sum(weights)) for w in weights]
    losses = [sum(abs(assigned[i] - times[j]) for i,j in enumerate(order))/2
              for order in permutations(range(len(times))) if all(i!=j for i,j in enumerate(order))]
    return sum(losses)/len(losses)


class Shuffles(unittest.TestCase):
    def test_small_batches(self):
        for n in range(2,5):
            for times in product(range(3), repeat=n):
                if not sum(times):
                    continue
                for weights in ((1,)*n, tuple(range(n)), (3,)+(1,)*(n-1)):
                    self.assertEqual(expected(times, weights), brute(times, weights))
        self.assertEqual(expected([1, 3], [1, 3]), 2)
        for a,b in [([1],[1]),([1,1],[1]),([-1,3],[1,1]),([0,0],[1,1]),([1,1],[0,0])]:
            with self.assertRaises(ValueError):
                expected(a, b)

    def test_idle_time(self):
        # Synthetic seconds. Two jobs have identical active time and actions.
        # One has an extra 60-second interruption recorded as its own wait.
        jobs = [t.parse(b'I:a\tW:30\tS:None'), t.parse(b'I:b\tW:30\tW:60\tS:None')]
        recorded = [r['duration'] for r in jobs]
        active = [30_000, 30_000]
        self.assertEqual(recorded, [30_000,90_000])
        duration = t.weights(jobs,'duration')
        combined = t.weights(jobs,('10','actions',2))
        self.assertEqual(t.error(recorded, duration), 0)
        self.assertEqual(t.error(active, duration), 15_000)
        self.assertEqual(t.error(active, combined), 5_000)
        self.assertEqual(t.error(active, t.weights(jobs,'equal')), 0)

    def test_reported(self):
        with (HERE/'shuffle.csv').open(newline='') as f:
            rows = list(csv.DictReader(f))
        index = {(r['language'], r['method']):r for r in rows}
        self.assertEqual(len(rows), 14)
        self.assertEqual(set(index), set(product(t.LANG,t.RULES)))
        with (HERE/'results.csv').open(newline='') as f:
            original = {(r['language'],r['method']):r for r in csv.DictReader(f) if r['clock']=='observed'}
        for key,r in index.items():
            observed, shuffled, increase = (D(r[k]) for k in ('observed_pct','shuffled_pct','increase_pp'))
            self.assertEqual((int(r['batches']),int(r['jobs'])),
                             {'de': (114,9720), 'fr': (94,9434)}[key[0]])
            self.assertLessEqual(abs(observed-D(original[key]['pooled_pct'])),D('0.000000501'))
            self.assertLessEqual(abs(shuffled-observed-increase),D('0.0000000002'))
            if key[1]=='equal':
                self.assertEqual(increase,0)
            else:
                self.assertGreater(increase,0)
        for lang in t.LANG:
            def gap(key):
                return D(index[lang,'one'][key])-D(index[lang,'transfer'][key])
            self.assertTrue(0 < gap('shuffled_pct') < gap('observed_pct'))


if __name__ == '__main__':
    unittest.main()
