# Pikmin 4: higher frame rates on Nintendo Switch 2 (kaiHEN)

Runs Pikmin 4 at **60 FPS** instead of 30 on a Switch 2 with kaiHEN. Movement fixes are included, so
Pikmin keep following you and jumping onto Oatchi properly at the higher frame rate.

This is a port of the patches from
[Pikmin 4 - Eden Enhancements](https://github.com/milkywaysheriff/pikmin4-eden-enhancements)
(made for the Eden emulator) to real hardware.

- **Game version:** Pikmin 4 **1.1.1 only**. Other versions are simply not affected.
- **Tested on:** Switch 2, system 23.0.1, kaiHEN 20261201.1 (60 FPS option).

## Download

Get it from the **[Releases](../../releases)** page:

| File | |
|---|---|
| **`pikmin4-fps60.zip`** | **60 FPS. Use this one.** |
| `pikmin4-fps120-EXPERIMENTAL.zip` | 120 FPS. **Don't use it yet.** |
| `pikmin4-fps180-EXPERIMENTAL.zip` | 180 FPS. **Don't use it yet.** |

> [!WARNING]
> The Switch 2 can't reach 120 or 180 FPS in this game at its normal clock speeds. These options would
> only pay off if someone comes up with a way to overclock the console, so **don't use them until
> then**. They also turn vsync off (the picture can tear), and they haven't been tested on a console.

## Install

1. Unzip the file.
2. Copy what's inside to the root of your SD card (card reader or FTP), merging folders.
3. Start Pikmin 4 as usual.

You should end up with:

```text
SD card root
└── kaihen
    └── exefs_patches
        └── pikmin4_fps_mod
            ├── 060F827BD2B38703E9EA11E3210D89BC.ips32
            └── 30A1E87B52F5A2AC9879685CBFB93D7CD53114D2.ips32
```

- The files go in `kaihen/exefs_patches/`, **not** in `kaihen/contents/0100b7c00933a000/`. Patches
  inside the game's `contents` folder are ignored.
- Installing another option replaces the current one.
- **To uninstall,** delete the `pikmin4_fps_mod` folder.

## Build it yourself

You need the original mod and Python 3.8+:

```sh
git clone https://github.com/milkywaysheriff/pikmin4-eden-enhancements
python3 build.py pikmin4-eden-enhancements
```

- **What it does:** converts the original patches and checks the results are identical to the released
  ones.
- **Output:** everything goes to `dist/`.
- **More detail:** how the port was checked is in [docs/VERIFICATION.md](docs/VERIFICATION.md).

## Credits

- **gallongg ([milkywaysheriff](https://github.com/milkywaysheriff)):** creator of
  [Pikmin 4 - Eden Enhancements](https://github.com/milkywaysheriff/pikmin4-eden-enhancements). All the
  patches are theirs; this project only converts them.
- **The kaiHEN developers ([ouncebrew/kaihen](https://github.com/ouncebrew/kaihen)):** the Switch 2 homebrew
  environment that loads these patches.
- **3096 and the [IPSwitch](https://github.com/3096/ipswitch) contributors:** the `.pchtxt` patch format
  the original mod uses.

This is an unofficial project, not affiliated with Nintendo, and it contains no game code or assets.
The scripts here are MIT-licensed ([LICENSE](LICENSE)).
