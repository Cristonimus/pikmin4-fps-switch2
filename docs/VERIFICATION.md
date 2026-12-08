# How the port was checked

## Inputs

The original files, identified by the SHA-256 listed in the original mod's `docs/catalog.json`
(release 1.0-beta1):

| Role | Original file | SHA-256 |
|---|---|---|
| 60 FPS, game | `P4 - FPS 60/exefs/1.1.1.pchtxt` | `60b5a53629705bef68e0cc68856554ffe7d44dd8c2c43a7c2a0b6ceb0c918ab1` |
| 60 FPS, SDK | `P4 - FPS 60/exefs/1.1.1_sdk.pchtxt` | `259d8d2c19c5e0e17d76cb61845552ab5ec9cd6f249ea37db6924e329b79ad67` |
| 120 FPS, game | `P4 - FPS 120/exefs/1.1.1.pchtxt` | `d6839f97ddb39839b9640ff85ce69428af13cfb3c99a69420c748c1b63715536` |
| 120 FPS, SDK | `P4 - FPS 120/exefs/1.1.1_sdk.pchtxt` | `0efacfbb3f4744e0b7c6e1155ee07cbef35f5b7817de0fab3dbcaaa88575536c` |
| 180 FPS, game | `P4 - FPS 180/exefs/1.1.1.pchtxt` | `1ce16970d65d4f5aa663e452c2ce4fbebed64e3f8a1a195f1abf88b942148256` |
| 180 FPS, SDK | `P4 - FPS 180/exefs/1.1.1_sdk.pchtxt` | `6f70a80999e0ad5555d0d667875a1efc2ed54897ac3ec2b51a6a46fae9c01760` |
| Movement and timers | `P4 - Pikmin Movement and Timers/exefs/1.1.1.pchtxt` | `52871f4cf30507bc001f9877fcf5cf3e111f3a929c225a5215c3a87b9589be2a` |

## Conversion

`tools/pchtxt2ips.py` follows IPSwitch's rules (`@nsobid-`, `@flag offset_shift 0x100`,
`@enabled`/`@disabled`, `@stop`). The two game-side files are merged into one IPS32 file. They share no
addresses: a write that conflicts is an error.

| Option | Output | SHA-256 |
|---|---|---|
| fps60 | `060F827BD2B38703E9EA11E3210D89BC.ips32` (main, 25 records, 600 bytes) | `9c86431d24347176e930a3117a167df8fd03247589fe840fd9403bb023a6895c` |
| fps60 | `30A1E87B52F5A2AC9879685CBFB93D7CD53114D2.ips32` (sdk, 1 record) | `cc09c1438b09d72b4fd252c23ee1a980c425820377c464feafbe8e055db185ee` |
| fps120 | main | `dca6ca05741d05c05b348c0c5df0b8ba2468f24fa6e6798f51d1cd29893595ac` |
| fps120 | sdk | `a0728b53cd4cfc5a6eb5009724809e5a2a495d3d3261edd7dd8d3e739f9bf264` |
| fps180 | main | `d2a65f1093c7d3ff8a51bc2b90ac5f199c29e8e67dcad356c81d53f56d86f153` |
| fps180 | sdk | `bf2d45da73e8c711261ba63df2ae2fc9c1e781b944c80e227475d87f655bc4f8` |

The three options are identical except for the following.

| Option | Frame-rate target (`0x62F0B38`) | Present interval (`0x62F09A0`) | SDK swap interval (`0x4411C0`) | Hook at `0x62F0B24` |
|---|---|---|---|---|
| fps60 | 60.0 | 1 | 1 | `mov w9, #1` |
| fps120 | 120.0 | 0 (vsync off) | 0 | `mov w9, #0` |
| fps180 | 180.0 | 0 (vsync off) | 0 | `mov w9, #0` |

## Checks against the game's 1.1.1 code

These were done on decompressed copies of the 1.1.1 `main` and `sdk` (not distributed).

- **Build IDs:** the `main` and `sdk` build IDs match the patch file names.
- **Hook sites:** every hook site holds a real instruction in 1.1.1, as expected: each is a function
  prologue or the instruction the hook replays.
- **Code caves:** every code-cave byte the patches write to (`0x62F09A0`–`0x62F0F47`) is zero in 1.1.1.
  These caves are past the end of `main`'s code segment (`0x62F0890`), in the page padding before
  read-only data (`0x62F1000`).
- **Disassembly of the added code:**
  - every hook branches into its cave, and every cave returns to the instruction after its hook;
  - each cave replays the instruction its hook overwrote;
  - the one relocated `ADRP` (`0x605141C` to `0x62F09A4`) still resolves to the same page (`0x9FF3000`).
- **All three options:** they share every hook site, code cave and branch, and differ only in the values
  in the table above.
- **kaiHEN's own code:** kaiHEN applies IPS patches to a virtual copy of the code file, not to memory.
  So kaiHEN's own patching code (`layeredfs/codefs_ips.cpp` and `codefs_nso.cpp`, 20261201.1) was
  compiled on a PC and run on the 1.1.1 `main` and `sdk`.
  - Its output is byte-identical to the expected patched code (fps60). The fps120 and fps180 builds also
    apply cleanly.
  - It grows the code segment to cover the caves (virtual code size `0x62F0F48`).

## On a console

- **Placement check:** a patch that freezes the game at its first instruction (`nnMain`, `b .`), placed
  in `kaihen/exefs_patches/`, froze Pikmin 4 1.1.1 on a black screen. This confirmed the placement and
  build-ID matching.
- **The mod itself:** the fps60 files were then used on a Nintendo Switch 2 (system 23.0.1,
  kaiHEN 20261201.1), and the game ran at the higher frame rate with the patches applied.

- The fps120 and fps180 options have **not** been run on a console.

`build.py` reports any output that isn't byte-identical to these reviewed builds, and exits with an error.
