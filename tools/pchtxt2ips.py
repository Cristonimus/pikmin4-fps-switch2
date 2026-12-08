#!/usr/bin/env python3
"""pchtxt2ips.py in.pchtxt [more.pchtxt ...] -o out.ips32 [--image decompressed_nso.bin]

Converts IPSwitch .pchtxt patch text into one IPS32 file, following IPSwitch's rules
(github.com/3096/ipswitch, source/patch.c):

- the first line is @nsobid-<hex>;
- "@flag offset_shift N" adds N to every following offset;
- "@enabled" / "@disabled" switch the following lines on or off;
- "@stop" ends parsing;
- lines starting with "/" are comments, "#" lines are information;
- a patch line is "<8 hex digit offset> <hex bytes | "C string">".

IPS32 offsets are file offsets of the decompressed NSO (image offset + 0x100). This is
the convention Atmosphere and kaiHEN use.

Several inputs are merged into one patch. They must have the same build ID, and two
inputs writing different bytes to the same address is an error.

With --image (a flat, decompressed NSO image), every record is checked to lie inside
the image, and the bytes it replaces are printed for review.
Standard library only.
"""
import ast
import struct
import sys


def parse(path):
    """Return (build_id, [(file_offset, bytes), ...]) for the enabled patches."""
    bid = None
    shift = 0
    enabled = False
    out = []
    with open(path, encoding='utf-8') as f:
        lines = f.read().splitlines()
    for n, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line:
            continue
        if bid is None:
            if not line.startswith('@nsobid-'):
                raise ValueError(f'{path}:{n}: first line must be @nsobid-...')
            bid = line[len('@nsobid-'):].strip().upper()
            continue
        if line.startswith('/') or line.startswith('#'):
            continue
        if line.startswith('@'):
            word = line.split()
            if word[0] == '@stop':
                break
            if word[0] == '@enabled':
                enabled = True
            elif word[0] == '@disabled':
                enabled = False
            elif word[0] == '@flag':
                if word[1] == 'offset_shift':
                    shift = int(word[2], 0)
                elif word[1] != 'print_values':
                    raise ValueError(f'{path}:{n}: unknown flag {word[1]}')
            else:
                raise ValueError(f'{path}:{n}: unknown directive {word[0]}')
            continue
        off_s, _, val = line.partition(' ')
        val = val.strip()
        if len(off_s) != 8:
            raise ValueError(f'{path}:{n}: offset must be 8 hex digits: {off_s!r}')
        off = int(off_s, 16) + shift
        data = ast.literal_eval(val).encode('utf-8') if val.startswith('"') else bytes.fromhex(val)
        if enabled:
            out.append((off, data))
    if bid is None:
        raise ValueError(f'{path}: empty file')
    return bid, out


def convert(paths):
    """Merge .pchtxt files. Returns (build_id, ips32_bytes, runs)."""
    bid = None
    written = {}
    for p in paths:
        b, recs = parse(p)
        if bid and b.rstrip('0') != bid.rstrip('0'):
            raise ValueError(f'{p}: build ID {b} differs from {bid}')
        bid = bid or b
        for off, data in recs:
            for i, x in enumerate(data):
                if written.get(off + i, x) != x:
                    raise ValueError(f'{p}: conflicting write at file offset {off + i:#x}')
                written[off + i] = x
    runs = []
    for a in sorted(written):
        if runs and runs[-1][0] + len(runs[-1][1]) == a:
            runs[-1][1].append(written[a])
        else:
            runs.append([a, bytearray([written[a]])])
    blob = bytearray(b'IPS32')
    for a, data in runs:
        for i in range(0, len(data), 0xFFFF):
            chunk = data[i:i + 0xFFFF]
            if a + i == 0x45454F46:
                raise ValueError('a record offset collides with the EEOF marker')
            blob += struct.pack('>IH', a + i, len(chunk)) + chunk
    blob += b'EEOF'
    return bid, bytes(blob), runs


def patch_file_name(bid):
    """Build ID with trailing zero bytes left out, as Atmosphere and kaiHEN accept."""
    name = bid.rstrip('0')
    if len(name) % 2:
        name += '0'
    return name + '.ips32'


def main():
    args = sys.argv[1:]
    if '-o' not in args:
        sys.exit(__doc__)
    out_path = args[args.index('-o') + 1]
    image = None
    if '--image' in args:
        with open(args[args.index('--image') + 1], 'rb') as f:
            image = f.read()
    skip = {args.index('-o') + 1}
    if '--image' in args:
        skip.add(args.index('--image') + 1)
    inputs = [a for i, a in enumerate(args) if i not in skip and not a.startswith('-')]
    bid, blob, runs = convert(inputs)
    with open(out_path, 'wb') as f:
        f.write(blob)
    print(f'{out_path}: {len(runs)} IPS32 records, {sum(len(r[1]) for r in runs)} bytes')
    print(f'file name kaiHEN/Atmosphere expect: {patch_file_name(bid)}')
    if image is not None:
        for a, data in runs:
            img = a - 0x100
            if img < 0 or img + len(data) > len(image):
                sys.exit(f'record at image offset {img:#x} is outside the module image')
            print(f'  image {img:#010x} len {len(data):4d}  was {image[img:img + min(8, len(data))].hex()}'
                  f'  now {bytes(data[:8]).hex()}')


if __name__ == '__main__':
    main()
