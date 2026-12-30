import unittest
from collections import Counter
from fractions import Fraction as F

if __package__:
    from .compare import allocate, compare, panels
else:
    from compare import allocate, compare, panels


class Comparison(unittest.TestCase):
    def test_blend_uses_shares(self):
        rows = [dict(seconds=F(5), words=100, edits=0), dict(seconds=F(5), words=0, edits=1)]
        t, p, e = allocate(rows)
        self.assertEqual((t, p['blend'], e['best_single'], e['blend']), (10, [5, 5], 5, 0))
        rows[1]['edits'] = 0
        self.assertEqual(allocate(rows)[1]['blend'], [F(15, 2), F(5, 2)])

    def test_invalid_account(self):
        for row in [dict(seconds=0, words=1, edits=1), dict(seconds=2, words=1, edits=-1)]:
            with self.assertRaises(ValueError):
                allocate([row])

    def test_pairing_and_document_ledger(self):
        _, accounts, _, rows = compare(panels())
        a, b = [{r['account']: r['blend_result'] for r in accounts if r['clock'] == clock}
                for clock in ('QE4PE_documents', 'QE4PE_segments')]
        self.assertEqual(a.keys(), b.keys())
        self.assertEqual(Counter((a[k], b[k]) for k in a),
                         {('win','win'): 11, ('win','loss'): 5, ('loss','win'): 5, ('loss','loss'): 3})
        index = {(r['clock'], r['account'], r['document']): r for r in rows}
        self.assertEqual(len(index), 3492)
        r = index['DivEMT_events', 'nld-pe1', 41]
        self.assertEqual((r['words'], r['edits'], r['observed_s']), (115, 0, F(230025, 1000)))
        self.assertEqual(r['blend_s'] * 2, r['words_s'])
