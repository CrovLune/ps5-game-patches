# PS2-on-PS5 case template

Copy this outline into the new case's README and manifests. Replace every
placeholder using evidence from the exact game/emulator build. Follow the
[full recipe](PS2-ON-PS5.md); this is a record template, not an executable patch.

## Identity and desired result

| Field | Record |
| --- | --- |
| Game / host title ID / PS4 or PS5 platform | TODO |
| Host content/app version | TODO |
| Emulator backend, version and native-image hash | TODO |
| Guest serial / region / matching patch CRC | TODO |
| Desired logic/render/display rates | TODO |
| Timing units, audio and save compatibility requirements | TODO |
| Aspect, blur, resolution/upscale and preserved title fixes | TODO |

## Inputs and source pins

- Owned clean guest capture/ELF: external path, SHA-256, layout and capture method.
- Stock title Lua, CLI and emulator config: hashes and external backups.
- Community patch source: URL, commit/release, file hash, exact region and licence.
- Tool versions, Python dependency pins, Lua host/target versions and SDK image ID.
- Existing patch selections and known overlaps.

## Process and memory model

- Discovery method for the actual gameplay process versus compiler/helper processes.
- Fresh native module mappings and their protections; private session PID/base/birth.
- API launch-identity semantics and before/after checks.
- Verified guest main-RAM mapping and any required address-alias translation.
- ELF PT_LOAD/file-backed ranges, BSS and startup-clear boundaries.
- Allocator arenas, heap setup, thread stacks and later overlays.

Keep private session details and raw inputs outside the public case folder.

## Patch manifest

For each edit, record the address space, address, width, original/replacement
word or bytes, source, behavior and initialization/reapplication point. Separate
native loader edits, guest instruction replacements, data writes and settings.
Record conflicts and which component owns each site.

For new code, add payload/rodata/BSS ranges, reserved lifetime, original entry
words, branch targets, bootstrap API and preflight/load/readback/entry order.
Record cleanup on failure and behavior on guest restarts/snapshot loads.

## Loader and runtime prerequisites

- Backend's supported patch/config format and actual API probe results.
- Native filename redirect, only if needed: guarded original string, storage size,
  new path, module offset, XML ImageBase/address convention and exact host version.
- External config/profile layout and preserved stock CLI/title settings.
- Sandbox `/data` provider and whether it was tested alone.
- Primary graphics loader and separate optional cheat/diagnostic services.
- Whether payload autostart was configured; do not imply it from saved XML state.

For Sony, start with PS Patch System's documented mount support. Mark a fallback
provider as optional when the primary works; preserve any untested isolation step.

## Build and offline validation

List exact commands, required external inputs, output refusal/backup behavior,
input/output hashes and reproducibility checks. Include meaningful instruction,
register, arithmetic, allocation, permission, initialization and rollback tests.
Identify mocked APIs/devices and unsupported CPU/VU features. Record syntax checks
against the target language and deployment of source rather than host bytecode.

## Console test stages and evidence

| Stage | Expected result | Actual evidence / pending work |
| --- | --- | --- |
| Stock baseline | Known behavior and recoverable config | TODO |
| No-graphics loader/API probe | Fresh marker and correct process/build | TODO |
| Base timing only | Correct mode, speed, clocks and audio | TODO |
| Renderer with stock visuals | Initialized code/state and actual execution | TODO |
| Final visual combination | Geometry, blur and preserved effects | TODO |
| Repeatable gameplay measurement | Stable identity, monotonic timing, defined counters | TODO |
| Broader scenes and relaunch | Transitions, movies, menus and reapplication | TODO |

Separate requested mode, internal swap counts, unique-frame capture and user
observations. State exactly what was tested and what remains untested. Do not
interpret unchanged raw opcodes as failure until the emulator's JIT semantics
are known.

## Installation, reuse and rollback

Record every destination, backup/hash, XML entry, profile selector and relaunch
requirement. Keep a known-working no-graphics profile. Describe restoring stock
startup before deleting a redirected config. Preserve saves and unrelated games.
Explain prerequisites after a normal console restart and the exact recovery path
if a new profile fails to boot.

## Publication

Keep generators, manifests, tests, licences, instructions and bounded verification
metadata. Exclude full game images, SDK archives, compiled helpers, saves,
credentials and private host/session details. Link detailed private evidence
where appropriate without making public reproduction depend on private secrets.
