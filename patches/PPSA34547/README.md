# CONTROL Resonant — 40 FPS Quality

Target: **PPSA34547 01.300.300**, native PS5. Status: console boot and native
timing verified; one gameplay sample measured **39.60 engine frame tags/s**.
Select **Quality** in the game. The candidate retains its rendering preset and base-console upscaler.
Ray tracing and the Pro/PSSR selection are not changed.

## Console result and scope

On 2026-12-28, a standard PS5 booted and loaded the save normally with both edits.
The user confirmed stable picture/audio and a 120 Hz display signal. Both complete
patch sites matched on readback. Quality remained VSync mode 2, the applied timing
changed from `[0, 2, 360]` to `[1, 3, 360]`, and the cached enhanced-hardware flag
remained zero. All 96 sampled settings words matched in the initial before/after
snapshots. Existing cheats and the global 120 Hz override were off.

During user-confirmed gameplay in one area, **955 engine frame tags advanced over
24.11381 seconds**, or **39.60386/s**. All 25 ring snapshots were coherent, the
session stayed unchanged, and there were zero read errors. This verifies a near-40
cadence in that sample. It does not establish a locked 40 across combat/other
areas or verify unique HDMI frames and individual frame times. The 60 Hz and
failed-transition fallback branches have offline coverage but were not exercised
on a different display. [Sanitized measurement evidence](verification.json).

## Implementation

The native timing getter at module offset 0x0194B140 maps VSync mode 2 to the
60 Hz half-rate policy. Its existing adaptive mode 3 queries 120 Hz support and
returns either 120 Hz / three refreshes or the original 60 Hz / two refreshes.
The patch changes the mode-2 branch at 0x0194B177 from `740c` to `741b`, reusing
that native adaptive path. It does not select the `console-balanced` rendering
preset or change the cached enhanced-hardware flag.

A separate 47-byte edit at 0x01DD3779 guards failed output transitions. When a
120 Hz request fails while output is still 60 Hz, it rounds the divisor up while
halving it: requested divisor 3 becomes 2, yielding 30 FPS on 60 Hz. The original
floor division would turn 3 into 1. Successful transitions and the other native
branches are preserved. [Assembly](fallback.s), [manifest](patch-manifest.json).

The observed Quality settings were VSync mode 2, a 360 FPS software limit, and
applied timing `[60 Hz request, divisor 2, software limit 360]`. The half-rate
VSync policy was therefore the relevant cap. The target after a supported
transition is `[120 Hz request, divisor 3, software limit 360]`.

All offsets are native-module-relative. XML uses ImageBase 0 and AppElf eboot.bin.
A clean flat capture of the verified main image is the offline input; it is not
an installable ELF/SELF. Full captures and private session details stay outside Git.

## Offline checks

```sh
CONTROL_IMAGE=/external/clean-control-main.bin .venv/bin/python -m unittest discover -s patches/PPSA34547 -v
python3 patches/PPSA34547/control40.py /external/clean-control-main.bin --xml-output /external/new-PPSA34547.xml
```

The verifier requires the original function fingerprints and edit bytes. It
refuses mismatched captures and existing output files. Three tests passed:
actual native branch packing matches Balanced behavior, other VSync modes retain
their behavior, 126 output success/failure/divisor combinations execute correctly
against original and modified instructions, and changed originals are rejected.
Unicorn uses its Haswell model for the original BMI2 instruction. Capability
queries are mocked; AVX float loads and mutex calls outside the changed integer
branch are not treated as a full engine test.

## Installation and rollback

The [candidate XML](PPSA34547.xml) is also generated with the command above. Stage it in PS Patch System's
PS5 folder for this exact build, enable only the named Quality-40 entry and
relaunch normally with Quality selected. Keep the global VideoOut override off
for this test: the game requests 120 Hz through its own native path. Confirm
120 Hz on the display and measure gameplay separately; 120 Hz alone is not 40 FPS.
A 25 ms target also requires the scene's CPU/GPU work to fit the budget.

To revert, disable this title's entry and relaunch normally. No package or save
modification is needed. Restore any earlier per-title XML backup if applicable;
do not delete unrelated patch-manager settings or caches.

## Reproducing the investigation

Tools used: the pinned CheatRunner HTTP state/maps interfaces, an existing loader,
a bounded read-only helper built with the PS5 payload SDK in Docker, Python
standard-library sockets/HTTP/hashes/XML, Capstone x86-64 disassembly, Clang/LLVM
assembly, Unicorn instruction execution, and PS Patch System for boot application.
See the [tool setup](../../docs/TOOLS.md) and [native patch recipe](../../docs/DEVELOPMENT.md).
FTP was unavailable for this installation; a single-purpose SDK helper transferred
only this title XML using exclusive creation, fsync and exact readback. The game
was closed before staging, and no existing per-title file was replaced.

1. Read the running title/build, PID, module base and maps. Record the actual
   process birth separately from the service's first-detected timestamp. Capture
   only the verified main-image ranges; reject truncation or read errors.
2. Locate VSync/graphics strings, trace RIP-relative references, then follow the
   timing getter through its caller to the output configuration helper. Resolve
   imported VideoOut function addresses against the running module before naming
   calls. A 40 FPS float alone would miss this build's divisor-based cap.
3. Read Quality state while paused. Follow the settings pointer at 0x0568CF20
   and the timing pointer at 0x056E1D40 only after validating their readable maps.
   Observe settings+0xA4 (mode), settings+0x124 (software limit) and timing+8/+12/+16
   (applied HFR/divisor/limit). Inspect the cached hardware flag at 0x05A59F90.
4. Verify the manifest fingerprints, assemble the fallback, and run the offline
   tests. Enable the two edits together for a clean launch through PS Patch System.
5. Refresh PID/base/maps after relaunch. Read back both edit sites and applied
   timing. Sample the 16 frame tags at timing+0x28+i*0xA8 with a monotonic clock.
   Require tag modulo 16 to match its slot and the ring to span 15 frames; reject
   process changes, pointer changes and read errors. Divide latest-tag advance by
   elapsed seconds. These are engine frame tags, not an HDMI unique-frame capture.
6. Confirm TV signal, picture/audio, gameplay behavior and timing in representative
   scenes. Publish measured scope and failures rather than equating a 120 Hz signal
   with a locked 40 FPS experience. Disable and relaunch for rollback.

## Read-only console probe

The included [SDK probe](read_probe.c) checks the main mappings and actual process
birth, validates pointed-to readable allocations, and reads only this build's
settings, patch sites and frame ring. [Host transport](read_probe.py) verifies the
HTTP title/build/base and session before and after the read. It never writes game
memory. It requires the already available SDK read interface and loader.

Read `/api/state` first, then replace `CURRENT_PID` below with the fresh numeric
PID. Rebuild after every game restart. Copy `read_probe.c` into an external work
directory mounted as `/work` in the toolchain; keep compiled artifacts and output
outside Git. Use the same Docker invocation as the [SDK guide](../../toolchain/README.md),
with these compiler commands inside the container:

```sh
/opt/ps5-payload-sdk/bin/prospero-clang -O2 -Wall -Werror -DGAME_PID=CURRENT_PID /work/read_probe.c -o /work/probe.elf
/opt/ps5-payload-sdk/bin/prospero-clang -O2 -Wall -Werror -DGAME_PID=CURRENT_PID -DSAMPLE_FRAMES /work/read_probe.c -o /work/frames.elf
```

Run from the repository root, using the existing console host and external files:

```sh
python3 patches/PPSA34547/read_probe.py PS5_HOST /external/probe.elf --output /external/new-snapshot.json
python3 patches/PPSA34547/read_probe.py PS5_HOST /external/frames.elf --output /external/new-frames.json
```

The second command takes approximately 24 seconds. Keep gameplay in one scene for
the sample. Its output explicitly reports engine frame tags per second; a GPU
capture or frame-by-frame HDMI analysis is still needed for a unique-presented-frame
and frame-time assessment. Do not send a probe compiled for a stale PID.

## Ray tracing and PSSR investigation

Remedy documents a Pro-only Balanced mode combining 40 FPS, ray tracing and PSSR.
This patch borrows timing only. The native image also contains separate rendering
presets, ray-tracing controls and a conditional enhanced-hardware ML-upscaler
initialization path. A compatible independent base-PS5 RT path has not yet been
verified; enabling the entire Pro profile is not part of this candidate.

The observed enhanced-hardware flag was zero. Its getter at 0x03FB7100
feeds a conditional ML-upscaler initialization at 0x01DD4430, including an
MFSR initialization and its failure path. Separate RT quality fields and shader
names exist, but their presence does not prove that the base-console shader
variants/resources can execute that preset. The next RT experiment needs an
independent quality-setting path and verified compatible shader selection;
spoofing the global hardware flag would also alter the upscaler path. No RT
compatibility or performance claim is made for this build.

Sources:

- [Remedy's graphics-mode and refresh-rate documentation](https://remedy.helpshift.com/hc/en/5-control-resonant/faq/308-how-to-configure-a-higher-display-refresh-rate-for-control-resonant-on-playstation-5/)
- [PS5 feature overview](https://blog.playstation.com/2026/09/15/control-resonant-ps5-features-detailed/)
- [PS Patch System](https://github.com/illusionyy/ps-patch-system)
