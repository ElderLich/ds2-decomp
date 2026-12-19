"""Generate the Pages data from the PC reports and a separate console inventory."""
from collections import Counter
import argparse
from datetime import date
import json
from pathlib import Path
import re

import history
import network_test
from match import ROOT, BUILD, manifest, input_hashes, manual_rvas, require, validate_report

OUT = ROOT / 'docs'
RECORD = BUILD / 'verified.json'
SYSTEMS = BUILD / 'subsystems.json'


def inputs():
    return input_hashes()


def console_study(record):
    """Keep resource counts and code coverage in separate namespaces."""
    require(set(record) == {'schema', 'target', 'app_version', 'system_version', 'title_id',
                            'version', 'format', 'architecture', 'byte_order', 'files',
                            'inventory', 'bonfire', 'smithbox'}, 'unexpected console fields')
    require((record['schema'], record['target'], record['title_id'], record['architecture'],
             record['byte_order']) == (1, 'network-test-ps3', 'NPJB90625', 'PowerPC64', 'big'),
            'wrong Network Test build')
    files = record['files']
    require(set(files) == set(network_test.INPUTS) and all(
        set(f) == {'bytes', 'sha256'} and type(f['bytes']) is int and f['bytes'] > 0
        and re.fullmatch('[a-f0-9]{64}', f['sha256']) for f in files.values()),
        'invalid console file identity')
    stats = record['inventory']
    require(set(stats) == {'archive_entries', 'unique_paths', 'repeated_paths', 'menu_entries',
                           'menu_paths', 'esd_entries', 'esd_paths', 'regulation_entries',
                           'unit_test_rows'} and all(type(n) is int and n >= 0 for n in stats.values()),
            'invalid archive measurements')
    total, paths = stats['archive_entries'], stats['unique_paths']
    require(0 < paths <= total and stats['repeated_paths'] <= min(paths, total - paths),
            'inconsistent archive counts')
    for kind in ('menu', 'esd'):
        require(0 < stats[kind + '_paths'] <= stats[kind + '_entries'] <= total and
                stats[kind + '_paths'] <= paths, 'invalid archive subset')
    pairs = record['bonfire']['layout_pairs']
    require(pairs == [[n, n + 14] for n in range(3010006, 3010001, -1)],
            'review changed layout positions before publishing')
    return record


def classify(groups, key, index):
    """These are research associations only. They never assign match status."""
    ids = set()
    seen = set()
    result = []
    for group in groups:
        system = group['id']
        require(re.fullmatch('[a-z][a-z0-9-]*', system) and system not in ids, 'invalid subsystem')
        require(group['label'].strip(), 'empty subsystem label')
        ids.add(system)
        for note in group[key]:
            rva = int(note['rva'], 16)
            require(rva in index and rva not in seen, 'unknown or duplicate subsystem RVA')
            require(note['confidence'] in ('high', 'medium'), 'invalid research confidence')
            require(note['owner'].strip() and note['evidence'].strip(), 'missing subsystem evidence')
            seen.add(rva)
            result.append(dict(rva=rva, system=system, owner=note['owner'],
                               evidence=note['evidence'], confidence=note['confidence']))
    return result


def generate(record):
    require(record['inputs'] == inputs(), 'source or recipe changed, recheck both targets')
    checkpoints = history.load()
    date.fromisoformat(record['asOf'])
    require(record['asOf'] >= checkpoints[-1]['asOf'], 'report predates historical record')
    require(set(record['reports']) == set(history.EDITIONS), 'wrong editions')
    groups = json.loads(SYSTEMS.read_bytes())
    datasets = {}
    for key in history.EDITIONS:
        spec, index = manifest(key)
        report = record['reports'][key]
        validate_report(report, key, spec, index)
        identity = {field: report[field] for field in ('compiler_version', 'compiler_sha256',
                                                       'frontend_sha256', 'backend_sha256')}
        require(identity == spec['toolchain'], 'unreviewed compiler for ' + key)
        assignments = [(u['source'], r) for u in spec['units'] for r in u['functions']]
        entries = []
        for (src, row), result in zip(assignments, report['rows'], strict=True):
            n = index[int(row['rva'], 16)][0]
            status = result['status']
            require((status == 'exact') == (row['status'] == 'exact') and
                    (status == 'review') == (row['status'] == 'review'), 'unexpected match class')
            entries.append(dict(row, source=src, size=n, compiled=result['compiled'], result=status,
                                first=result['first_difference'], differences=result['differing_positions']))
        exact = {r['rva']: r['size'] for r in entries if r['result'] == 'exact'}
        history.check_retained(checkpoints[-1][key], report['sha256'], exact)

        candidates = [(a, n) for a, (n, kind) in index.items() if kind == 'candidate']
        excluded = [(a, n, kind) for a, (n, kind) in index.items() if kind != 'candidate']
        stop = max(a+n for a, n in candidates)
        bins = [0]*96
        for a, n in candidates:
            bins[a*len(bins)//stop] += n
        stats = dict(count=len(candidates), size=sum(bins), bins=bins, limit=stop,
                     classes=Counter(s for n, s in index.values()), tracked=entries,
                     candidates=candidates, excluded=excluded, ida=len(index.keys()-manual_rvas(key)),
                     notes=classify(groups, key, index))
        stats.update({name: spec[name] for name in ('label', 'arch', 'base', 'sha256', 'linker', 'program')})
        stats.update({name: report[name] for name in ('flags', 'compiler_version', 'compiler_sha256',
                                                     'frontend_sha256', 'backend_sha256')})
        datasets[key] = stats
    payload = dict(asOf=record['asOf'], targets=datasets, history=history.publish(checkpoints),
                   networkTest=console_study(json.loads(network_test.RECORD.read_bytes())),
                   systems={g['id']: g['label'] for g in groups})
    return 'window.LEDGER='+json.dumps(payload, ensure_ascii=False, separators=(',', ':'))+';\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--record', nargs=2, type=Path, metavar=('ORIGINAL_JSON', 'SCHOLAR_JSON'))
    mode.add_argument('--refresh', action='store_true', help='Regenerate Pages from the existing record')
    mode.add_argument('--snapshot', metavar='COMMIT', help='Append a historical checkpoint from Git')
    mode.add_argument('--check-history', action='store_true', help='Reproduce checkpoints using local Git history')
    parser.add_argument('--date')
    args = parser.parse_args()
    if args.date and not args.record:
        parser.error('--date requires --record')
    if args.snapshot:
        history.append(args.snapshot)
        return
    if args.check_history:
        history.verify()
        return
    if args.record:
        stamp = date.fromisoformat(args.date or str(date.today()))
        reports = {k: json.loads(p.read_bytes()) for k, p in zip(history.EDITIONS, args.record)}
        rec = dict(asOf=str(stamp), inputs=inputs(), reports=reports)
        text = generate(rec)
        RECORD.write_bytes((json.dumps(rec, indent=2)+'\n').encode())
    else:
        text = generate(json.loads(RECORD.read_bytes()))
    if args.record or args.refresh:
        OUT.mkdir(exist_ok=True)
        (OUT/'data.js').write_bytes(text.encode())
    else:
        require((OUT/'data.js').read_bytes() == text.encode(), 'stale site data')
    print('Both PC inventories, source fingerprints, console metadata and Pages data agree.')


if __name__ == '__main__':
    main()
