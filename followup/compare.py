"""Reassign a fixed pool in exact seconds. Only --documents exports document records."""
import argparse
import csv
import hashlib
import io
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIV = 'results/documents.csv'
QE = 'replication/tables/qe_documents.csv'
HASH = {
    DIV: '5622b444f4f41d147fce62782c4b91a41b34eb49343549e4e9e9a6718cfb5d2e',
    QE: '0a51ca0a2ccb60326879009cd6b00213cd70428b9e7e1c87b286442256cbb5b8',
}
PROCESS = ('k_total', 'n_pause_geq_300', 'n_pause_geq_1000')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def records(path, digest, separator=','):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, f'Changed input {path}')
    with path.open(encoding='utf-8', newline='') as stream:
        yield from csv.DictReader(stream, delimiter=separator)


def panels():
    div, doc, seg = {}, {}, {}
    for r in records(ROOT / DIV, HASH[DIV]):
        key = (r['language'] + '-' + r['system'], int(r['document']))
        require(key not in div, 'Duplicate DivEMT document')
        div[key] = dict(seconds=F(int(r['observed_ms']), 1000), words=int(r['source_words']),
                        edits=int(r['edits']))
    for r in records(ROOT / QE, HASH[QE]):
        if r['clean'] == r['core'] == 'True':
            key = (r['account'], int(r['doc']))
            require(key not in doc, 'Duplicate QE4PE document')
            for table, clock in [(doc, 'units'), (seg, 'segment')]:
                table[key] = dict(seconds=F(r[clock]), words=int(r['words']), edits=int(r['edits']))
    for table, n, k in [(div, 12, 107), (doc, 24, 46), (seg, 24, 46)]:
        require(len(table) == n*k and len({a for a, _ in table}) == n
                and len({i for _, i in table}) == k, 'Incomplete panel')
    return {'DivEMT_events': div, 'QE4PE_documents': doc, 'QE4PE_segments': seg}


def process_counts(path, div):
    """Reconstruct the retained assignments before joining any extra fields."""
    digest = 'd54867ff860c36a24649266b54d7638a7d503d74ce98a71627af180d92b2f8d9'
    dropped, rows = set(), []
    for r in records(path, digest, '\t'):
        if int(r['event_time']) >= 2700000:
            dropped.add(r['item_id'])
        if r['task_type'] in {'pe1', 'pe2'}:
            key = (r['lang_id'] + '-' + r['task_type'], int(r['doc_id']))
            fields = {k: int(r[k]) for k in PROCESS}
            fields.update(seconds=F(int(r['event_time']), 1000), words=int(r['src_len_wrd']),
                          edits=F(r['tot_edits']), editing=F(r['edit_time']),
                          capped=F(min(300000, int(r['event_time'])), 1000))
            require(min(fields.values()) >= 0, 'Negative DivEMT measurement')
            rows.append((key, r['item_id'], fields))
    grouped = defaultdict(Counter)
    kept = 0
    for key, item, fields in rows:
        if item not in dropped:
            grouped[key].update(fields)
            kept += 1
    require(len(dropped) == 17 and kept == 4956 and grouped.keys() == div.keys(), 'DivEMT coverage')
    for key, row in div.items():
        require(all(grouped[key][k] == v for k, v in row.items()), 'DivEMT disagreement')
        row.update({k: grouped[key][k] for k in PROCESS + ('editing', 'capped')})


def allocate(rows, fields=('words', 'edits')):
    """Normalize each count first. A count of zero for the entire account gives equal shares."""
    actual = [r['seconds'] for r in rows]
    total = sum(actual)
    require(total > 0 and min(actual) >= 0, 'Invalid time')
    predictions = {}
    for field in fields:
        counts = [r[field] for r in rows]
        require(min(counts) >= 0, 'Negative weight')
        n = sum(counts)
        predictions[field] = [total * F(v, n) if n else F(total, len(rows)) for v in counts]
    predictions['blend'] = [(x+y)/2 for x, y in zip(predictions['words'], predictions['edits'])]
    error = {}
    for method, values in predictions.items():
        diff = [x-y for x, y in zip(values, actual)]
        error[method] = sum(max(v, 0) for v in diff)
        require(sum(diff) == 0 and 2*error[method] == sum(map(abs, diff)), 'Unbalanced account')
    error['best_single'] = min(error['words'], error['edits'])
    return total, predictions, error


def pct(value, total):
    return f'{float(100*value/total):.6f}'


def metrics(t, e):
    return dict(seconds=f'{float(t):.3f}',
                **{k+'_pct': pct(e[k], t) for k in ('words', 'edits', 'best_single', 'blend')},
                gain_pp=pct(e['best_single']-e['blend'], t))


def compare(tables, extra=False):
    accounts, summary, process, documents = [], [], [], []
    for clock, table in tables.items():
        fields = ('words', 'edits') + (PROCESS if extra and clock == 'DivEMT_events' else ())
        total, combined, counts = F(0), Counter(), Counter()
        groups = defaultdict(list)
        for (name, doc), row in sorted(table.items()):
            groups[name].append(dict(doc=doc, **row))
        for name, rows in groups.items():
            t, predictions, error = allocate(rows, fields)
            total += t
            combined.update(error)
            best = error['best_single']
            result = 'win' if error['blend'] < best else 'loss' if error['blend'] > best else 'tie'
            counts[result] += 1
            accounts.append(dict(clock=clock, account=name, documents=len(rows),
                                 **metrics(t, error), blend_result=result))
            for field in fields[2:]:
                process.append(dict(account=name, field=field, count=sum(r[field] for r in rows),
                                    error_pct=pct(error[field], t),
                                    gain_vs_blend_pp=pct(error['blend']-error[field], t)))
            for i, row in enumerate(rows):
                documents.append(dict(clock=clock, account=name, document=row['doc'],
                                      observed_s=row['seconds'], words=row['words'], edits=row['edits'],
                                      **{k+'_s': predictions[k][i] for k in ('words','edits','blend')}))
        summary.append(dict(clock=clock, accounts=len(groups), assignments=len(table),
                            **metrics(total, combined), wins=counts['win'], losses=counts['loss'],
                            ties=counts['tie']))
        for field in fields[2:]:
            process.append(dict(account='pooled', field=field, count=sum(r[field] for r in table.values()),
                                error_pct=pct(combined[field], total),
                                gain_vs_blend_pp=pct(combined['blend']-combined[field], total)))
    return summary, accounts, process, documents


def render(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--divemt', type=Path, help='Also verify process counts from pinned divemt.tsv')
    parser.add_argument('--documents', type=Path, help='Create a new local assignment CSV')
    parser.add_argument('--output', type=Path, help='Write new aggregate tables instead of checking them')
    args = parser.parse_args()
    tables = panels()
    if args.divemt:
        process_counts(args.divemt, tables['DivEMT_events'])
    summary, accounts, process, documents = compare(tables, bool(args.divemt))
    for name, rows in [('summary', summary), ('accounts', accounts), ('process', process)]:
        if not rows:
            print('Skipped process.csv. Pass --divemt to verify it.')
            continue
        data = render(rows)
        if args.output:
            args.output.mkdir(parents=True, exist_ok=True)
            with (args.output / (name+'.csv')).open('xb') as out:
                out.write(data)
        else:
            require((HERE / (name+'.csv')).read_bytes() == data, name+' comparison failed')
            print(f'Verified {name}.csv ({len(rows)} rows)')
    if args.documents:
        with args.documents.open('xb') as out:
            out.write(render(documents))
    print(render(summary).decode(), end='')


if __name__ == '__main__':
    main()
