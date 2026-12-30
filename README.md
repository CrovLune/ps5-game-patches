# PS5 Game Patches

Frame-rate and graphics patches for native PS5 games and PS2 games running on PS5, applied through PS Patch System. Includes Resident Evil 2, Resident Evil 3, Code Veronica X and CONTROL Resonant, with exact-build XMLs, setup instructions, tools and measured results.

## Supported games

| Game | Title ID | Game version | Patches |
| --- | --- | --- | --- |
| [Resident Evil 2 Remake](patches/PPSA04289/README.md) | PPSA04289 | 01.000.003 | 120 Hz output with native ray tracing, 40 fps cap |
| [Resident Evil 3 Remake](patches/PPSA03953/README.md) | PPSA03953 | 01.000.004 | 120 Hz output with native ray tracing, 40 fps cap |
| [Code Veronica X PAL](patches/CUSA07343/README.md) | CUSA07343 / SLES-50306 | 01.00 | CVX60 interpolated rendering with dialogue pacing fix, 16:9, low blur; requires external Sony Lua/config files |
| [CONTROL Resonant](patches/PPSA34547/README.md) | PPSA34547 | 01.300.300 | Quality mode targeting 40 fps through native 120 Hz / three-refresh timing; RT unchanged |

Code Veronica's boot and current saved scene were tested on a PS5: about 60
internal renderer swaps/s with widescreen and reduced blur. See its case README
for measured scope, remaining 30 FPS paths and external-file requirements.

Code Veronica's updated builder also fixes a late-frame dialogue speed-up;
[existing profiles must be regenerated](patches/CUSA07343/LATE-FRAME-PACING.md).

CONTROL Resonant's Quality-40 patch was console tested at **39.60 engine frame
tags/s** in one gameplay scene. Select **Quality** and use a **120 Hz display**;
see the [game's setup and measured scope](patches/PPSA34547/README.md). Broader
performance remains untested. The installable XML contains only the working
timing patch; the failed RT trials are archived as research.

## Install supported XML patches

1. Open the game's folder under `patches/` and find the XML named for its title ID. Check that the title ID and game version match your installation.
2. Copy PPSA XMLs to `/data/user/patches/xml_prospero/` or CUSA XMLs to `/data/user/patches/xml_orbis/` on a console running PS Patch System. If the console already has a file for that title, save a copy before replacing it.
3. In the patch manager's matching **PS5** or **PS4** tab, enable the entries named in the game's README. Follow its settings, then close and relaunch the game. For Code Veronica, prepare and verify its external files **before** enabling the filename-loader XML.

To revert, disable the entries in the patch manager and relaunch the game. [PS Patch System documentation](https://github.com/illusionyy/ps-patch-system)

## Developing new patches

The same capture, disassembly, assembly and instruction-testing tools used for
cheats can help create frame-rate and other game executable patches. See:

- [Development workflow](docs/DEVELOPMENT.md): capture readable code, map addresses,
  trace settings/state transitions, build reversible candidates and verify output.
- [PS2-on-PS5 recipe](docs/PS2-ON-PS5.md): the complete Sony-emulator workflow, actual tools, worked CVX60 commands and [new-case template](docs/PS2_CASE_TEMPLATE.md).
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
