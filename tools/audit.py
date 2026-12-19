"""Reproduce inventories and look for missed virtual entries on a private reference PE."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import json
from pathlib import Path
import struct
import sys

from match import Image, boundaries, manifest, require


def reconstruct(export, image, target, spec, targets):
    """Transform private IDA main-chunk metadata into the public reviewed index."""
    require(export['sha256'] == spec['sha256'] and export['base'] == image.base,
            'export has different input')
    start, length, _, _ = image.primary
    result = {}
    end = 0
    for rva, n, kind, chunks in sorted(export['rows']):
        require(rva >= end and n > 0 and chunks > 0, 'bad IDA main chunks')
        require(kind in ('lib', 'thunk') or kind == ('candidate' if chunks == 1 else 'split'),
                'bad export classification')
        end = rva+n
        result[rva] = n, kind if start <= rva and end <= start+length else 'outside'
    edits = boundaries(target)
    for raw, size in edits['invalid'].items():
        addr = int(raw, 16)
        require(result.get(addr) == (size, 'candidate'), 'invalidated row changed')
        result[addr] = size, 'invalid'
    for raw, size in edits['manual'].items():
        addr = int(raw, 16)
        require(addr not in result and start <= addr < addr+size <= start+length,
                'bad manual entry')
        result[addr] = size, 'candidate'
    for rva in conflicts(result, targets):
        result[rva] = result[rva][0], 'review'
    return result


def relocation_sites(data, width):
    """Only HIGHLOW (PE32) or DIR64 (PE32+) are used for absolute table pointers."""
    cursor = 0
    expected = 3 if width == 4 else 10
    while cursor < len(data):
        require(cursor+8 <= len(data), 'truncated base relocation header')
        page, length = struct.unpack_from('<II', data, cursor)
        require(page % 4096 == 0 and length >= 8 and length % 4 == 0 and
                cursor+length <= len(data), 'invalid base relocation block')
        for value, in struct.iter_unpack('<H', data[cursor+8:cursor+length]):
            if value >> 12 == expected:
                yield page+(value & 4095)
        cursor += length


def slot_targets(image):
    """Find relocated pointer runs preceded by an MSVC complete object locator."""
    pe, = struct.unpack_from('<I', image.b, 60)
    directory = pe+24+(112 if image.width == 8 else 96)
    rva, n = struct.unpack_from('<II', image.b, directory+5*8)
    relocated = set(relocation_sites(image.at(rva, n), image.width))
    rdata, size, _, _ = next(r for r in image.regions if r[3] == b'.rdata')
    start, extent, _, _ = image.primary
    width = image.width
    words = image.at(rdata, size-size % width)
    fmt = '<Q' if width == 8 else '<I'
    pointers = [v-image.base for (v,) in struct.iter_unpack(fmt, words)]
    for i, locator in enumerate(pointers[:-1]):
        if not (rdata <= locator < rdata+size and start <= pointers[i+1] < start+extent):
            continue
        table = rdata+(i+1)*width
        if table-width not in relocated:
            continue
        try:
            owner = image.owner_name(table)
        except ValueError:
            continue
        for j in range(i+1, len(pointers)):
            address = pointers[j]
            if rdata+j*width not in relocated or not start <= address < start+extent:
                break
            yield address, table, j-i-1, owner


def classify(index, addresses):
    """A virtual target can fall inside an existing record or in an unindexed gap."""
    starts = sorted(r for r in index if index[r][1] != 'invalid')
    for r in sorted(addresses):
        i = bisect_right(starts, r)-1
        if i >= 0 and starts[i] == r:
            yield r, index[r][1], r
        elif i >= 0 and r < starts[i]+index[starts[i]][0]:
            yield r, 'interior', starts[i]
        else:
            yield r, 'gap', None


def conflicts(index, targets):
    return {start for _, kind, start in classify(index, targets)
            if kind == 'interior' and index[start][1] in ('candidate', 'review')}


def audit(target, path, export=None, limit=0):
    spec, index = manifest(target)
    image = Image(path, spec)
    targets = defaultdict(list)
    for rva, vt, slot, owner in slot_targets(image):
        targets[rva].append((vt, slot, owner))
    if export:
        require(reconstruct(json.loads(export.read_bytes()), image, target, spec, targets) == index,
                'IDA export with reviewed corrections differs from the public inventory')
    held = conflicts(index, targets)
    require(held == {r for r, (_, kind) in index.items() if kind == 'review'},
            'review queue differs from interior virtual targets')
    for unit in spec['units']:
        for row in unit['functions']:
            if 'vt' in row:
                require((int(row['vt'], 16), row['slot'], row['owner']) in targets[int(row['rva'], 16)],
                        'missing virtual binding for ' + row['symbol'])
    counts = Counter()
    examples = defaultdict(list)
    for rva, kind, start in classify(index, targets):
        counts[kind] += 1
        if kind in ('interior', 'gap') and len(examples[kind]) < limit:
            vt, slot, owner = targets[rva][0]
            examples[kind].append(dict(rva=hex(rva), vt=hex(vt), slot=slot, owner=owner,
                                       containing=hex(start) if start is not None else None))
    return dict(target=target, sha256=spec['sha256'], export_checked=bool(export),
                tables=len({vt for refs in targets.values() for vt, _, _ in refs}),
                slots=sum(map(len, targets.values())), distinct_targets=len(targets),
                held_spans=len(held), held_bytes=sum(index[r][0] for r in held),
                classifications=counts, examples=examples)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=['original', 'scholar'])
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--export', type=Path, help='Compare a private IDA JSON export to the inventory')
    parser.add_argument('--examples', type=int, default=0, help='Print N local leads per anomaly class')
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.target, args.image, args.export, args.examples), indent=2))
    except (ValueError, KeyError, OSError, struct.error) as error:
        sys.exit(str(error))
