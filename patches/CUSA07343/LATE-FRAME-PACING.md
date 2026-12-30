# Dialogue timing regression: late-frame pacing

Target: CUSA07343 01.00 / SLES-50306, pinned CVX60 v2.0 PAL release.
Reported 2026-12-30: in-engine dialogue scenes sped up, skipped ahead and cut off
speech. This was not a report about pre-rendered FMVs. The earlier saved-room
measurement had no late frames and did not exercise this branch.

## Root cause and evidence

The installed CVX60 payload matched all 3,605 upstream entry/payload words. The
scene sampler tracked the renderer's `S.tick` at guest 0x01E7B840, its existing
late/extra counters, task/state flags and camera event flag. During a user-replayed
dialogue, one 2.3904-second late-only stretch advanced logic at **55.64 ticks/s**,
with no extra interpolation frames. Intended logic cadence is 30 ticks/s.

`cvx_frame` tests `Ps2_vcount >= 1`. Its late path increments the late counter and
tail-jumps to the custom `swap(1)`. That custom swap accepts **one** elapsed
vblank and resets the count. A tick which just missed the first refresh can
therefore start the next logic update after one refresh rather than two. Normal
on-time interpolation consumes two one-refresh swaps and keeps 30 Hz logic;
the old quiet-room test covered that successful path only.

The local correction replaces one payload word at **0x01E7B594**:

| Original | Replacement | Effect |
| --- | --- | --- |
| `0879EBDE` | `080BA27C` | Tail-jump to native `Ps2SwapDBuff` at 0x002E89F0 instead of custom swap at 0x01E7AF78 |

The original stack-restoring delay slot `27BD0020` stays intact. The game already
read input before the late branch; using the native buffer-swap function avoids
an additional pad read through `PS2_jikken`. Its original two-vblank wait and
one-per-tick EOR/Vsync callback path are retained. The normal interpolated path,
heap reservation, widescreen, low blur, PAL clocks and other code remain unchanged.

[Exact fix and native-word guards](cvx60-pacing-fix.json). This is a local Sony
integration revision, not a new upstream CVX60 release. The upstream build marker
remains 0x99F69A2B; read **0x080BA27C at 0x01E7B594** to identify the correction.

## Reproduction and tests

Use the existing pinned release hash and owned game input with the
[standard builder](README.md#build-and-verification). `sony_cvx60.py` applies the
correction by default for `--renderer cvx60`; base30 does not load the payload.
The builder checks the native function prologue/two-refresh wait and the original
payload jump/delay slot before generating any output.

The new regression test executes the actual wait-loop instructions selected by
the emitted late jump under Unicorn MIPS64. With one refresh elapsed the original
payload fails (`1 != 2`); the fixed output waits for the second. Other cases verify
that normal custom swaps still consume one refresh and that two or more elapsed
refreshes incur no unnecessary extra wait. Hardware vblanks are simulated;
graphics, audio, DMA and the full R5900 128-bit ABI are not emulated by these focused
tests. Real scene/audio checks are separate. A native-wait mismatch also refuses
profile generation. Repository tests: 17 passed, six unrelated external-input
tests skipped. Generated Lua passed `luac -p`.

The original clean RAM input was no longer cached locally. For this reproduction,
a new zero-error 32 MiB read-only guest capture was made, and an external copy was
normalized only at known installed entry/heap/aspect sites and CVX60's explicitly
reserved allocation. All release words matched before normalization; all 59 base
originals matched afterwards. This was an **offline builder input**, not a new
unpatched boot capture. No normalization was written to the running game. Raw
captures, scripts containing the release payload and compiled helpers stay outside
Git.

## Deployment and rollback

The corrected Lua and unchanged CLI were staged in a separate immutable directory:
`/data/cvx-graphics/quality-pacing1/`. Every file was exclusively created and read
back. The previous selector was saved as `previous-cvx.cfg` in that directory;
the older `/data/cvx-graphics/quality/` profile was preserved. While the game was
closed, `/data/cvx.cfg` was atomically switched to the new path and verified.
No live JIT/guest-code edits, package changes or save edits were made.

Boot readback confirms the corrected word, unchanged base signatures, CVX60 build,
widescreen values and zero read errors. In the repeated dialogue, **1,585 logic
ticks over 52.98164 seconds** measured **29.91603 ticks/s**. A 4.80563-second
late-only stretch measured 29.75676 ticks/s, with no interpolation frames during
that stretch. The user confirmed **normal speed and speech staying in sync**.
[Sanitized measurement and confirmation](pacing-fix-verification.json).

These are internal logic/counter rates, not distinct HDMI frames or a guarantee
for every cutscene. The normal interpolation path is unchanged and retains its
one-refresh swaps in the instruction tests; ordinary gameplay was not separately
resampled after this dialogue test.

Existing installations must regenerate their Lua from the updated builder and
select that new immutable profile; copying the unchanged filename-loader XML
alone does not update the payload. A generator command is:

```sh
python3 patches/CUSA07343/sony_cvx60.py /external/verified-pal-ram.bin /external/SLES-50306_6EA9DDA9.pnach --output /external/new-quality-pacing1
```

Keep the original CLI alongside the generated Lua, then follow
[boot deployment](SONY-BOOT.md#reuse-and-profile-selection). The old `quality`
directory was deliberately left intact for comparison/rollback.

To revert, restore the saved selector atomically while the game is closed and
relaunch. This returns to the previous profile, which has the reported timing bug.
For stock behavior, use the [filename-loader rollback](SONY-BOOT.md#rollback).
Do not delete the selector while its filename XML remains enabled.

## References

- [Pinned upstream source](https://github.com/NobodyCatchMe-AZ92/CVX60---60fps-Patch-for-Resident-Evil-CODE-Veronica-PS2-and-GC/blob/0db54e57aa7ff50bfda122f5a1a4d91f347e13e2/ps2/cvx60_ps2.c): `cvx_frame`, `swap`, `door_frame`.
- [CVX60 v2.0 release](https://github.com/NobodyCatchMe-AZ92/CVX60---60fps-Patch-for-Resident-Evil-CODE-Veronica-PS2-and-GC/releases/tag/v2.0).
- [Community PS2 decompilation](https://github.com/AshfordFamily/recvx-decomp): `Ps2SwapDBuff`, `PS2_jikken`, `bhControlVSync`.
