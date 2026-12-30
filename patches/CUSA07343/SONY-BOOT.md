# Sony boot loading and staged CVX60 testing

Status: combined CVX60/16:9/low-blur profile installed and tested on the PS5.
The user confirmed normal loading and picture/audio. Internal-counter sampling
measured 59.85 custom swaps/s over 23.994 seconds, with no late-frame fallbacks.
[Exact evidence and limits](sony-live-verification.json).

## Normal startup: PS Patch System

Use **PS Patch System** as the graphics loader. Its
[upstream documentation](https://github.com/illusionyy/ps-patch-system#features)
includes mounting `/data` inside the game sandbox. **ShadowMount is unnecessary
when that mount works.** The final CVX60 loader does not use ShadowMount's
backports or package-file overlays. CheatRunner is separate and is needed only
for the optional health/ammo/save cheats and our diagnostic reader.

1. Start the normal console environment and **PS Patch System**.
2. Keep the existing external config/profile files in place and the CUSA07343
   filename-loader entry enabled in the patch manager's **PS4** tab.
3. Launch Code Veronica normally. No graphics selection is needed in CheatRunner.

**Dependency-test status:** the measured session had both PS Patch System and
ShadowMount running. PS Patch System-only startup has not yet been isolated on
this console; its documented mount support is not the same as a completed local
single-service test.

To validate the smaller setup, use the next normal console startup without
starting ShadowMount. Start PS Patch System, launch the game, and check new
`runtime.log` entries from that launch for the selected profile and successful
CVX60 initialization. Confirm the sandbox `/data` path is accessible and the save
loads normally. If this succeeds, leave ShadowMount off for this graphics setup.
If `/data` is missing, diagnose PS Patch System's mount; ShadowMount is an optional
fallback for the alias, not a required CVX60 component. Disable the filename-loader
entry before attempting stock startup without a working `/data` mount. Do not
remove an active game's mount to perform the isolation test.

## File loading

The installed title loads `/app0/patches/SLES-50306_config.lua` and its title CLI
file. Keep the original CLI and `config-emu-ps4.txt`: stock rendering is already
2x2 with EdgeSmooth. No new native emulator or signed package is needed.

The working loader uses PS Patch System's executable XML support to change
only the 19-byte native filename at module offset 0x004FA205 from
`config-emu-ps4.txt` to `/data/cvx.cfg` plus zero padding. The live original matched
at CUSA07343 01.00. The copied config changes only `--path-patches` to the external
directory containing both the stock CLI and the probe Lua. All VMC/save paths and
the original package remain unchanged. The fallback passed a real boot test:
the probe log reports the memory, register, instruction-replacement, hook and
widescreen APIs as functions and confirms the main-frame hook was reached. Stock
PAL GS mode was 0x00030001 during this probe. This verifies the loader and API
exposure; graphics behavior is a separate test.

## Earlier file-overlay attempt (history)

ShadowMount+ 1.7beta12's documented installed-package overlays require NSFS.
The attempted source was
`/data/homebrew/backports/CUSA07343/patches/SLES-50306_config.lua`.
The sandbox `/data` alias appeared, but the game still saw its 234-byte stock Lua
and produced no probe log. That route was abandoned and its probe file removed.
It is not part of the working setup. The successful filename redirect above uses
PS Patch System instead.

## Probe before graphics

1. Read the current title/build from the existing CheatRunner service. Confirm
   CUSA07343 01.00 and SLES-50306; don't reuse an earlier process ID or module base.
2. Close the game normally. Back up the stock title Lua and CLI outside Git.
   Refuse to overwrite unrelated external config/profile files. Record transfer hashes.
3. Create `/data/cvx-graphics/patches/`. Place [sony_boot_probe.lua](sony_boot_probe.lua)
   there as `SLES-50306_config.lua` alongside the unchanged stock title CLI.
   Use `sony_config.py` to copy the original config to an external output,
   changing only `--path-patches` to `/data/cvx-graphics/patches`, then transfer
   it to `/data/cvx.cfg`. Verify transfers. Install [CUSA07343.xml](CUSA07343.xml)
   at `/data/user/patches/xml_orbis/CUSA07343.xml` (PS4 tab), then enable only its
   filename-loader entry. Do not put this CUSA XML in the PS5 XML folder.
4. Launch normally and stop at the main menu. Read
   `/data/cvx-graphics/boot-probe.log` and fresh patch-manager launch diagnostics.
5. Require `loaded probe v1`, the main-frame marker and the relevant APIs:
   `ReadMem16`, `ReadMem32`, `WriteMem32`, `AddHook`, a supported GPR getter/setter,
   `eeInsnReplace` and `SetDisplayAspectWide`. The probe does not alter graphics,
   inventory, saves or the game's instructions.

If the log is absent, establish whether the filename redirect and sandbox `/data` mount work
before drawing conclusions about Lua APIs. The probe's `print` marker can also
help if host file IO is unavailable. Do not enable the full candidate just because
an FTP copy succeeded.

## Base, renderer, then picture settings

Generate fresh output folders with `sony_cvx60.py` as shown in the main README.
The generator takes the pinned PAL CVX60 release and a verified external RAM
capture; it does not redistribute the game or include an embedded release blob.

Stage each profile in a separate immutable directory, with its own title Lua and
the unchanged CLI. Once the running session has passed boot, the copied external
config can be atomically switched to the next profile: the currently loaded Lua
is retained and the new config is read only at the next boot. Verify the config
readback, then close/relaunch normally and check diagnostics. Do not hot-patch
graphics instructions or replace the currently loaded script during play.

| Stage | Builder options | Required observation |
| --- | --- | --- |
| PAL 30 FPS base | `--renderer base30 --four-three --blur stock` | Progressive mode accepted, normal movement/audio/timers, no startup regression |
| CVX60 | `--renderer cvx60 --four-three --blur stock` | `CVX60 initialized` marker, payload/entry/heap readback, extra renderer frames actually executing |
| Final picture | `--renderer cvx60 --blur low` | Host 16:9 plus correct game FOV/FMV geometry; reduced blur and preserved lighting |

The current builder includes the [late-frame dialogue pacing correction](LATE-FRAME-PACING.md).
Existing generated Lua must be rebuilt; the filename XML is unchanged. The fixed
profile changes only the CVX60 late branch to use the native two-vblank swap.

The final profile uses guarded data writes for the three official PAL widescreen
values. An emulator Vsync hook reapplies them only when their original values
are present, including menus/startup FMVs where the gameplay play clock is idle;
unknown third-party values remain untouched. Low blur changes
the verified PAL blend-alpha instruction from 0x60 to 0x70 without skipping passes.
Stock fog, clipScissors and 2x2/EdgeSmooth remain in place. `--blur off` is a later
comparison option, not an already-validated improvement.

`/data/cvx-graphics/runtime.log` records registration and CVX60 initialization.
Those markers are not FPS measurements. Compare distinct presented frames and
frame pacing, movement and play-clock progress over wall time. Check gameplay,
room transitions, FMVs, inventory/map, mirrors/thermal views, audio and timed
events. CVX60 intentionally retains some 30 FPS paths and adds roughly one frame
of display latency. Neither a 60 Hz signal nor a screenshot proves 60 FPS motion.

## Rollback

For a quick diagnostic fallback, point `/data/cvx.cfg` back to the known-working
probe directory and relaunch normally. For stock behavior, disable only
"Experimental external Sony boot configuration" in PS Patch System, then close
and relaunch normally. Verify the native filename is `config-emu-ps4.txt` again
and that stock startup succeeds before removing the owned external config and
profiles. Deleting `/data/cvx.cfg` while its filename patch remains enabled would
break startup. Do not delete a whole patch-backup/backports tree, change other
games or edit saves. Keep logs for diagnosis.

The guest heap reservation, payload and code changes live only in that process.
A fresh process with the filename patch disabled restores stock behavior. Existing separate
CheatRunner health/ammo/save cheats are not edited by this graphics procedure.

## Reuse and profile selection

The external files and XML selection persist on disk. Each new game process
reloads the selected profile before guest execution. A fresh console session
requires PS Patch System and its working sandbox `/data` mount. ShadowMount is
not a prerequisite when that mount is available; see the dependency-test status
above. This work did not configure console-wide payload autostart.

The deployed profile layout is:

```
/data/cvx.cfg                         # selects quality-pacing1; read at next game boot
/data/cvx-graphics/patches/            # known-working no-graphics probe + stock CLI
/data/cvx-graphics/base30/             # base30, 4:3, stock blur
/data/cvx-graphics/cvx60/              # CVX60, 4:3, stock blur
/data/cvx-graphics/quality/            # prior profile; late-frame dialogue timing bug
/data/cvx-graphics/quality-pacing1/    # current: CVX60, 16:9, low blur + pacing fix
```

Each directory contains `SLES-50306_config.lua` and the unchanged stock
`SLES-50306_cli.conf`. Generate a selector from the owned stock config:

```sh
python3 patches/CUSA07343/sony_config.py /external/config-emu-ps4.txt \
  --profile-path /data/cvx-graphics/quality-pacing1 --output /external/new-cvx.cfg
```

Upload to a separate temporary `/data` filename, verify it, then rename it to
`/data/cvx.cfg`. The running script stays unchanged; selection takes effect on
the next normal game relaunch. Keep the known-working probe available for recovery.

## Verification completed

All 13 offline tests passed with the pinned release and verified PAL capture.
Both base-only and CVX60 Lua output passed `luac -p`. The actual CVX60 state-check
routine ran under MIPS64 emulation and cleared exactly its declared BSS, preserved
adjacent memory and kept state on a second same-build call. Lua execution tests
confirmed initialization ordering, original-word/occupied-memory refusal, heap
reservation, entry-readback failure rollback and guarded aspect updates without
requiring the play-clock hook. Real PS5 tests then confirmed the loader/API probe,
base30 startup, CVX60 initialization/heap reservation, final widescreen readbacks
and user-observed normal gameplay/audio. Nine same-room gameplay snapshots
measured 1,436 custom swaps, 718 extra-frame ticks and 1,196 PAL play units over
23.994 seconds, with zero late/vanilla/camera-cut fallback ticks in that window.
This is not a distinct-frame HDMI capture; broader scene/FMV regression remains.
