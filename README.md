# PS5 Game Patches

Game-specific patches for PS Patch System. Each title lists the game build it was checked against and any settings needed to use its patches.

## Supported games

| Game | Title ID | Game version | Patches |
| --- | --- | --- | --- |
| [Resident Evil 2 Remake](patches/PPSA04289/README.md) | PPSA04289 | 01.000.003 | 120 Hz output with native ray tracing, 40 fps cap |
| [Resident Evil 3 Remake](patches/PPSA03953/README.md) | PPSA03953 | 01.000.004 | 120 Hz output with native ray tracing, 40 fps cap (console test pending) |

## Install

1. Open the game's folder under `patches/` and find the XML named for its title ID. Check that the title ID and game version match your installation.
2. Copy the XML to `/data/user/patches/xml_prospero/` on a console running PS Patch System. If the console already has a file for that title, save a copy before replacing it.
3. In the patch manager's **PS5** tab, enable the entries named in the game's README. Follow its in-game settings, then close and relaunch the game.

To revert, disable the entries in the patch manager and relaunch the game. [PS Patch System documentation](https://github.com/illusionyy/ps-patch-system)

## Repository layout

Each `patches/<TitleID>/` folder contains the installable XML, a README with game-specific instructions, and any verification tools for that title.
