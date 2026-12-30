"""Compare completed batches on paired clocks, holding out languages and source IDs."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path

if __package__:
    from .compare import HERE, PROCESS, allocate, panels, pct, process_counts, render, require
else:
    from compare import HERE, PROCESS, allocate, panels, pct, process_counts, render, require


def language(key):
    return key[0][:3]


def split(keys, target, parity):
    """Exclude the two off-diagonal blocks. Neither source IDs nor languages overlap."""
    train = {k for k in keys if language(k) != target and k[1] % 2 != parity}
    test = {k for k in keys if language(k) == target and k[1] % 2 == parity}
    require(train and test and {k[1] for k in train}.isdisjoint(k[1] for k in test)
            and set(map(language, train)).isdisjoint(map(language, test)), 'Invalid split')
    return train, test


def losses(panel, keys, fields, clock):
    groups = defaultdict(list)
    for k in sorted(keys):
        r = panel[k]
        groups[k[0]].append(dict(r, seconds=r[clock]))
    total, errors = F(0), Counter()
    for rows in groups.values():
        seconds, _, loss = allocate(rows, fields)
        total += seconds
        errors.update(loss)
    # best_single sees test outcomes. It is deliberately ineligible for selection.
    return total, {k: errors[k] for k in ('words', 'edits', 'blend') + fields[2:]}


def choose(panel, train, fields):
    _, loss = losses(panel, train, fields, 'seconds')
    return min(loss, key=loss.get)


def experiment(panel, fields, clocks):
    """A full account is distinct from an odd/even sub-batch with a known total."""
    folds, groups = [], []
    coverage = Counter()
    for target in sorted(set(map(language, panel))):
        for parity in (0, 1):
            train, test = split(panel, target, parity)
            coverage.update(test)
            choice = choose(panel, train, fields)
            for label, clock in clocks.items():
                seconds, loss = losses(panel, test, fields, clock)
                folds.append(dict(language=target, test_ids=('even', 'odd')[parity],
                                  train_rows=len(train), test_rows=len(test), selected=choice,
                                  clock=label, seconds=f'{float(seconds):.3f}',
                                  **{m+'_pct': pct(v, seconds) for m, v in loss.items()},
                                  selected_pct=pct(loss[choice], seconds),
                                  gain_vs_blend_pp=pct(loss['blend']-loss[choice], seconds)))
        for label, clock in clocks.items():
            keys = {k for k in panel if language(k) == target}
            seconds, loss = losses(panel, keys, fields, clock)
            groups.append(dict(language=target, clock=label, assignments=len(keys),
                               seconds=f'{float(seconds):.3f}',
                               **{m+'_pct': pct(v, seconds) for m, v in loss.items()}))
    require(coverage == Counter(panel.keys()), 'Each assignment must be tested once per clock')
    return folds, groups


def build(path=None):
    data = panels()
    qe, seg = data['QE4PE_documents'], data['QE4PE_segments']
    require(qe.keys() == seg.keys(), 'Paired QE4PE documents required')
    paired = {k: dict(r, segment=seg[k]['seconds']) for k, r in qe.items()}
    yield 'qe', experiment(paired, ('words', 'edits'), {'document': 'seconds', 'segment': 'segment'})
    if path:
        div = data['DivEMT_events']
        process_counts(path, div)
        require(all(r['seconds'] == r['editing'] for r in div.values()),
                'Retained DivEMT timer agreement changed')
        yield 'div', experiment(div, ('words', 'edits') + PROCESS,
                                {'event': 'seconds', 'cap300s': 'capped'})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--divemt', type=Path, help='Pinned upstream TSV for DivEMT activity')
    parser.add_argument('--output', type=Path, help='Create tables in a new directory')
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True)
    for corpus, outputs in build(args.divemt):
        for kind, rows in zip(('holdout', 'languages'), outputs):
            name = corpus + '_' + kind + '.csv'
            if args.output:
                (args.output / name).write_bytes(render(rows))
            else:
                require((HERE / name).read_bytes() == render(rows), 'Mismatch in '+name)
                print(f'Verified {name} ({len(rows)} rows)')
    if not args.divemt:
        print('Skipped DivEMT. Pass --divemt to verify both activity tables.')


if __name__ == '__main__':
    main()
