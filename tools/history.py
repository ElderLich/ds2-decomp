"""Reproduce selected progress checkpoints from committed, public comparison reports."""
from datetime import date
import json
import re
import subprocess

from match import BUILD, ROOT, require, sha


FILE = BUILD / 'history.json'
EDITIONS = ('original', 'scholar')
INITIAL = '9a54373f0ff75af39bbe4087ea11eb659cd12173'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def summarize(revision):
    """Read Git objects as inert metadata. Never import or execute a prior checkout."""
    commit = git('rev-parse', '--verify', '--end-of-options', revision+'^{commit}').decode().strip()

    def blob(path):
        return git('cat-file', 'blob', commit + ':' + path)

    record = json.loads(blob('build/verified.json'))
    targets = blob('build/targets.json')
    require(sha(targets) == record['inputs']['build/targets.json'], 'checkpoint manifest changed')
    entry = dict(commit=commit, asOf=record['asOf'])
    for key in EDITIONS:
        spec = json.loads(targets)[key]
        report = record['reports'][key]
        require(key == report['target'] and spec['sha256'] == report['sha256'], 'wrong checkpoint target')
        rows = report['rows']
        exact = {r['rva']: r['size'] for r in rows if r['status'] == 'exact'}
        expected = [r['rva'] for u in spec['units'] for r in u['functions'] if r['status'] == 'exact']
        require(list(exact) == expected, 'checkpoint does not match manifest')
        entry[key] = dict(sha256=report['sha256'], tracked=len(rows), exact=exact)
    return entry


def check_entries(entries):
    require(entries and entries[0]['commit'] == INITIAL, 'missing initial checkpoint')
    previous = {}
    seen = set()
    for entry in entries:
        revision = entry['commit']
        require(re.fullmatch('[a-f0-9]{40}', revision) and revision not in seen, 'invalid checkpoint')
        seen.add(revision)
        date.fromisoformat(entry['asOf'])
        if previous:
            require(previous['asOf'] <= entry['asOf'], 'out-of-order checkpoint')
            for key in EDITIONS:
                check_retained(previous[key], entry[key]['sha256'], entry[key]['exact'])
        previous = entry


def check_retained(previous, image, exact):
    require(previous['sha256'] == image, 'reference image has changed')
    require(previous['exact'].items() <= exact.items(), 'a historical exact match regressed or changed size')


def load():
    entries = json.loads(FILE.read_bytes())
    check_entries(entries)
    return entries


def verify():
    for entry in load():
        require(entry == summarize(entry['commit']), 'checkpoint differs from Git objects')
    print('All historical checkpoints agree with their committed reports.')


def append(revision):
    entries = load() if FILE.exists() else []
    entry = summarize(revision)
    entries.append(entry)
    check_entries(entries)
    if len(entries) > 1:
        git('merge-base', '--is-ancestor', entries[-2]['commit'], entry['commit'])
    FILE.write_bytes((json.dumps(entries, indent=2)+'\n').encode())
    print('Saved checkpoint', entry['commit'], '— regenerate the site with --refresh or --record.')


def publish(entries):
    """Only derived counts and a source link are needed by the website."""
    results = []
    for entry in entries:
        result = dict(asOf=entry['asOf'], commit=entry['commit'])
        for key in EDITIONS:
            item = entry[key]
            result[key] = dict(tracked=item['tracked'], matches=len(item['exact']),
                               size=sum(item['exact'].values()))
        results.append(result)
    return results
