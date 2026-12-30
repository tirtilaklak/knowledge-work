"""Score a de-identified completed-batch trial locally. No network calls."""
import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path

if __package__:
    from .compare import allocate, require
else:
    from compare import allocate, require

FIELDS = ('current', 'words', 'edits', 'pauses_1s')
METHODS = FIELDS + ('blend',)
CLOCKS = ('active_s', 'software_s')
SCHEMAS = {
    'development': 'team,pair',
    'batches': 'team,batch,pair,system,documents,charge_cents',
    'ledger': 'team,batch,document,project,current,words,edits,pauses_1s',
    'observations': 'team,batch,document,active_s,software_s,quality_fail',
}
IDS = {'team', 'batch', 'pair', 'system', 'document', 'project'}


def read(folder, name, keys):
    header = SCHEMAS[name].split(',')
    result = {}
    with (folder / (name+'.csv')).open(encoding='utf-8', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        require(next(reader, []) == header, 'Check columns in '+name)
        for i, values in enumerate(reader, 2):
            reason = f'Check {name} row {i}'
            require(len(values) == len(header), reason)
            row = {}
            for k, v in zip(header, values):
                if k in IDS:
                    pattern = '[a-z]{3}-[a-z]{3}' if k == 'pair' else '[a-z][a-z0-9_-]{0,31}'
                    require(re.fullmatch(pattern, v), reason)
                    row[k] = v
                else:
                    require(re.fullmatch('[0-9]{1,15}', v), reason)
                    row[k] = int(v)
            key = tuple(row[k] for k in keys)
            require(key not in result, 'Duplicate key in '+name)
            result[key] = row
    require(result, 'Empty '+name)
    return result


def intake(folder):
    development = read(folder, 'development', ('team','pair'))
    dev_teams = {t for t, p in development}
    dev_pairs = {p for t, p in development}
    require({'eng-ara', 'eng-ita', 'eng-nld', 'eng-tur', 'eng-ukr', 'eng-vie'} <= dev_pairs,
            'Include prior public language pairs in development.csv')
    batches = read(folder, 'batches', ('team','batch'))
    ledger = read(folder, 'ledger', ('team','batch','document'))
    observed = read(folder, 'observations', ('team','batch','document'))
    require(set(ledger) == set(observed), 'Unpaired documents')
    require({k[:2] for k in ledger} == set(batches), 'Unpaired batches')
    rows = defaultdict(list)
    for key, row in sorted(ledger.items()):
        obs = observed[key]
        require(obs['quality_fail'] in (0, 1), 'Invalid quality flag')
        rows[key[:2]].append({**row, **obs})
    for key, b in batches.items():
        require(b['team'] not in dev_teams and b['pair'] not in dev_pairs, 'Development overlap')
        require(len(rows[key]) == b['documents'] >= 2 and b['charge_cents'] > 0,
                'Incomplete batch or missing charge pool')
        require(sum(r['current'] for r in rows[key]) > 0, 'Missing current allocation')
    return batches, rows


def amounts(rows, weights):
    result = Counter()
    for r, value in zip(rows, weights):
        result[r['project']] += value
    return result


def score(folder, min_gain_pp, dispute_cents, max_fail_pct):
    require(0 < min_gain_pp <= 100 and dispute_cents > 0 and 0 <= max_fail_pct <= 100,
            'Specify valid thresholds')
    batches, groups = intake(folder)
    teams = sorted({t for t, b in batches})
    flags = []
    changes = []
    summaries = {}
    gains = {}
    failures = sum(r['quality_fail'] for rows in groups.values() for r in rows)
    n = sum(map(len, groups.values()))
    if F(100*failures, n) > max_fail_pct:
        flags.append('quality')
    for clock in CLOCKS:
        totals, losses, project_loss = Counter(), defaultdict(Counter), defaultdict(Counter)
        for key, rows in sorted(groups.items()):
            team, batch = key
            t, pred, err = allocate([dict(r, seconds=F(r[clock])) for r in rows], FIELDS)
            totals[team] += t
            losses[team].update(err)
            actual = amounts(rows, (r[clock] for r in rows))
            projects = {m: amounts(rows, pred[m]) for m in METHODS}
            for m in METHODS:
                project_loss[team][m] += sum(max(projects[m][p] - actual[p], 0) for p in actual)
            if clock == 'active_s':
                for p in sorted(actual):
                    delta = projects['blend'][p] - projects['current'][p]
                    cents = batches[key]['charge_cents'] * delta / t
                    changes.append(dict(team=team, batch=batch, project=p, delta_cents=cents,
                                        material=abs(cents) >= dispute_cents,
                                        active_minutes=F(actual[p], 60),
                                        current_minutes=projects['current'][p]/60,
                                        blend_minutes=projects['blend'][p]/60))
        by_team = {}
        for team in teams:
            t = totals[team]
            diff = {m: 100*(losses[team][m]-losses[team]['blend'])/t for m in FIELDS}
            by_team[team] = dict(minutes=t/60, gain_pp=diff,
                                 misplaced_minutes={m: losses[team][m]/60 for m in METHODS},
                                 project_error_minutes={m: project_loss[team][m]/60 for m in METHODS})
        mean = {m: sum(by_team[t]['gain_pp'][m] for t in teams)/len(teams) for m in FIELDS}
        summaries[clock] = dict(teams=by_team, mean_gain_pp=mean)
        gains[clock] = mean['current']
    if gains['active_s'] < min_gain_pp:
        flags.append('below_minimum')
    if gains['software_s'] <= 0:
        flags.append('no_alternate_gain')
    reversals = [t for t in teams if
                 summaries['active_s']['teams'][t]['gain_pp']['current'] *
                 summaries['software_s']['teams'][t]['gain_pp']['current'] < 0]
    if reversals:
        flags.append('team_reversal')
    if not any(r['material'] for r in changes):
        flags.append('no_material_change')
    for summary in summaries.values():
        if sum(r['project_error_minutes']['current'] - r['project_error_minutes']['blend']
               for r in summary['teams'].values()) <= 0:
            flags.append('no_project_gain')
            break
    return dict(documents=n, batches=len(batches), quality_failures=failures,
                thresholds=dict(min_gain_pp=min_gain_pp, dispute_cents=dispute_cents,
                                max_fail_pct=max_fail_pct),
                clocks=summaries, proposals=changes, team_reversals=reversals,
                disposition='retain_current' if flags else 'review_with_manager', reasons=flags)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('--min-gain-pp', type=F, required=True)
    p.add_argument('--dispute-cents', type=int, required=True)
    p.add_argument('--max-fail-pct', type=F, required=True)
    a = p.parse_args()
    try:
        result = score(a.folder, a.min_gain_pp, a.dispute_cents, a.max_fail_pct)
    except (ValueError, csv.Error, OSError) as e:
        p.error(str(e))
    print(json.dumps(result, default=str, indent=2))


if __name__ == '__main__':
    main()
