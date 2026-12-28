# Developing game executable patches

The capture, disassembly, assembly and instruction-testing tools used for cheats
also apply to executable patches for frame pacing, render settings and other game
behavior. The patch still has to be identified and verified for each exact build.
See the [tool inventory and setup](TOOLS.md). For PS2 guest games hosted by an
emulator on PS5, use the [complete PS2-on-PS5 recipe](PS2-ON-PS5.md) and
[case template](PS2_CASE_TEMPLATE.md): they cover the extra host/guest address,
boot-loading, JIT, timing and allocation steps.

## Choose the intended output

| Output | What it contains | What it establishes |
| --- | --- | --- |
| PS Patch System XML | Title/build selection and executable patch addresses/bytes | Installable patch definition for the supported manager/environment |
| Patched readable ELF analysis copy | A separate readable file with verified edits | An offline candidate for analysis; not automatically an installable eboot |
| Live research edit | Changes in one running game session | A way to investigate behavior; it does not by itself create either artifact above |
| PS2 guest boot-Lua candidate | Guarded guest instruction replacements and managed callbacks | A prototype for a compatible Sony emulator boot-loading path; not native PS5 XML |

This repository distributes XML definitions. Its RE2 helper optionally produces
an ELF analysis copy. Neither the helper nor a raw game-image capture constructs,
encrypts or signs a replacement SELF/`eboot.bin`. A playable replacement executable
would require its own supported preparation/deployment workflow and validation;
renaming the analysis file does not establish that result.

## 1. Identify and capture the exact build

Record title ID, platform, content/app versions, original executable hash, active
patch selection and capture method. For a live reader, also record the current
PID, module base, launch timestamp and mapped ranges, then recheck them immediately
before the read. A restart invalidates that session identity.

The shared analysis workflow can obtain a loaded code image through an existing
bounded reader or supported debugger export. FTP is useful for file transfer, but
the installed file may be an encrypted SELF container. An embedded ELF header
alone does not make its code readable.

Read only the intended game's mapped regions, record read failures, and describe
any zero-filled holes. If the output is a flat relative image, retain the base and
mapping table. Use a correctly formed readable ELF export when a verifier expects
ELF program headers. Do not treat a failed or partial read as original instructions.

Keep full inputs and captures outside Git. Store hashes, tool versions, mapping
metadata and focused findings alongside the patch. Capture with existing edits
removed when the verifier requires clean stock bytes, and record that baseline.

PS4 CUSA builds and native PS5 PPSA builds of the same game are separate targets.
Their metadata, code locations and capture/tool compatibility must be established
independently.

For a PS2 Classic hosted by a PS4 emulator, also distinguish the native host image
from guest EE addresses. A PCSX2 address or extended-code type prefix is not a
native eboot offset. Decode partial writes, validate the entire original opcode,
and preserve the existing title config. Startup display initialization must be
patched before execution; matching changed RAM after JIT compilation does not
prove the compiled code uses it. The [Code Veronica case](../patches/CUSA07343/README.md)
records a filename-only native XML redirect that successfully loads an external
Sony Lua config. Its current-scene renderer/clock rates and widescreen profile
were then [validated separately](../patches/CUSA07343/sony-live-verification.json).
For code
outside the guest ELF, empty RAM alone is insufficient: inspect BSS, stack and heap
boundaries, reserve the allocation and initialize payload/state before entry
branches. Prefer the emulator's documented ELF-entry callback over a mid-game
instruction write that may leave already-compiled JIT code unchanged.

## 2. Establish the address model

Keep these coordinate systems explicit:

- **Runtime address:** the absolute address observed in a particular process.
- **Module-relative address:** an offset under the loader/patch manager's verified
  image-base convention. Do not assume every tool defines its base identically.
- **ELF virtual address:** an address interpreted against `p_vaddr` in the ELF's
  program headers.
- **Disk file offset:** the byte position in a particular file/container.

For a target address `A` expressed in the ELF's virtual-address convention, find a
file-backed `PT_LOAD` segment containing the complete edit. Its file offset is:

```text
file_offset = p_offset + (A - p_vaddr)
```

Require the edit to fit within `p_filesz` for a file edit; a range covered only by
`p_memsz` may be zero-initialized memory with no bytes to replace in the file. Check
that code edits target the appropriate executable mapping and whole instructions.

A flat capture can use file offset equal to module-relative offset if it was
explicitly constructed that way. A normal ELF does not necessarily do so. The
included RE2 helper deliberately accepts only its expected ELF memory-dump layout,
where the relevant executable segment has `p_offset == p_vaddr`. Do not remove that
check to make an unrelated container pass.

The XMLs in this repo use the patch manager's game-module addressing with their
specified `ImageBase` and `AppElf`. Preserve that convention when adding a build;
consult the [PS Patch System XML implementation/docs](https://github.com/illusionyy/ps-patch-system)
for the manager version actually used.

## 3. Find the behavior and preserve its state transitions

Use Capstone and any available symbols, strings or engine metadata to locate
relevant functions. Trace both the setting request and the code that confirms the
setting became active. Follow callers, cached values, transitions and platform
calls rather than changing a menu value alone.

For frame-rate work, distinguish:

- The display refresh rate the game requests.
- The refresh mode the platform actually accepts/activates.
- The interval at which the game presents new frames.
- The simulation/render timing and resource cost of the selected visual mode.

An output signal of 120 Hz does not establish 120 rendered fps. A request to turn
on ray tracing does not establish that its render path is executing.

### Worked example: the existing 40 fps patches

The RE2 and RE3 patches use the native ray-tracing path, request 120 Hz output and
select one new frame per three refreshes **after the game confirms HFR is active**:

```text
120 refreshes/second / 3 refreshes/frame = 40 frames/second
1 / 40 second = 25 ms/frame
```

The confirmation guard matters: using divisor three while output remains at 60 Hz
would target 20 fps instead. The patches also reapply the interval after a
successful native HFR transition; changing only the first interval request would
miss later transitions or leave a stale cached value.

Their settings are **Ray Tracing On / High Frame Rate Mode Off**, with both XML
entries selected. This deliberately differs from simply enabling both menu
switches. The cases retain the stock render scale. The calculation is a target;
slow CPU/GPU frames can still exceed 25 ms.

See the [RE2 case](../patches/PPSA04289/README.md) and
[RE3 case](../patches/PPSA03953/README.md) for exact versions and observed results.
This behavior is game-specific; the same divisor or flags cannot be assumed for
another engine or update.

### Reuse native Balanced timing independently of rendering quality

[CONTROL Resonant's exact-build case](../patches/PPSA34547/README.md) follows the
Quality VSync mode into an existing adaptive Balanced timing path while retaining
the Quality settings. Trace the timing selector, capability query, output request,
interval conversion and applied-state cache as one chain. A Pro-only graphics
preset can bundle timing, RT and ML upscaling; changing that whole preset is a
different experiment from reusing its pacing.

Test output-request failure as well as capability detection. In this case the
original fallback floor-halved a divisor of three to one when an HFR transition
failed. The candidate rounds it up to two, retaining a 30 FPS target on 60 Hz.
Instruction tests cover that branch; the console test confirmed the supported
120 Hz path and measured 39.60 engine frame tags/s in one gameplay sample.
The included read-only probes and sanitized evidence show how to reproduce the
state and cadence checks. Wider gameplay, unsupported-display behavior and RT
compatibility remain separate validation items.

### Verify requested graphics settings against actual render passes

The [archived CONTROL RT experiment](../patches/PPSA34547/RT-EXPERIMENT.md)
illustrates why a changed settings field is insufficient evidence. Low reflections
was applied, but the device capability and actual frame-pass flags remained off.
A separate RT-device startup edit preserved the ML-upscaler query in offline
checks, then crashed before the menu on the console. It was disabled and the
working timing-only XML restored. Normal export of that failed RT candidate is
blocked; its source and outcomes are retained as research.

Inspect device initialization, resource creation and pass flags alongside visual
output. Distinguish RT functionality from upscaler precision and hardware selection.
Mocked instruction tests can verify branches and state changes while leaving SDK,
shader and hardware compatibility entirely unproven. A crash without a current
fault record should remain an unknown cause, rather than being attributed to an
upscaler or precision format by assumption.

## 4. Build the candidate and offline checks

Preserve original bytes for every site. Assemble replacements with Clang/LLVM or
a deterministic generator, and disassemble the result to check instruction
boundaries, branch destinations, register/flag effects and displaced instructions.
Maintain the intended edit size, or explicitly design and verify any helper and
entry redirection.

Test the actual instructions with Unicorn when behavior has meaningful branches.
For a frame-pacing change, useful cases include confirmed/unconfirmed HFR, unchanged
versus changed interval, valid interval limits, transitions and fallback behavior.
Document external calls that were mocked and what remains untested. These are
suggested checks for new development; this documentation update does not add or
claim a new instruction-test suite for the existing 40 fps patches.

For any offline file writer:

1. Verify format, architecture, program-header layout and the complete original
   byte sequence at every site before writing anything.
2. Write a separate output, preserving the original input.
3. Refuse an existing destination and guard against partial output/input changes.
4. Check the output's size and format and compare the changed ranges with the
   declared patch manifest. Reject unexpected differences.
5. Record original/output hashes and whether it is an analysis copy or a supported
   deployment artifact.

The included RE2 verifier can be used without third-party Python packages:

```sh
python3 patches/PPSA04289/re2_rt40_offline.py /path/to/clean-memory-dump.elf
python3 patches/PPSA04289/re2_rt40_offline.py /path/to/clean-memory-dump.elf \
  --output /path/to/new-analysis-copy.elf
```

It checks all three original sites before writing a separate copy. `--hfr-only`
limits the operation to the 120 Hz request edit. It is not a general executable
patcher and does not accept arbitrary SELF layouts.

## 5. Produce and install the patch definition

Keep one game/build-specific folder containing the XML, exact versions, settings,
expected original bytes, patch generator/verifier when available, and validation
notes. Cross-check generated replacement bytes against the XML values.

Use PS Patch System's appropriate game/platform category. Save an existing XML
before replacing it, enable the intended entries, and relaunch the title as its
case instructions require. Do not apply a second cheat/patch system to the same
instruction ranges while validating a candidate; first establish which system
owns each edit and its restoration state.

Check the manager's reported entries and patch-line count. If byte readback is
available, independently confirm the intended sites. Manager counts establish
application status, not achieved fps, ray tracing or stability.

## 6. Verify real output and recovery

Use a repeatable scene and record game settings, hardware, display/VRR settings,
measurement method and active patch selections. Check the display's accepted
refresh mode separately from measured gameplay frame times. Observe the intended
rendering path and transitions such as scene loads and changes of display mode.

Report results separately:

| Evidence | Claim supported |
| --- | --- |
| Original-byte match | Candidate locations match the inspected baseline |
| Offline tests | Behavior in the executed synthetic cases |
| Patch counts / byte readback | Definition was applied or expected bytes are present |
| Display signal status | Accepted output refresh mode |
| Gameplay frame timing | Observed rendered cadence and slower frames |
| Visual/render-path checks | Evidence for the intended graphics mode |
| Relaunch/reload tests | Persistence/reapplication and transition behavior |

Disable the relevant XML entries and relaunch to revert the existing cases. Do
not assume trainer selection changes restore edited memory, or that removing an
XML automatically restores a separately modified executable file. Keep original
inputs and the patch manager's documented recovery process available.

## 7. Record enough to repeat the work

A case record should include title/build, tool versions, input hashes and origins,
address mapping, original/replacement bytes, code rationale, settings, install and
revert steps, offline checks, actual console observations and unresolved limits.
A later build starts with fresh capture and original-byte validation, not a
constant offset shift from the previous release.

This public repository stores patch definitions and reusable development tools.
Keep private host addresses, credentials, raw game images and detailed private
session records in separate local/private research storage.
