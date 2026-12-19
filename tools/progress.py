"""Generate the Pages data exclusively from checked metadata and the two reports."""
from collections import Counter
import argparse
import json
from pathlib import Path
from match import ROOT, BUILD, manifest, sha, require

OUT = ROOT / 'docs'
RECORD = BUILD / 'verified.json'


def inputs():
    files = sorted((ROOT/'src').glob('*.cpp')) + [ROOT/'tools/match.py', BUILD/'targets.json']
    return {f.relative_to(ROOT).as_posix():sha(f.read_bytes()) for f in files}


def generate(record):
    require(record['inputs'] == inputs(), 'source or recipe changed, recheck both targets')
    datasets = {}
    for key in ('original','scholar'):
        spec, index = manifest(key)
        report = record['reports'][key]
        require(key == report['target'] and spec['sha256'] == report['sha256'], 'wrong target report')
        assignments = [(u['source'], r) for u in spec['units'] for r in u['functions']]
        require(len(report['rows']) == len(assignments), 'report row count')
        entries = []
        for (src, row), result in zip(assignments, report['rows']):
            n = index[int(row['rva'],16)][0]
            require(result['rva'] == row['rva'] and result['symbol'] == row['symbol'] and
                    result['size'] == n and result['source'] == src, 'stale results')
            status = result['status']
            require(status in {'exact','different','length','relocations','review'}, 'bad status')
            require((status=='exact') == (row['status']=='exact') and
                    (status=='review') == (row['status']=='review'), 'unexpected match class')
            if status=='exact':
                require(result['compiled']==n, 'short match')
            entries.append(dict(row, source=src, size=n, compiled=result['compiled'], result=status))
        candidates = [(a,n) for a,(n,f) in index.items() if f=='candidate']
        # One plain data file for the interactive directory. No original binary content.
        stats = dict(count=len(candidates), size=sum(n for a,n in candidates),
                     classes=Counter(s for n,s in index.values()), tracked=entries,
                     bins=[0]*96)
        stats['limit'] = stop = max(a+n for a,n in candidates)
        for a,n in candidates:
            stats['bins'][a*96//stop] += n
        stats.update({name:spec[name] for name in ('label','arch','base','sha256','linker','program')})
        stats['candidates'] = candidates
        datasets[key] = stats
    return 'window.LEDGER='+json.dumps(dict(asOf=record['asOf'],targets=datasets),
                                        ensure_ascii=False,separators=(',',':'))+';\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',nargs=2,type=Path,metavar=('ORIGINAL_JSON','SCHOLAR_JSON'))
    parser.add_argument('--date')
    args = parser.parse_args()
    if args.record:
        from datetime import date
        stamp = date.fromisoformat(args.date or str(date.today()))
        reports = {k:json.loads(p.read_text('utf8')) for k,p in zip(('original','scholar'),args.record)}
        rec = dict(asOf=str(stamp),inputs=inputs(),reports=reports)
        text = generate(rec)
        RECORD.write_bytes((json.dumps(rec,indent=2)+'\n').encode())
        OUT.mkdir(exist_ok=True)
        (OUT/'data.js').write_bytes(text.encode())
    else:
        text = generate(json.loads(RECORD.read_text('utf8')))
        require((OUT/'data.js').read_bytes()==text.encode(), 'stale site data')
    print('Both inventories, source fingerprints, classifications and Pages data agree.')


if __name__ == '__main__':
    main()
