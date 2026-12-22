# Development tools and setup

These tools support analysis of game code and development of the XML patches in
this repository. Players installing existing XML patches do not need this host
analysis environment. See the [development workflow](DEVELOPMENT.md) for how the
tools fit together.

## Tool inventory

| Tool | Purpose | Availability |
| --- | --- | --- |
| Python 3.9+ | ELF inspection, patch verification, binary parsing and build helpers | [Python downloads](https://www.python.org/downloads/); the RE2 offline verifier uses only the standard library |
| Capstone 5.0.7 | x86-64 and MIPS disassembly; R5900 decoding needs additional checks | Pinned in `requirements-dev.txt`; [project](https://www.capstone-engine.org/) |
| Unicorn 2.1.4 | Execute original and modified instructions against synthetic objects | Pinned in `requirements-dev.txt`; [project](https://www.unicorn-engine.org/) |
| Python unittest | PAL base/Sony integration tests and Lua mock harness | Python standard library |
| pytest 8.4.2 | Offline behavioral tests when supplied by a case | Pinned in `requirements-dev.txt`; [docs](https://docs.pytest.org/) |
| Python `struct`, `hashlib`, `json`, `xml.etree`, `urllib`, `ftplib`, `socket` | Parse ELF/trainer data, record hashes and communicate with existing console services | Standard library |
| Clang / LLVM assembler | Assemble x86-64 replacement code and helpers | [LLVM releases](https://releases.llvm.org/); check the requested target support |
| LLD / LLVM objcopy | Link code at established addresses and extract instruction bytes | Included with LLVM toolchains |
| Docker Engine / compatible runtime | Run the SDK build environment | [Docker installation](https://docs.docker.com/engine/install/) |
| ps5-payload SDK / `prospero-clang` | Compile bounded game readers for the existing console environment | [Upstream SDK](https://github.com/ps5-payload-dev/sdk); see [toolchain setup](../toolchain/README.md) |
| CheatRunner | Identify the running build, inspect mappings and validate selected live changes | [Project](https://github.com/notmaj0r/CheatRunner); v0.18.1 was used in the shared cheat-research workflow |
| Existing payload loader | Run a reader for a verified game session when supported | Separately provisioned console service; record its implementation/version and compatibility |
| Existing FTP service | Transfer XML, original trainers and suitable analysis inputs | Separately provisioned console service; Python ftplib or an FTP client can use it |
| PS Patch System | Install/select/apply the game XML definitions | [Upstream documentation](https://github.com/illusionyy/ps-patch-system) |
| Frame-time measurement and display signal information | Establish achieved cadence and actual output refresh rate | Record the measurement method/device in each case; the TV's signal panel alone does not establish rendered fps |
| Git / GitHub CLI | Version patch definitions, tooling and documentation | [Git](https://git-scm.com/downloads), [GitHub CLI](https://cli.github.com/) |
| Gitleaks (optional) | Check proposed repository content for secrets | [Project](https://github.com/gitleaks/gitleaks) |
| Lua / luac | Syntax and mocked Sony boot-config callback checks | Lua 5.3-compatible syntax for the target; host interpreter/compiler separately installed |

## Host environment

From the repository root:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python tools/check_setup.py
```

The setup checker is read-only. Default checks require Git and the analysis Python
packages. Other host commands are reported as optional because they are needed
only for particular development stages. It does not install or start services.

The [Code Veronica tools](../patches/CUSA07343/README.md) check MIPS arithmetic,
readable guest ELF address mapping, generated Lua and mocked clock hooks. The
release audit does not execute the renderer; a separate MIPS64 test executes its
state initializer. The combined profile was then tested on the PS5. Neither the
builder nor audit tool deploys to a console. Follow the [complete PS2-on-PS5
recipe](PS2-ON-PS5.md) and [case template](PS2_CASE_TEMPLATE.md) for a new title.

`prospero-clang` and the target SDK are separate prerequisites; cloning this
repository installs neither. A previously used local Docker image was named
`cheatrunner-recovery-toolchain:local`, with Clang/LLD 18.1.3 and an SDK compiler at
`/opt/ps5-payload-sdk/bin/prospero-clang`. That is a local image name, not a public
registry download or a compatibility guarantee.

```sh
# Check that existing local SDK image:
.venv/bin/python tools/check_setup.py --toolchain
# Or check a deliberately selected replacement:
.venv/bin/python tools/check_setup.py --toolchain-image ps5-game-patches-sdk:local
```

The [toolchain recipe](../toolchain/README.md) explains how to build a replacement
from a chosen upstream SDK archive. It has not been built or console-tested as
part of this documentation update.

## Existing console interfaces

The shared analysis workflow used CheatRunner v0.18.1's `/api/state` and
`/api/dev/maps?pid=<CURRENT_PID>` interfaces, FTP for transfers, and an existing
loader for a bounded one-shot game-image reader. Availability depends on the
console environment. Use the actual configured host and ports rather than copying
a previous session's endpoints.

An optional read-only status check is:

```sh
.venv/bin/python tools/check_setup.py \
  --console-base-url http://PS5-IP:CHEATRUNNER-PORT
```

The checker reads only `/api/state`. It does not verify that a reader is compatible
or that PS Patch System can apply a particular patch.

A running title's PID, base and launch timestamp must be refreshed before any
session-specific reader is used. A PS4 game's capture or parser does not establish
compatibility with the native PS5 edition of the same game.

## Included game-specific tool

[RE2 offline verifier](../patches/PPSA04289/re2_rt40_offline.py): checks a clean,
little-endian x86-64 ELF memory dump of PPSA04289 01.000.003. Without `--output`, it
only verifies and prints the three edits. With `--output`, it creates a separate
analysis copy and refuses to replace an existing destination.

```sh
python3 patches/PPSA04289/re2_rt40_offline.py /path/to/clean-memory-dump.elf
python3 patches/PPSA04289/re2_rt40_offline.py /path/to/clean-memory-dump.elf \
  --output /path/to/new-analysis-copy.elf
```

This tool checks for memory-dump layout, including executable segments whose
`p_offset` equals `p_vaddr`. It is not a general SELF editor, and it does not output
an installable encrypted/signed executable. RE3 has an installable XML definition
in this repository, but no dedicated offline ELF-writing helper here.

## Sony PS2 Classics Lua workflow

[Code Veronica's builder](../patches/CUSA07343/sony_cvx60.py) uses Python 3.9+,
the pinned external CVX60 PAL release and an owned PAL RAM capture. Lua and `luac`
run callback mocks and syntax checks; Unicorn 2.1.4 executes MIPS arithmetic and
the release's MIPS64 state initializer. The host checks used Lua 5.5.1; the
installed Sony emulator identifies itself as Lua 5.3. Generated scripts use only
5.3-compatible syntax, but emulator API support still requires the boot probe.
Host Lua bytecode is never deployed: only source text is transferred.

FTP transfers the external config and per-title Lua/CLI files. PS Patch System's
filename-loader XML selects that config, and PS Patch System documents its own
sandbox `/data` mount. ShadowMount is not required when that mount works; its
package-file overlay was an abandoned approach in this case. The measured session
had both services running, so a PS Patch System-only startup remains an explicit
local verification step. CheatRunner supplies current title/build/launch identity
and optional gameplay cheats; it is not the graphics boot loader.
See [boot loading and rollback](../patches/CUSA07343/SONY-BOOT.md).
