"""Inspect compiler metadata in one fingerprinted image without awarding matches."""
import argparse
from bisect import bisect_right
from collections import Counter
import json
from pathlib import Path
import struct
import sys

from match import Image, manifest, require


def rotate(value, distance):
    n = distance % 32
    return ((value << n) | (value >> (32 - n))) & 0xffffffff


def rich_entries(stub):
    """Read the linker contribution table between the DOS and PE headers."""
    end = stub.find(b'Rich', 64)
    require(end >= 0 and end + 8 <= len(stub) and end % 4 == 0,
            'missing or malformed Rich trailer')
    mask, = struct.unpack_from('<I', stub, end+4)
    marker = struct.pack('<4I', 0x536e6144 ^ mask, mask, mask, mask)
    start = stub.rfind(marker, 64, end)
    require(start >= 0 and end - start >= 24 and (end - start) % 8 == 0,
            'missing or malformed DanS header')
    # The linker skips e_lfanew and rotates each contribution by its count.
    checksum = start + sum(rotate(v, i) for i, v in enumerate(stub[:start]) if not 60 <= i < 64)
    result = []
    for product, count in struct.iter_unpack('<II', stub[start+16:end]):
        product ^= mask
        count ^= mask
        checksum += rotate(product, count)
        result.append(dict(product=hex(product >> 16), build=product & 0xffff, count=count))
    require(checksum & 0xffffffff == mask, 'Rich checksum mismatch')
    return sorted(result, key=lambda row: -row['count'])


def unwind_ranges(image, directory, size, around=None):
    """Summarize the pinned x64 image's exception directory, including chained ranges."""
    require(directory and size > 0 and size % 12 == 0, 'invalid exception directory')
    rows = list(struct.iter_unpack('<III', image.at(directory, size)))
    last = 0
    flags = Counter()
    for start, end, info in rows:
        require(last <= start < end and info % 4 == 0, 'invalid runtime function range')
        last = end
        header = image.at(info, 4)[0]
        require(header & 7 == 1 and header >> 3 in (0, 1, 2, 3, 4), 'unsupported unwind info')
        flags[header >> 3] += 1
    summary = dict(ranges=len(rows), plain=flags[0], exception=flags[1], termination=flags[2],
                   both=flags[3], chained=flags[4])
    if around is not None:
        i = bisect_right(rows, around, key=lambda row: row[0])
        summary['around'] = hex(around)
        summary['nearby'] = [dict(start=hex(a), end_exclusive=hex(b), contains=a <= around < b)
                             for a, b, _ in rows[max(0, i-3):i+1]]
    return summary


def inspect(target, path, around=None):
    spec, index = manifest(target)
    image = Image(path, spec)
    pe, = struct.unpack_from('<I', image.b, 60)
    linker = '.'.join(map(str, image.b[pe+26:pe+28]))
    require(linker == spec['linker'], 'linker field differs from manifest')
    candidates = [r for r, (_, kind) in index.items() if kind == 'candidate']
    report = dict(target=target, sha256=spec['sha256'], arch=spec['arch'], linker=linker,
                  candidates=len(candidates), aligned16=sum(r % 16 == 0 for r in candidates),
                  rich=rich_entries(image.b[:pe]))
    if image.width == 8:
        # PE32+ data directory 3, after the 24-byte PE/COFF header and 112 fixed bytes.
        rva, size = struct.unpack_from('<II', image.b, pe+24+112+3*8)
        report['unwind'] = unwind_ranges(image, rva, size, around)
    else:
        require(around is None, '--around is only available for the x64 unwind table')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=['original', 'scholar'])
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--around', type=lambda s: int(s, 0), metavar='RVA',
                        help='Show nearby x64 unwind ranges at a decimal or 0x-prefixed RVA')
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.target, args.image, args.around), indent=2))
    except (ValueError, KeyError, OSError, struct.error) as error:
        sys.exit(str(error))
