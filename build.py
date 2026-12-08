#!/usr/bin/env python3
"""Build the kaiHEN (Switch 2) IPS patches for Pikmin 4 1.1.1
from the original "Pikmin 4 - Eden Enhancements" mod.

    python3 build.py <the original mod: its release ZIP, its repository ZIP, or a clone>

Ready-made SD card files are attached to this project's GitHub releases. Building them
yourself needs the original mod, which is not in this repository. Get it from
https://github.com/milkywaysheriff/pikmin4-eden-enhancements (version 1.0-beta1).
The patch files this build needs are found by their SHA-256, wherever they are inside
what you pass.

Output, one SD-card-ready folder and ZIP per frame-rate option (in dist/):
    pikmin4-fps60/                 copy its CONTENTS to the SD card root
      kaihen/exefs_patches/pikmin4_fps_mod/*.ips32
    pikmin4-fps60.zip
    pikmin4-fps120-EXPERIMENTAL(.zip), pikmin4-fps180-EXPERIMENTAL(.zip): see README.
Every option uses the same patch folder and file names, so installing one replaces the other.
Standard library only (Python 3.8+).
"""
import hashlib
import io
import os
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
import pchtxt2ips  # noqa: E402

# The original files, by role. Hashes are from the original mod's docs/catalog.json (1.0-beta1).
UPSTREAM = {
    'fps60_main': '60b5a53629705bef68e0cc68856554ffe7d44dd8c2c43a7c2a0b6ceb0c918ab1',   # P4 - FPS 60/exefs/1.1.1.pchtxt
    'fps60_sdk': '259d8d2c19c5e0e17d76cb61845552ab5ec9cd6f249ea37db6924e329b79ad67',    # P4 - FPS 60/exefs/1.1.1_sdk.pchtxt
    'fps120_main': 'd6839f97ddb39839b9640ff85ce69428af13cfb3c99a69420c748c1b63715536',  # P4 - FPS 120/exefs/1.1.1.pchtxt
    'fps120_sdk': '0efacfbb3f4744e0b7c6e1155ee07cbef35f5b7817de0fab3dbcaaa88575536c',   # P4 - FPS 120/exefs/1.1.1_sdk.pchtxt
    'fps180_main': '1ce16970d65d4f5aa663e452c2ce4fbebed64e3f8a1a195f1abf88b942148256',  # P4 - FPS 180/exefs/1.1.1.pchtxt
    'fps180_sdk': '6f70a80999e0ad5555d0d667875a1efc2ed54897ac3ec2b51a6a46fae9c01760',   # P4 - FPS 180/exefs/1.1.1_sdk.pchtxt
    'timing_main': '52871f4cf30507bc001f9877fcf5cf3e111f3a929c225a5215c3a87b9589be2a',  # P4 - Pikmin Movement and Timers/exefs/1.1.1.pchtxt
}
MAIN_BID = '060F827BD2B38703E9EA11E3210D89BC'
SDK_BID = '30A1E87B52F5A2AC9879685CBFB93D7CD53114D2'
PATCH_FOLDER = 'pikmin4_fps_mod'

# option -> (output name, game-side inputs, sdk input, expected SHA-256 of main / sdk IPS32)
# fps60 is the build tested on a Switch 2 (kaiHEN 20261201.1); see docs/VERIFICATION.md.
OPTIONS = {
    'fps60': ('pikmin4-fps60', ['fps60_main', 'timing_main'], 'fps60_sdk',
              '9c86431d24347176e930a3117a167df8fd03247589fe840fd9403bb023a6895c',
              'cc09c1438b09d72b4fd252c23ee1a980c425820377c464feafbe8e055db185ee'),
    'fps120': ('pikmin4-fps120-EXPERIMENTAL', ['fps120_main', 'timing_main'], 'fps120_sdk',
               'dca6ca05741d05c05b348c0c5df0b8ba2468f24fa6e6798f51d1cd29893595ac', 'a0728b53cd4cfc5a6eb5009724809e5a2a495d3d3261edd7dd8d3e739f9bf264'),
    'fps180': ('pikmin4-fps180-EXPERIMENTAL', ['fps180_main', 'timing_main'], 'fps180_sdk',
               'd2a65f1093c7d3ff8a51bc2b90ac5f199c29e8e67dcad356c81d53f56d86f153', 'bf2d45da73e8c711261ba63df2ae2fc9c1e781b944c80e227475d87f655bc4f8'),
}


def iter_files(source):
    """Yield (name, bytes) for every file in a ZIP (also ZIPs inside it) or a folder."""
    if os.path.isdir(source):
        for root, dirs, files in os.walk(source):
            dirs[:] = [d for d in dirs if d != '.git']
            for f in files:
                p = os.path.join(root, f)
                with open(p, 'rb') as fh:
                    data = fh.read()
                yield p, data
                if f.lower().endswith('.zip'):
                    yield from iter_zip(io.BytesIO(data), p)
    else:
        yield from iter_zip(source, source)


def iter_zip(src, label):
    with zipfile.ZipFile(src) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            data = z.read(info)
            yield f'{label}:{info.filename}', data
            if info.filename.lower().endswith('.zip'):
                yield from iter_zip(io.BytesIO(data), f'{label}:{info.filename}')


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    want = {h: role for role, h in UPSTREAM.items()}
    found = {}
    for name, data in iter_files(sys.argv[1]):
        role = want.get(hashlib.sha256(data).hexdigest())
        if role and role not in found:
            found[role] = (name, data)
    missing = [r for r in UPSTREAM if r not in found]
    if missing:
        sys.exit('Not found in the given source (wrong mod version?): ' + ', '.join(missing))

    here = os.path.dirname(os.path.abspath(__file__))
    dist = os.path.join(here, 'dist')
    work = os.path.join(dist, '_upstream')
    os.makedirs(work, exist_ok=True)
    paths = {}
    for role, (name, data) in sorted(found.items()):
        paths[role] = os.path.join(work, role + '.pchtxt')
        with open(paths[role], 'wb') as f:
            f.write(data)
        print(f'using {name}')

    failed = False
    for option, (out_name, main_roles, sdk_role, want_main, want_sdk) in OPTIONS.items():
        patches = {}
        bid, blob, _ = pchtxt2ips.convert([paths[r] for r in main_roles])
        assert bid.rstrip('0') == MAIN_BID, bid
        patches[pchtxt2ips.patch_file_name(bid)] = (blob, want_main)
        bid, blob, _ = pchtxt2ips.convert([paths[sdk_role]])
        assert bid.rstrip('0') == SDK_BID, bid
        patches[pchtxt2ips.patch_file_name(bid)] = (blob, want_sdk)

        for name, (blob, want_hash) in patches.items():
            h = hashlib.sha256(blob).hexdigest()
            ok = h == want_hash
            failed |= not ok
            print(f'{option}: {name} {"OK" if ok else "MISMATCH"} ({len(blob)} bytes, sha256 {h})')
        out = os.path.join(dist, out_name)
        shutil.rmtree(out, ignore_errors=True)
        d = os.path.join(out, 'kaihen', 'exefs_patches', PATCH_FOLDER)
        os.makedirs(d)
        for name, (blob, _) in patches.items():
            with open(os.path.join(d, name), 'wb') as f:
                f.write(blob)
        with zipfile.ZipFile(os.path.join(dist, out_name + '.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
            for root, _, files in sorted(os.walk(out)):
                for f in sorted(files):
                    p = os.path.join(root, f)
                    z.write(p, os.path.relpath(p, out))
    shutil.rmtree(work)
    if failed:
        sys.exit('\nSome outputs differ from the reviewed builds: do not use them.')
    print('\nDone. In dist/: one folder per option (copy its contents to the SD card root) and its ZIP.')


if __name__ == '__main__':
    main()
