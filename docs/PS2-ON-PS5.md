# PS2 games on PS5: repeatable patch-development recipe

This is the workflow used to build and test Code Veronica's Sony-emulator
CVX60/16:9/low-blur profile. It starts with an owned game and existing console
services. The workflow carries over to another game; the addresses, timing,
patch code and emulator APIs must be established for that exact build.

For installing the existing Code Veronica profile, use its
[setup/reuse/rollback guide](../patches/CUSA07343/SONY-BOOT.md). For developing a
new one, start with the [case template](PS2_CASE_TEMPLATE.md).

## 1. Identify the emulator before choosing a patch format

| Backend | Working approach | What needs separate verification |
| --- | --- | --- |
| Sony PS2 Classics emulator inside a PS4 title on PS5 | Native host XML when needed to load an external text config; title Lua for guest patches and callbacks | Host CUSA/version, emulator build, guest serial/region, Lua APIs and boot order |
| A separately installed PS2 emulator/port | Its own supported per-game patch/config mechanism | The actual port's capabilities and format; desktop PCSX2 features are not automatically present |
| Unknown backend | Inventory its executable, config and readable game metadata first | Do not assume Sony Lua or PNACH support from the game name or console alone |

Our proven implementation is the **Sony** row. CVX60 is a Code Veronica-specific
renderer, not a universal 60 FPS patch for other PS2 games.

## 2. Tools actually used

These are recorded session versions, not a claim that they are the latest.
The [full inventory](TOOLS.md) covers installation and availability.

| Tool | Recorded version / location | Role |
| --- | --- | --- |
| Python | Scripts support 3.9+ | Binary parsing, manifests, deterministic generators, HTTP/FTP, reader transport and timing |
| Capstone | 5.0.7, pinned in `requirements-dev.txt` | Native x86-64 and guest MIPS disassembly; inspect EE instructions carefully because R5900 decoding is not complete |
| Unicorn | 2.1.4, pinned | Offline native/MIPS instruction execution; MIPS64 was needed for CVX60's DADDU instructions |
| Python unittest | Standard library | The 13 PAL base/Sony integration tests; pytest is available for other cases |
| Lua and luac | Host 5.5.1; target Sony Lua 5.3 | Mock callback execution and source syntax checks; deploy source, never host-produced Lua bytecode |
| Docker SDK image | Local `cheatrunner-recovery-toolchain:local` | Reproducible environment for native read-only helper compilation |
| Clang / LLD | Observed 18.1.3 | Compile/link helpers; SDK wrapper `/opt/ps5-payload-sdk/bin/prospero-clang`, target `x86_64-sie-ps5` |
| CheatRunner compatibility fork | [0.18.1-crov.1](https://github.com/CrovLune/CheatRunner/releases/tag/v0.18.1-crov.1) | Current title/build/process discovery and optional gameplay cheats; not the graphics Lua loader |
| Existing payload loader | TCP 9021 in this session | Execute the separately compiled, bounded read-only helper |
| Existing FTP service | TCP 2121 in this session | Read selected files and transfer config/Lua/XML; Python ftplib was used |
| PS Patch System | Installed build 38108724867; web port 23900 | Apply the native filename XML and provide the documented sandbox `/data` mount |
| ShadowMount+ | 1.7beta12 in the measured session | Supplied a `/data` alias during research; its direct package-Lua overlay failed and was abandoned |
| Git, GitHub CLI, Gitleaks | Existing host tools | Version code/evidence, publish and check repository contents for secrets |

The native PS5 SDK did **not** compile CVX60's MIPS payload. We imported the pinned
public PAL release through a strict parser. Rebuilding guest EE code would need
an appropriate, separately verified EE toolchain; the upstream CVX60 builder uses
ee-gcc 2.9. Do not confuse the native helper compiler with a guest compiler.

Ports are observed configuration, not portable guarantees. The SDK image is a
local asset, not a public image that cloning this repo downloads. See
[toolchain setup](../toolchain/README.md).

The existing local SDK image fingerprint recorded on 2026-12-22 is
`sha256:66fd1e5d11e965de7ac3b46a2668ac44b8d4a4f7c58dfb4e990a77be969f8ff0`.
The SDK release number in that image was not identified. Export/restore the
image outside Git when exact environment recovery is needed; its tag alone is
not an immutable version pin.

Host setup from this repository's root:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python tools/check_setup.py
# When using the separately available SDK image:
.venv/bin/python tools/check_setup.py --toolchain
# Optional read-only check of your existing console service:
.venv/bin/python tools/check_setup.py --console-base-url http://PS5-IP:9999
```

Install compatible host Lua/luac separately and record their versions. Unicorn
instruction tests need a host environment that permits its JIT. Neither a Lua
mock nor Unicorn's MIPS CPU implements the complete PS2, GS, VU, devices or timing.

## 3. Record identity and find the real game process

Record the PS4/PS5 title ID and version, emulator executable/build hash, guest
serial and region, matching patch CRC where available, and baseline input hashes.
A PAL/US/JP patch is not interchangeable merely because the title is the same.
An emulator update can also change the native loader while leaving the guest game
unchanged.

Read fresh state and mappings through the existing debugger/service. Sony titles
can have both `eboot.bin` and `ps2-emu-compiler.self` processes. Verify the gameplay
process by its module layout and guest serial in the mapped EE RAM. The highest
PID, first process or a successful maps request is not sufficient. An earlier
upstream CheatRunner session returned the compiler helper even for a requested
main PID; the compatibility fork addresses that case, but still verify the result.

For a read-only snapshot, require the same title/version/PID/module base/API launch
identity before and after the operation. Record actual process birth separately.
CheatRunner's `startedAt` is its monitor's first-detection `time(NULL)`, not the
kernel's `ki_start`; those differed by one second in one CVX60 launch. Keep both
fields and their meanings instead of treating them as equivalent timestamps.
Refresh everything after a restart. Never reuse a previous game's reader constants.

## 4. Capture clean inputs and separate address spaces

Use readable owned files, an existing supported debugger export, or a bounded
reader compiled for the verified process and explicit mapped ranges. Inspect
headers and read failures before accepting the input. Readable PS2 ELF/config
files may be available inside the package's plain ISO; their availability is
package-specific. An encrypted host container is not a readable code image just
because an ELF header appears inside it.

Keep the original title Lua, CLI, emulator text config and readable guest baseline
outside Git. Record hashes. For a flat capture, record its layout and any unread
holes; zero-filled failed reads are not evidence of free memory.

| Coordinate | Meaning |
| --- | --- |
| Native module offset | Offset inside the host x86-64 emulator image |
| Native runtime address | Current native module base plus that verified offset |
| Guest EE address | Address used by the PS2 program and Sony EE Lua API |
| Host address of guest RAM | Verified EE RAM mapping base plus guest offset |
| Guest ELF file offset | `p_offset + (guest_address - p_vaddr)` in the matching file-backed PT_LOAD |

Neither Code Veronica's native offsets nor its `0x8000000000` EE mapping are
portable constants. Establish them again for another emulator/build. The host
mapping formula applies only to a verified main-RAM offset: resolve guest virtual
aliases, scratchpad, BIOS and MMIO separately instead of blindly adding their
addresses to the RAM base. Require the complete edit to fit in the relevant
mapping or ELF segment. A p_memsz-only range
can be BSS with no original file bytes.

Capstone helps inspect callers and instructions, but independently check R5900
operations it does not decode correctly. Use MIPS32 or MIPS64 execution tests as
appropriate; neither should be mistaken for full EE/VU emulation.

## 5. Adapt community patches into an explicit manifest

Use sources for the exact serial/region/CRC and pin the release/commit and hash.
Classify each operation before translating it:

| Operation | Treatment |
| --- | --- |
| Guest instruction replacement | Guard the complete original opcode and register a boot/JIT replacement |
| Partial byte/halfword instruction edit | Reconstruct and verify the full original/replacement word |
| Guest data/FOV/viewport value | Guard and write data at the correct initialization point; consider whether the game rewrites it |
| Conditional/extended cheat code | Implement its actual condition and operation; do not strip a prefix and assume a direct store |
| New guest code + entry redirects | Audit code, rodata, BSS, allocation lifetime, initialization and branch targets |
| Emulator setting | Verify that this emulator exposes and implements it |

A type prefix in an extended cheat code is not part of the address. Keep numeric
opcode values separate from their little-endian byte serialization. Validate all
original words before producing output, and keep source credits/licences.

Detect overlaps between the base patch, renderer, visual fixes, existing cheats
and other managers. In Code Veronica, a door-skip patch shares an entry site with
CVX60, so it was not combined. Never silently let patch order choose the winner.

## 6. Prove a boot loader with a no-graphics probe

Start with the game's own API request and preserve its existing title fixes.
Probe required functions, log a unique/fresh marker and reach a known guest hook
before enabling graphics changes. The
[working probe](../patches/CUSA07343/sony_boot_probe.lua) is a case reference, not a
universal title config. Payload integration additionally requires the entry-point
API, which the builder checks and the base profile logs.

For the Sony route, the important roles are:

| Layer | Job |
| --- | --- |
| PS Patch System XML | Select a verified native filename/config loader for this exact host build |
| Copied emulator text config | Point `--path-patches` to the external directory |
| Per-title CLI | Preserve the stock title-specific emulator options |
| Per-title Lua | Register guest/JIT replacements, hooks and initialization |
| CheatRunner | Discovery/diagnostics and independent gameplay cheats |

PS Patch System documents its own sandbox `/data` mount. Use it as the primary
setup; ShadowMount is unnecessary if that mount works. The measured CVX60 session
had both services running, so isolated PS Patch System-only startup is still
pending. Do not turn that into a claim that both are required. See the
[dependency verification procedure](../patches/CUSA07343/SONY-BOOT.md#normal-startup-ps-patch-system).

For another Sony build, independently find and verify the config filename in the
native image. If using a filename redirect, ensure the new path, terminating NUL
and padding fit the original storage without touching adjacent data. Record the
XML ImageBase/address convention. For PS Patch System this case used:

```text
runtime_address = current_module_base + (XML_Address - XML_ImageBase)
```

A different native offset or string is a new porting task. Do not reuse the CVX
XML just by changing its title ID. A read-only package directory is not made
writable by sending an FTP upload; verify any actual overlay mechanism separately.
The ShadowMount package overlay attempt did not replace this title's stock Lua.

Require fresh logs from the new launch, not an old successful marker. The loader
must work before PS2 display initialization and before relevant guest code is JIT
compiled. `emu.AddEntryPointHook` was the documented, tested initialization point
for the CVX60 payload. API support must be probed for another emulator.

Sony's `eeInsnReplace` left all 57 raw base opcodes unchanged even while the new
mode and renderer were executing: its instruction replacements operate in the
JIT. Do not hot-rewrite code merely because raw memory still looks original.
Distinguish those replacements from data writes and payload loading, which have
separate raw-memory readbacks, and verify actual behavior for each operation.

## 7. Make base timing correct before adding a renderer

Separate display refresh, logic updates, rendering, audio, play-clock units,
countdown timers and animation/fade constants. A 60 Hz signal does not prove
60 unique frames or correct game speed. Simply doubling a game update can also
double input, physics, timers or audio work.

For PAL Code Veronica, the base changes 25 logic updates at 50 Hz into 30 updates
at 60 Hz. Saved play time uses PAL units, so the Lua clock callback cancels every
sixth increment; an event callback supplies steps 2,2,2,2,1,1 across six logic ticks.
Floating-point timing constants and complete fade arithmetic blocks also change.
Those ratios and hook sites belong to this game, not every PAL title.

For another game, derive which clock feeds each counter and its intended units,
then compensate only the paths whose rate changed. Test counter clamping and
register preservation. Exercise ordinary gameplay and at least one relevant timed
sequence before claiming timed-event compatibility.

## 8. Allocate and initialize any new guest renderer safely

Empty RAM is a candidate location, not proof of ownership. Inspect ELF load/BSS
limits, startup clearing, game allocator arenas, libc/kernel heap setup, thread
stacks and later overlays. Establish a reservation that prevents later allocations
from reusing the payload/state region.

The CVX60 example:

| Range / action | Verified case value; not portable |
| --- | --- |
| Original guest ELF memory end | `0x01E44900` |
| Pinned release payload | `0x01E78000` through `0x01E7B83B` |
| Payload BSS | `0x01E7B840` through `0x01E9D51F` |
| New heap start | `0x01E9D520`, passed to SetupHeap before it runs |

At the verified guest ELF-entry callback: preflight every original entry/heap
word and the entire reserved region; load code/rodata; clear padding/BSS; read
back; reserve the heap; install entry branches last. No target can be called
before its code/state exists. If initialization fails, restore original entry
and heap words before stopping startup. Define behavior for guest restarts and
snapshots; this implementation rejects a second guest entry in the same process.

[sony-integration.json](../patches/CUSA07343/sony-integration.json),
[the builder](../patches/CUSA07343/sony_cvx60.py) and
[tests](../patches/CUSA07343/test_sony_cvx60.py) contain the exact implementation.
Code Veronica's guest syMalloc arena was static BSS, but its separate startup heap
still needed reserving. Another game's allocators may be entirely different.

Keep mutable diagnostics out of native RX code pages. A prior native cheat hook
crashed by incrementing a counter in RX padding; later tests enforced actual
permissions. Do not use permissive RWX mocks to validate a read-only code page.

## 9. Add picture changes as an independent stage

A complete widescreen patch can need both host aspect selection and guest FOV,
viewport and FMV geometry edits. Guard the data, and reapply only where the game
restores known original values. A gameplay-only clock hook can miss menus and
startup FMVs: the final CVX profile uses an emulator Vsync hook for these guarded
writes instead. Preserve unknown third-party values.

For reduced blur, identify the actual blend/filter path in this build. Do not
assume that skipping a rendering pass preserves lighting, fog or effects. The
CVX PAL low-blur counterpart changes a verified blend-alpha immediate, while
retaining stock fog and the clipScissors lighting fix.

Check supported uprender/upscale options in the actual emulator. Our build
advertised only none/2x2 uprender, so we kept 2x2 and stock EdgeSmooth. No 4x4/4K
or texture-replacement support was established. Other emulators have their own
capabilities; probe them instead of inventing settings.

## 10. Run offline checks and build separate artifacts

Useful checks include full original-word refusal, ELF segment mapping, byte order,
branch destinations/delay slots, register effects, integer/float arithmetic,
allocation/BSS bounds, initialization order, occupied-memory refusal and rollback
on failed readback. Execute actual instructions where the test engine supports
them. Label mocked devices/callbacks and what they do not prove.

The CVX suite has 13 tests, including actual MIPS64 execution of the pinned BSS
initializer and Lua execution with mocked Sony APIs. These tests complement the
console test; they do not replace it.

Writers should validate all inputs first, preserve the original, refuse existing
outputs and record exactly which ranges change. Keep host analysis copies distinct
from deployable artifacts. The builder does not create, sign or package an eboot.

### Exact Code Veronica reproduction commands

These commands are for CUSA07343 01.00 / SLES-50306 only. Supply your owned clean
32 MiB capture, original text config/CLI and the
[pinned public CVX60 v2.0 PAL release](https://github.com/NobodyCatchMe-AZ92/CVX60---60fps-Patch-for-Resident-Evil-CODE-Veronica-PS2-and-GC/releases/tag/v2.0).
Inputs and build outputs stay outside Git. Existing output directories are refused.

```sh
python3 patches/CUSA07343/cvx_pal30.py verify /external/pal-guest-ram.bin
python3 patches/CUSA07343/inspect_cvx60.py /external/pal-guest-ram.bin /external/SLES-50306_6EA9DDA9.pnach
python3 patches/CUSA07343/sony_cvx60.py /external/pal-guest-ram.bin /external/SLES-50306_6EA9DDA9.pnach --renderer base30 --four-three --blur stock --output /external/new-base30
python3 patches/CUSA07343/sony_cvx60.py /external/pal-guest-ram.bin /external/SLES-50306_6EA9DDA9.pnach --renderer cvx60 --four-three --blur stock --output /external/new-cvx60
python3 patches/CUSA07343/sony_cvx60.py /external/pal-guest-ram.bin /external/SLES-50306_6EA9DDA9.pnach --output /external/new-quality
luac -p /external/new-quality/SLES-50306_config.lua
CVX_PAL_RAM=/external/pal-guest-ram.bin CVX60_PNACH=/external/SLES-50306_6EA9DDA9.pnach .venv/bin/python -m unittest discover -s patches/CUSA07343 -v
python3 patches/CUSA07343/sony_config.py /external/config-emu-ps4.txt --profile-path /data/cvx-graphics/quality --output /external/new-cvx.cfg
```

The strict parser accepts the pinned release hash, six original entry sites and
3,599 payload words; it does not import the release's separate timing component
on top of our base. Preserve the MIT licence. Follow the
[case deployment instructions](../patches/CUSA07343/SONY-BOOT.md) for external-file
layout and the native filename-loader XML.

## 11. Deploy in stages with a normal relaunch

1. Back up stock config/title files and existing selections. Prove the no-graphics
   loader probe first.
2. Load the base mode alone; check startup, a save load, audio and game speed.
3. Add the renderer with stock aspect/blur; check initialization and real execution.
4. Add widescreen/reduced blur; check geometry and preserved effects.
5. Measure the combined profile during representative gameplay, then broaden
   scene coverage when needed.

Use a new per-profile directory, with its own Lua and unchanged title CLI. The
external config selects it. Close/relaunch normally between stages. In this case,
once boot had consumed its config, an atomic selector-file rename could stage
only the next boot while keeping the running script unchanged. Use that shortcut
only when the target's config is known to be read once; otherwise close before
changing files. Do not replace a running service or hot-patch already-JITed code.
Replacing CheatRunner while a game was active previously crashed the console.

Verify uploaded bytes and the enabled XML entry. Later verify that committed
builders reproduce the deployed Lua byte-for-byte. Preserve a known-working
no-graphics probe selector for recovery.

## 12. Measure, revert and record what was proved

Ask the player to leave ordinary gameplay running in a safe, repeatable scene.
Collect read-only snapshots with host monotonic timestamps and stable process
identity before/after every sample. Reject process changes or reset/backward
counters. Keep guest saved-time units separate from seconds, and distinguish
renderer calls from actual unique HDMI frames. A TV signal panel or a startup
"initialized" log is not an FPS measurement.

Our nine samples covered 23.994 seconds: 1,436 custom swaps (59.85/s), 718 extra
frame ticks (29.92/s), and 1,196 PAL play units (49.85/s), with zero late/vanilla/
camera-cut fallback ticks in that window. The user confirmed the final picture
and audio worked. [Public verification](../patches/CUSA07343/sony-live-verification.json)
records the exact scope. We did not capture distinct HDMI frames or perform a
whole-game regression; mirrors/thermal views and some menus/effects retain
30 FPS paths in CVX60.

For recovery, first select the known-working probe, or disable only the native
filename-loader entry and relaunch for stock behavior. Keep the external config
present until that redirect is disabled and stock startup is confirmed; deleting
its target while the redirect is enabled breaks startup. Restore prior selections
without deleting unrelated files, patch caches or other games. No save edit is
needed for these runtime graphics changes.

Archive the case template fields, code, licences, input/output hashes, emulator
and tool versions, expected originals, source pins, deployment/rollback steps,
actual observations and pending checks. Keep raw game images, SDK archives,
compiled helpers, saves, host addresses and credentials outside the public repo.
Private research can retain bounded diagnostic snapshots. A game or emulator
update restarts the identification/original-word validation process.


## References and implementation entry points

- [Shared tool inventory](TOOLS.md) and [SDK environment](../toolchain/README.md).
- [PS Patch System](https://github.com/illusionyy/ps-patch-system), including its documented sandbox-data mount.
- [Sony emulator Lua API reference](https://www.psdevwiki.com/ps4/PS2_Emulation); actual support still needs a per-build probe.
- [Official PCSX2 patch sources](https://github.com/PCSX2/pcsx2_patches); validate the selected serial/CRC and operation types.
- [Pinned CVX60 source/build scripts](https://github.com/NobodyCatchMe-AZ92/CVX60---60fps-Patch-for-Resident-Evil-CODE-Veronica-PS2-and-GC/tree/0db54e57aa7ff50bfda122f5a1a4d91f347e13e2).
- [Working Sony case](../patches/CUSA07343/README.md), [loader/recovery](../patches/CUSA07343/SONY-BOOT.md), [config-copy helper](../patches/CUSA07343/sony_config.py), [base verifier](../patches/CUSA07343/cvx_pal30.py), [release audit](../patches/CUSA07343/inspect_cvx60.py), [combined builder](../patches/CUSA07343/sony_cvx60.py) and [live evidence](../patches/CUSA07343/sony-live-verification.json).

## Later regression: check logic on fallback frames

A quiet-room 60 FPS renderer measurement can miss a logic-speed bug. The
[CVX60 dialogue regression](../patches/CUSA07343/LATE-FRAME-PACING.md) ran logic
at 55.64 ticks/s in a late-only burst because its fallback accepted one elapsed
vblank. The local correction routes only that branch through the original
two-vblank swap. The repeated PS5 dialogue then measured 29.92 logic ticks/s and
the user confirmed normal speech/cut timing. Measure logic and fallback counters
alongside render swaps in heavy scenes; a correct play clock or 60 Hz signal is
insufficient. Existing generated scripts need rebuilding to receive this fix.
