import csv
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import unittest

if __package__:
    from .compare import HERE, panels, render
    from .holdout import build, choose, split
    from .trial import score
else:
    from compare import HERE, panels, render
    from holdout import build, choose, split
    from trial import score


class Holdout(unittest.TestCase):
    def test_no_language_or_id_overlap(self):
        panel = panels()['QE4PE_documents']
        train, test = split(panel, 'nld', 0)
        self.assertEqual(len(train), 276)
        self.assertEqual(len(test), 276)
        self.assertTrue(all(k[0].startswith('ita') and k[1] % 2 for k in train))
        self.assertTrue(all(k[0].startswith('nld') and k[1] % 2 == 0 for k in test))
        # Training must succeed without access to any other record.
        for key in set(panel) - train:
            panel[key] = None
        self.assertEqual(choose(panel, train, ('words', 'edits')), 'blend')

    def test_qe_reproduction(self):
        [(name, (folds, groups))] = build()
        self.assertEqual(name, 'qe')
        self.assertEqual(render(folds), (HERE/'qe_holdout.csv').read_bytes())
        self.assertEqual(render(groups), (HERE/'qe_languages.csv').read_bytes())
        self.assertEqual(len(folds), 8)
        for r in folds:
            self.assertEqual(r['selected'], 'blend')
            self.assertLess(F(r['blend_pct']), min(F(r['words_pct']), F(r['edits_pct'])))

    def test_divemt_accounting_and_reversal(self):
        with (HERE/'div_holdout.csv').open(newline='') as stream:
            folds = list(csv.DictReader(stream))
        with (HERE/'div_languages.csv').open(newline='') as stream:
            groups = list(csv.DictReader(stream))
        self.assertEqual(len(groups), 12)
        self.assertEqual(len(folds), 24)
        for g in groups:
            pair = [r for r in folds if (r['language'], r['clock']) == (g['language'], g['clock'])]
            self.assertEqual({r['test_ids'] for r in pair}, {'even','odd'})
            self.assertEqual(sum(int(r['test_rows']) for r in pair), int(g['assignments']))
            self.assertEqual(sum(F(r['seconds']) for r in pair), F(g['seconds']))
            self.assertTrue(all(r['selected'] == 'n_pause_geq_1000' for r in pair))
        wins = [{(r['language'],r['test_ids']) for r in folds
                 if r['clock'] == clock and F(r['gain_vs_blend_pp']) > 0}
                for clock in ('event','cap300s')]
        self.assertEqual([len(w) for w in wins], [7, 8])
        self.assertEqual(wins[0] ^ wins[1], {('nld','odd')})

    def test_tie_order(self):
        key = ('abc', 1)
        row = dict(seconds=1, words=2, edits=0)
        self.assertEqual(choose({key: row}, {key}, ('words', 'edits')), 'words')


class Trial(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder = Path(d.name)/'trial'
        shutil.copytree(HERE/'synthetic', self.folder)

    def replace(self, name, old, new):
        path = self.folder/(name+'.csv')
        data = path.read_text()
        self.assertIn(old, data)
        path.write_text(data.replace(old, new))

    def test_clock_reversal_and_conservation(self):
        result = score(self.folder, 5, 1000, 0)
        self.assertEqual(result['clocks']['active_s']['mean_gain_pp']['current'], F(35, 2))
        self.assertEqual(result['clocks']['software_s']['mean_gain_pp']['current'], -F(5, 6))
        self.assertEqual(result['team_reversals'], ['beta'])
        self.assertEqual(result['disposition'], 'retain_current')
        self.assertEqual([r['delta_cents'] for r in result['proposals']], [3000,-3000,-1000,1000])
        self.assertTrue(all(r['material'] for r in result['proposals']))

    def test_thresholds_and_quality(self):
        self.replace('observations', '30,36,0', '30,30,1')
        self.replace('observations', '30,24,0', '30,30,0')
        self.assertEqual(score(self.folder, F(35,2), 3000, 25)['disposition'], 'review_with_manager')
        self.assertEqual(score(self.folder, 18, 3001, 24)['reasons'],
                         ['quality','below_minimum','no_material_change'])

    def test_within_project_cancellation(self):
        self.replace('ledger', ',p2,', ',p1,')
        result = score(self.folder, 5, 1000, 0)
        self.assertTrue(all(r['delta_cents'] == 0 for r in result['proposals']))
        self.assertIn('no_project_gain', result['reasons'])

    def test_incomplete_or_unusable_records(self):
        for name, old, new in [
            ('batches','eng-por','eng-ita'), ('development','dev,eng-ita','alpha,eng-ita'),
            ('batches','m1,2,','m1,3,'), ('observations',',d1,',',d2,'),
            ('observations',',d1,',',d5,'), ('observations',',d1,',',d1,unexpected,'),
            ('observations','300,250,0','300,250,2'), ('ledger',',p1,1,',',p1,-1,'),
            ('ledger','current,','extra,'), ('observations','300,','0,'),
            ('ledger',',p1,1,',',=formula,1,')]:
            with self.subTest(name=name, new=new):
                self.replace(name, old, new)
                with self.assertRaises(ValueError):
                    score(self.folder, 5, 1000, 0)
                shutil.copyfile(HERE/'synthetic'/(name+'.csv'), self.folder/(name+'.csv'))

    def test_current_cannot_default_to_equal(self):
        self.replace('ledger','p1,1,80','p1,0,80')
        self.replace('ledger','p2,3,20','p2,0,20')
        with self.assertRaises(ValueError):
            score(self.folder, 5, 1000, 0)
