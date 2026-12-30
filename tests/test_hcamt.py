"""Offline checks for the HCAMT comparison. The real workbook stays outside Git."""
import csv
from hashlib import sha256
import unittest

from followup import hcamt


def example(user='a', mode='TPE', seconds=(15, 5)):
    return [dict(user=user, mode=mode, doc=i, seconds=t, words=w, edits=e, equal=1, assigned=10)
            for i, (t, w, e) in enumerate(zip(seconds, [9, 1], [6, 4]))]


class TestHCAMT(unittest.TestCase):
    def test_plan_receipts(self):
        for name in ('plan', 'mapping'):
            folder = hcamt.RESULTS.parent
            digest = (folder / (name+'-time.txt')).read_text().splitlines()[1].split()[0]
            self.assertEqual(sha256((folder / (name+'.md')).read_bytes()).hexdigest(), digest)

    def test_input_identity_and_displaced_cells(self):
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            hcamt.read(b'invalid')
        self.assertEqual(hcamt.target({'F': 'text'}, 1190), 'text')
        self.assertEqual(hcamt.target({'E': 'text', 'F': '3'}, 1232), 'text')
        with self.assertRaises(ValueError):
            hcamt.target({'E': 'text', 'F': '3'}, 1231)

    def test_edits(self):
        for a, b, steps in [('A B', 'B A', 2), ('', 'more words', 2),
                            ('x  y', 'X y', 1), ('x y z', 'x z', 1), ('a', 'a', 0)]:
            self.assertEqual(hcamt.distance(a, b), steps)

    def test_known_split_and_five_point_boundary(self):
        # Words predict 18 and 2, edits 12 and 8. The blend predicts 15 and 5.
        row = hcamt.summary('example', example())
        self.assertEqual((row['words_pct'], row['edits_pct'], row['blend_pct'],
                          row['equal_pct']), ('15.000000', '15.000000', '0.000000', '25.000000'))
        self.assertEqual(row['blend_wins'], 1)
        edge = hcamt.summary('edge', example(seconds=(16, 4)))
        self.assertEqual((edge['gain_pp'], edge['meets_5pp']), ('5.000000', 1))

    def test_grouping_weights_and_zero_edits(self):
        rows = example() + example(mode='IPE', seconds=(90, 10)) + example(user='b')[:1]
        pooled = hcamt.summary('pooled', rows)
        macro = hcamt.summary('macro', rows, macro=True)
        self.assertEqual((pooled['accounts'], pooled['singletons'], pooled['seconds']), (2, 1, 120))
        self.assertEqual((pooled['blend_pct'], macro['blend_pct']), ('12.500000', '7.500000'))
        zero = hcamt.summary('zero', [dict(x, edits=0) for x in example()])
        self.assertEqual(zero['edits_pct'], zero['equal_pct'])

    def test_aggregate_consistency(self):
        with hcamt.RESULTS.open() as stream:
            results = list(csv.DictReader(stream))
        self.assertEqual(len(results), 32)
        lookup = {r['sample']: r for r in results}
        self.assertEqual(len(lookup), len(results))
        self.assertEqual(lookup['all']['seconds'], '338140')
        self.assertEqual(lookup['all']['eligible'], '143')
        self.assertEqual(lookup['all']['at_limit'], '89')
        self.assertEqual(lookup['at_limit']['equal_pct'], '0.000000')
        self.assertEqual(lookup['at_limit']['singletons'], '1')
        self.assertEqual(lookup['below_limit']['eligible'], '54')
        for row in results:
            self.assertEqual(sum(int(row[k]) for k in ('blend_wins', 'losses', 'ties')),
                             int(row['accounts']))
            best = min(float(row[k]) for k in ('words_pct', 'edits_pct'))
            self.assertAlmostEqual(best-float(row['blend_pct']), float(row['gain_pp']), places=5)
            self.assertLessEqual(float(row['best_single_pct']), best)
