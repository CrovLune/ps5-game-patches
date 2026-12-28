# Independent Low RT reflections experiment

**FAILED AND ROLLED BACK — do not install this candidate.**

Target: **PPSA34547 01.300.300**, standard PS5. The first settings-only trial
loaded but left the actual RT passes disabled. The second trial forced isolated
native RT-device initialization and crashed before the main menu. The original
Quality-40 XML has been restored byte-for-byte and remains enabled. No working
standard-PS5 RT improvement is claimed.

## Findings and candidate

The active preset storage at module offset 0x056ADBC8 contains Quality (6),
Balanced (7) and Performance (8). Each has 28 ordinary settings and an additional
list of eight RT/PT settings. The additional entries are shared in this session;
reading their property types/values is more informative than changing the whole
preset. Reflection options read from the native metadata are Off=0, Low=1, High=2.

The [bounded metadata probe](rt_metadata_probe.c) reproduces the tree and
property reads. Compile it exactly like `read_probe.c`, alongside that source,
using a fresh `GAME_PID`; run its ELF with the same host transport. It limits
traversal to 16 nodes/depth eight and validates readable mappings before following
the bounded property arrays. Property vtables and RTTI names can then be resolved
against the original flat image. No runtime heap pointers belong in the repository.

The settings snapshot at 0x0194BF80 copies the 0xDC-byte configuration beginning
at live-settings+0x60. The RT reflection property getter at 0x01CDDF40 addresses
configuration+0x48, so the live field is settings+0xA8. The upscaler method is
configuration+0x68 (live settings+0xC8), a separate field. The initial RT fields
were zero. No setting has been changed by the metadata probes.

The configuration setter at 0x0194BC20 calls the sanitizer at 0x03A59010 after
copying the configuration. The sanitizer originally disables path tracing by
writing zero at configuration+0x60, then validates minimum render dimensions.
The candidate replaces its first seven bytes with a call plus two NOPs. A
12-byte helper in verified INT3 padding at 0x03A59092 preserves the path-tracing
zero, writes **1 only at configuration+0x48**, then returns to the original
sanitizer. Native dimension validation continues unchanged. The helper's flags
are overwritten by the original ECX test before use.

This requests Low reflections whenever this sanitizer runs, including settings
reapplication. It is not conditional on the menu's Quality selection. Other RT
fields, renderer preset, output/render resolution and upscaler method are
unchanged. It does not spoof the global enhanced-hardware flag. Requesting the
field is not proof that compatible RT shaders/resources execute on standard PS5.

Exact bytes and original function fingerprint: [manifest](rt-manifest.json).
Helper assembly: [rt_reflections.s](rt_reflections.s). No game capture or compiled
helper is distributed.

## First console trial and the second startup edit

The first trial loaded normally with Low=1, unchanged upscaler mode 3, hardware
flag zero and Quality timing `[1, 3, 360]`. The only changed sampled settings word
was reflection. Gameplay advanced 963 engine frame tags over 24.10411 seconds
(39.95170/s); the user saw no clear RT improvement. This is **not an RT performance
result**: a later bounded read found device+0x1C8=0, reflection-enable=0 and all 24
frame flags zero. [Sanitized first-trial evidence](rt-verification.json).

The frame setup at 0x03998010 calls 0x01DDA350, which returns device+0x1C8. If it
is zero, the frame's RT master flag is cleared before individual passes are set.
The device initializer at 0x01DD4430 sets that byte using the hardware getter at
0x01DD4466. It separately calls the same getter at 0x01DD448D to decide whether to
load PSML and initialize MFSR. The first gate also controls native RT setup and
startup resources; changing only the later read getter would skip those resources.

The second candidate changes **only the first call site** from its original five-byte
call to `mov al,1; nop; nop; nop`. This requests the existing RT initialization path
without changing the global hardware flag or the second ML query. The startup
option bit that disables RT is still honored. Eight original/modified startup
cases execute with mocked external calls: hardware flag zero/one and disable bit
clear/set. They confirm RT setup is requested as intended, while module/MFSR calls
still depend on the original hardware flag. They do not prove the RT SDK/shaders
are compatible with standard PS5; the subsequent clean console launch failed.

## Offline reproduction and archival status

```sh
CONTROL_IMAGE=/external/clean-control-main.bin .venv/bin/python -m unittest discover -s patches/PPSA34547 -v
python3 patches/PPSA34547/rt_reflections.py /external/clean-control-main.bin
```

The verifier checks the existing timing sites, sanitizer fingerprint, RT-device
initialization fingerprint and helper padding. Normal use does not export XML.
An explicit archival-only export option exists in the source; it labels the output
as a known failed candidate. The console retains only the original Quality-40
entry, not this experiment. Keep these results as research for a future compatible
RT backend investigation.

Actual original/modified instructions passed **192** configuration cases:
three starting reflection levels, eight width boundaries and eight height
boundaries. Full configuration output differs only in the reflection field;
path-tracing zero and native dimension validation remain intact. Callee-preserved
registers, RDI, return stack and bounded writes were checked. These offline tests
do not execute the graphics driver or shaders.

The enhanced [read-only probe](read_probe.c) reports both settings and actual
renderer gates. Its RT fields are ordered reflection, transparent, indirect
diffuse, ReSTIR, direct-light denoising, debris, path tracing and path-tracing
denoising. Device capability, master flag, reflection-enable and the frame flag
block must also be inspected. Requested Low=1 with all pass flags zero is not RT.
`nodxr` reads the command-line disable flag; zero is insufficient by itself.

## Startup trial failure and recovery

The second candidate was installed only while the game was closed. It retained
the separate ML query and global hardware flag in the executable. The user
reported a crash before the menu, and the service no longer detected a running
game. No failing instruction or driver error was captured, so the exact cause is
unknown. The existing crash-capture log predated this test and supplied no current
diagnostic. Passing mocked instruction tests did not establish compatibility of the
RT SDK initialization, startup resources or shaders with this hardware/build.

The experimental RT toggle was immediately disabled, then the original title XML
was restored atomically and read back exactly. Quality-40 remained enabled;
unrelated settings and cheats were untouched. Console-side backups of the working
and failed experimental title files were preserved outside the scanned patch
folder. The user then loaded normally again; fresh readback confirmed all three
original RT code/padding sites, all eight RT settings zero, original upscaler mode
3, hardware/device-RT flags zero, Quality VSync selection 2 and both Quality-40
patch sites, with zero read errors. The paused snapshot cached `[1, 1, 360]`;
post-recovery gameplay cadence was not resampled. [Sanitized outcomes](rt-verification.json).

Further work needs a compatible standard-console RT initialization/resource/shader
path, plus actual-pass and visual verification. Globally spoofing Pro or increasing
the requested reflection quality does not address the observed failure. A new
candidate would need fresh console validation; no RT performance or visual-quality
claim can be inferred from these trials.

## INT8, FP16 and QSSR

The user's precision concern is valid for upscaling. Sony describes QSSR as a
streamlined, separately tuned PS5 implementation, and Digital Foundry's technical
discussion reports FP16 for QSSR versus Pro's INT8 ML acceleration. That does not
establish this crash's cause: the trial retained the separate ML-query call site
and did not change the global hardware flag. There was no successful post-boot
capture for the second trial, so indirect dependencies remain unverified.

A compatible FP16 backend requires appropriate compiled kernels, model/runtime
support and integration; changing an integer setting cannot supply those pieces.
QSSR support would address reconstruction/image quality as a separate task. It
does not by itself establish compatible RT setup, resources, shaders or denoising
for this older exact build. No conversion or precision patch was attempted.

Sources:

- [Sony's QSSR announcement](https://blog.playstation.com/2026/10/01/ai-upscaling-is-coming-to-ps5/)
- [Digital Foundry's technical discussion transcript](https://pod.enacast.com/c/digital-foundry-direct-weekly/df-direct-special-playstation-qssr-ai-upscaling-for-standard-ps5-a-current-gen-gamechanger/transcript)

Remedy's [official Update 1.5 notes](https://store.steampowered.com/news/app/3669870/view/668383840418401746)
list QSSR support for PS5. The tested installation is build 01.300.300, and this
session did not update it or transplant the newer backend. Testing that official
implementation would require confirming the newer exact build, recapturing its
code and retargeting the 40 FPS patch; the offsets here must not be reused across
versions. This is a separate image-reconstruction investigation, not evidence
that RT will become available.
