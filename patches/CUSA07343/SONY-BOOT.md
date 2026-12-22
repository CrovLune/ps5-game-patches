# Sony boot loading and staged CVX60 testing

Status: combined candidate built and tested offline; no graphics changes installed
or FPS measurement completed on the PS5 yet. The initial file-overlay probe did
not load. The filename-only native patch fallback subsequently loaded the probe
successfully, reached the main menu, and exposed the required Lua APIs.

## File loading

The installed title loads `/app0/patches/SLES-50306_config.lua` and its title CLI
file. Keep the original CLI and `config-emu-ps4.txt`: stock rendering is already
2x2 with EdgeSmooth. No new native emulator or signed package is needed.

An already-installed, functioning ShadowMount+ 1.7beta12 documents per-title
plain-file overlays for installed packages whose app0 uses NSFS. Its fallback
source is:

```
/data/homebrew/backports/CUSA07343/patches/SLES-50306_config.lua
```

This is intended to replace the game's view of its title Lua on the next launch. Its
documented writable `/data` sandbox alias supplies the diagnostic log directory.
See the [version-specific documentation](https://github.com/drakmor/ShadowMountPlus/blob/1.7beta12/README.md).
The overlay service must already be working before continuing. Presence of an
old debug log or an ELF on disk is insufficient; check the current service and
fresh launch log. This procedure does not install or modify console enablement,
kernel components, entitlements or package signatures.

On the actual first test, `/data` was mounted into the game sandbox but the title
Lua still matched the 234-byte stock file, and no probe log appeared. Therefore
this direct app0 overlay route is **not established for this title**. Its NSFS-only
precondition is relevant; don't assume support from the title ID prefix alone.

The fallback uses the existing PS Patch System's executable XML support to change
only the 19-byte native filename at module offset 0x004FA205 from
`config-emu-ps4.txt` to `/data/cvx.cfg` plus zero padding. The live original matched
at CUSA07343 01.00. The copied config changes only `--path-patches` to the external
directory containing both the stock CLI and the probe Lua. All VMC/save paths and
the original package remain unchanged. The fallback passed a real boot test:
the probe log reports the memory, register, instruction-replacement, hook and
widescreen APIs as functions and confirms the main-frame hook was reached. Stock
PAL GS mode was 0x00030001 during this probe. This verifies the loader and API
exposure; graphics behavior is a separate test.

## Probe before graphics

1. Read the current title/build from the existing CheatRunner service. Confirm
   CUSA07343 01.00 and SLES-50306; don't reuse an earlier process ID or module base.
2. Close the game normally. Back up the stock title Lua and CLI outside Git.
   Refuse to overwrite an unrelated existing overlay. Record the new overlay's hash.
3. Create `/data/cvx-graphics/patches/`. Place [sony_boot_probe.lua](sony_boot_probe.lua)
   there as `SLES-50306_config.lua` alongside the unchanged stock title CLI.
   Use `sony_config.py` to copy the original config to an external output,
   changing only `--path-patches` to `/data/cvx-graphics/patches`, then transfer
   it to `/data/cvx.cfg`. Verify transfers. Install [CUSA07343.xml](CUSA07343.xml)
   at `/data/user/patches/xml_orbis/CUSA07343.xml` (PS4 tab), then enable only its
   filename-loader entry. Do not put this CUSA XML in the PS5 XML folder.
4. Launch normally and stop at the main menu. Read
   `/data/cvx-graphics/boot-probe.log` and the fresh overlay launch log.
5. Require `loaded probe v1`, the main-frame marker and the relevant APIs:
   `ReadMem16`, `ReadMem32`, `WriteMem32`, `AddHook`, a supported GPR getter/setter,
   `eeInsnReplace` and `SetDisplayAspectWide`. The probe does not alter graphics,
   inventory, saves or the game's instructions.

If the log is absent, establish whether the file overlay and sandbox alias exist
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

The final profile uses guarded data writes for the three official PAL widescreen
values. It reapplies them at the play-clock callback only when their original
values are present; unknown third-party values remain untouched. Low blur changes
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

## Verification completed

All 13 offline tests passed with the pinned release and verified PAL capture.
Both base-only and CVX60 Lua output passed `luac -p`. The actual CVX60 state-check
routine ran under MIPS64 emulation and cleared exactly its declared BSS, preserved
adjacent memory and kept state on a second same-build call. Lua execution tests
confirmed initialization ordering, original-word/occupied-memory refusal, heap
reservation, entry-readback failure rollback and guarded aspect updates. Runtime APIs, startup/JIT ordering and
the picture/motion checklist remain real-console checks.
