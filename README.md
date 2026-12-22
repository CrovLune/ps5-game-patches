# PS5 Game Patches

Game-specific patches for PS Patch System. Each title lists the game build it was checked against and any settings needed to use its patches.

## Supported games

| Game | Title ID | Game version | Patches |
| --- | --- | --- | --- |
| [Resident Evil 2 Remake](patches/PPSA04289/README.md) | PPSA04289 | 01.000.003 | 120 Hz output with native ray tracing, 40 fps cap |
| [Resident Evil 3 Remake](patches/PPSA03953/README.md) | PPSA03953 | 01.000.004 | 120 Hz output with native ray tracing, 40 fps cap |

## Candidates under development

| Game | Build | Work started | Status |
| --- | --- | --- | --- |
| [Code Veronica X PAL](patches/CUSA07343/README.md) | CUSA07343 01.00 / SLES-50306 | 60 Hz/30 FPS boot Lua, PAL timer compensation, CVX60 startup/heap integration and image-quality profile | Filename-loader XML verified on PS5; graphics testing pending; 13 offline tests pass |

## Install supported XML patches

1. Open the game's folder under `patches/` and find the XML named for its title ID. Check that the title ID and game version match your installation.
2. Copy the XML to `/data/user/patches/xml_prospero/` on a console running PS Patch System. If the console already has a file for that title, save a copy before replacing it.
3. In the patch manager's **PS5** tab, enable the entries named in the game's README. Follow its in-game settings, then close and relaunch the game.

To revert, disable the entries in the patch manager and relaunch the game. [PS Patch System documentation](https://github.com/illusionyy/ps-patch-system)

## Developing new patches

The same capture, disassembly, assembly and instruction-testing tools used for
cheats can help create frame-rate and other game executable patches. See:

- [Development workflow](docs/DEVELOPMENT.md): capture readable code, map addresses,
  trace settings/state transitions, build reversible candidates and verify output.
- [Tool inventory and setup](docs/TOOLS.md): Python, Capstone, Unicorn, pytest,
  Clang/LLVM, the PS5 SDK, Docker and the existing console interfaces.
- [SDK toolchain recipe](toolchain/README.md): use an existing image or build a
  replacement from a selected upstream SDK release.

For host-side analysis:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python tools/check_setup.py
```

This repo distributes PS Patch System XML. The RE2 offline helper can also write
a verified, separate readable ELF analysis copy. A loaded memory image or patched
ELF is not automatically an installable encrypted/signed `eboot.bin`; that requires
its own supported preparation and deployment process. The workflow explains these
outputs and their different verification requirements.

## Repository layout

Each supported `patches/<TitleID>/` folder contains its XML, instructions and
verification tools. Experimental folders explicitly identify their artifact type
and outstanding validation; do not treat a boot-Lua candidate as an XML patch.

`docs/` contains the reusable development workflow and tool inventory. `tools/`
contains read-only environment checks; `toolchain/` contains SDK setup instructions
and a replacement Docker build recipe. Full game binaries, captures and SDK
archives stay outside Git.
