# Resident Evil 2 PS5 · 40 fps with ray tracing

A game patch for **Resident Evil 2 Remake**, PS5 title **PPSA04289**, version **01.000.003**. It uses the game's native ray tracing and requests a 120 Hz signal. Once the game activates 120 Hz output, it requests a new frame every three refreshes for a 40 fps target and 25 ms cadence. The patch uses the stock render scale.

## Install

1. Copy `PPSA04289.xml` into `/data/user/patches/xml_prospero/` on a console running PS Patch System. If the console already has a file for this title, save a copy before replacing it.
2. Open the **PS5** tab in the patch manager, select **PPSA04289**, and enable **120 Hz output with native ray tracing** and **40 fps cap in 120 Hz output**.
3. In RE2, set **Ray Tracing** to **On** and **High Frame Rate Mode** to **Off**. Close and relaunch the game after changing the patch selection.

The patch manager should report **2 patches and 3 patch lines applied**. Check your TV's signal status for 120 Hz and use gameplay frame timing to check for 40 fps. On the launch-model PS5 tested, gameplay typically showed 39.9–40 fps and 25 ms, with intermittent slower frames. [PS Patch System documentation](https://github.com/illusionyy/ps-patch-system)

To revert, disable both entries and relaunch RE2.

## Verify the bytes offline

Run the Python script with a clean decrypted ELF memory dump of the supported build. It checks the original bytes at all three sites and prints the replacements. Add `--hfr-only` to check only the 120 Hz edit.

```sh
python3 re2_rt40_offline.py /path/to/eboot_dump.elf
```

Add `--output /path/to/eboot_rt40.elf` to write a separate analysis copy. For PS Patch System on the console, use `PPSA04289.xml`.
