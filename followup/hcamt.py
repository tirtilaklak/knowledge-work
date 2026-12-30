"""Verify the pinned HCAMT workbook and replay aggregate time allocations."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction as F
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree
from zipfile import ZipFile

if __package__:
    from .compare import ROOT, allocate, pct, render, require
else:
    from compare import ROOT, allocate, pct, render, require

URL = ('https://zenodo.org/records/10696772/files/'
       'Fostering%20HCAMT%20-%20Full%20dataset.xlsx?download=1')
DIGEST = '263bd8c6d1609d41455ad4895f34e25399b41ad1b615e6b6f74e666e370b2797'
RESULTS = ROOT / 'external' / 'results.csv'
LIMIT = 2700
METHODS = ('words', 'edits', 'blend', 'equal', 'best_single')


def distance(draft, final):
    """Unit-cost, case-sensitive Levenshtein distance on whitespace tokens."""
    left, right = draft.split(), final.split()
    while left and right and left[-1] == right[-1]:
        left.pop()
        right.pop()
    prev = list(range(len(right) + 1))
    for i, token in enumerate(left, 1):
        curr = [i]
        for j, other in enumerate(right, 1):
            curr.append(min(curr[-1]+1, prev[j]+1, prev[j-1]+(token != other)))
        prev = curr
    return prev[-1]


def sheet(archive, strings, number):
    xml = ElementTree.fromstring(archive.read(f'xl/worksheets/sheet{number}.xml'))
    for i, row in enumerate(xml.iterfind('.//{*}row'), 1):
        require(int(row.attrib['r']) == i, 'Unexpected row order')
        cells = {}
        for cell in row.findall('{*}c'):
            value = cell.findtext('{*}v')
            if value is not None:
                column = cell.attrib['r'].rstrip('0123456789')
                cells[column] = strings[int(value)] if cell.get('t') == 's' else value
        yield cells


def target(row, number):
    if 1190 <= number <= 1231:
        require('E' not in row and 'F' in row, 'Expected displaced output')
        return row['F']
    return row['E']


def read(data):
    require(sha256(data).hexdigest() == DIGEST, 'Changed or incomplete HCAMT workbook')
    with ZipFile(BytesIO(data)) as z:
        shared = ElementTree.fromstring(z.read('xl/sharedStrings.xml'))
        strings = [''.join(x.itertext()) for x in shared]
        records = list(sheet(z, strings, 1))
        productivity = list(sheet(z, strings, 3))
    require(len(records) == 6121 and len(productivity) == 27, 'Sheet dimensions')
    people = {c: v for c, v in productivity[0].items() if c != 'B'}
    require(len(people) == len(set(people.values())) == 11, 'Translator columns')
    times = {}
    for doc, row in enumerate(productivity[14:], 1):
        require(row['A'] == f'TRTIME_TEXT{doc}', 'Expected session clock')
        for c, user in people.items():
            times[user, doc] = int(row[c])

    segments = defaultdict(list)
    for i, row in enumerate(records[1:], 2):
        key = row['A'], int(row['B'])
        segments[key].append((row['C'], row['D'], target(row, i)))
    require(segments.keys() == set(times) | {('MT', n) for n in range(1, 14)}, 'Assignment grid')
    sessions = []
    omitted = Counter()
    for (user, doc), seconds in times.items():
        draft, output = segments['MT', doc], segments[user, doc]
        mode = draft[0][0]
        require(0 < seconds <= LIMIT and mode in ('IPE', 'TPE'), 'Time or modality')
        require(len(output) == len(draft), 'Segment count mismatch')
        words = edits = assigned = 0
        for (m, src, mt), (label, source, final) in zip(draft, output):
            require(mode == m == label and src == source and src.split() and mt.split(),
                    'Misaligned segment')
            assigned += len(src.split())
            if final in ('.', '..'):
                omitted[final] += 1
                continue
            require(final.split(), 'Unexpected empty output')
            words += len(src.split())
            edits += distance(mt, final)
        require(words > 0, 'No usable segments')
        sessions.append(dict(user=user, doc=doc, mode=mode, words=words, edits=edits,
                             assigned=assigned, equal=1, seconds=seconds))
    require(omitted == {'.': 1221, '..': 6}, 'Unexpected placeholders')
    require(sum(r['words'] for r in sessions) == 120857 and
            sum(r['assigned'] for r in sessions) == 158125 and
            sum(r['edits'] for r in sessions) == 23753, 'Coverage or distance mismatch')
    return sessions


def summary(label, rows, assigned=False, macro=False):
    groups = defaultdict(list)
    for r in rows:
        groups[r['user'], r['mode']].append(dict(r, words=r['assigned'] if assigned else r['words']))
    errors = Counter()
    seconds = accounts = n = wins = ties = 0
    for group in groups.values():
        if len(group) < 2:
            continue
        total, _, error = allocate(group, ('words', 'edits', 'equal'))
        for name in METHODS:
            errors[name] += F(error[name], total) if macro else error[name]
        seconds += total
        n += len(group)
        accounts += 1
        wins += error['blend'] < error['best_single']
        ties += error['blend'] == error['best_single']
    require(accounts, 'No eligible accounts')
    denom = accounts if macro else seconds
    gain = min(errors['words'], errors['edits']) - errors['blend']
    return dict(sample=label, eligible=n, singletons=len(rows)-n, accounts=accounts,
                seconds=seconds, at_limit=sum(r['seconds'] == LIMIT for g in groups.values()
                                             if len(g) >= 2 for r in g),
                flat_accounts=sum(len(g) >= 2 and len({x['seconds'] for x in g}) == 1
                                  for g in groups.values()),
                **{name+'_pct': pct(errors[name], denom) for name in METHODS},
                gain_pp=pct(gain, denom), meets_5pp=int(20*gain >= denom),
                blend_wins=wins, ties=ties, losses=accounts-wins-ties)


def analysis(rows):
    results = [summary('all', rows), summary('equal_accounts', rows, macro=True)]
    for mode in ('TPE', 'IPE'):
        results.append(summary(mode, [r for r in rows if r['mode'] == mode]))
    results.extend([
        summary('assigned_words', rows, assigned=True),
        summary('below_limit', [r for r in rows if r['seconds'] < LIMIT]),
        summary('at_limit', [r for r in rows if r['seconds'] == LIMIT]),
        summary('no_placeholders', [r for r in rows if r['assigned'] == r['words']]),
    ])
    for field in ('user', 'doc'):
        for i, key in enumerate(sorted({r[field] for r in rows}), 1):
            results.append(summary(f'omit_{field}_{i:02}', [r for r in rows if r[field] != key]))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workbook', type=Path, help='Read a local copy instead of downloading')
    parser.add_argument('--output', type=Path, help='Create a new CSV instead of checking results')
    args = parser.parse_args()
    if args.workbook:
        data = args.workbook.read_bytes()
    else:
        with urlopen(URL, timeout=90) as response:
            data = response.read(5_000_000)
    rows = read(data)
    results = analysis(rows)
    blob = render(results)
    if args.output:
        with args.output.open('xb') as stream:
            stream.write(blob)
    else:
        require(RESULTS.read_bytes() == blob, 'HCAMT aggregate mismatch')
        print(f'Verified {len(results)} comparisons')
    print(render(results[:8]).decode(), end='')


if __name__ == '__main__':
    main()
