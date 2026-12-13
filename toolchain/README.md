# SDK build environment

Bounded readers used in the shared analysis workflow were compiled with the
[ps5-payload SDK](https://github.com/ps5-payload-dev/sdk) in a local Docker image.
This repository supplies a replacement build recipe, not SDK binaries or an image
hosted in a public registry.

## Use an existing environment

The previously used image name was `cheatrunner-recovery-toolchain:local`; its
compiler was `/opt/ps5-payload-sdk/bin/prospero-clang`, reporting Clang 18.1.3 with
`x86_64-sie-ps5` as its target. The SDK release version was not identified in that
installation. Record the image ID and compiler output when using your own copy.

```sh
docker image inspect cheatrunner-recovery-toolchain:local --format '{{.Id}}'
.venv/bin/python tools/check_setup.py --toolchain
```

An exact local environment can be exported using `docker image save` and restored
using `docker image load`. Keep archives outside Git, record their hashes and
retain applicable upstream licensing information.

## Build a replacement

Select a release from the [upstream SDK releases](https://github.com/ps5-payload-dev/sdk/releases).
Read its compatibility notes and record its version and archive hash. Place the
release's `ps5-payload-sdk.zip` beside `Dockerfile` temporarily; archives are ignored
by Git. From the repository root:

```sh
SDK_ARCHIVE_SHA256="$(shasum -a 256 toolchain/ps5-payload-sdk.zip | awk '{print $1}')"
docker build -t ps5-game-patches-sdk:local \
  --build-arg SDK_SHA256="$SDK_ARCHIVE_SHA256" toolchain
.venv/bin/python tools/check_setup.py --toolchain-image ps5-game-patches-sdk:local
```

The hash records the chosen archive; obtain that archive from the upstream release
and use any independently supplied upstream digest when available. The recipe uses
Ubuntu 24.04 and LLVM 18 packages. It does not reproduce the historical local image
bit-for-bit, and has not been built or console-tested in this update.

Reader source must be scoped to the intended game/session and validated for the
selected SDK and console. Compiling successfully does not establish runtime
compatibility. Never carry another game's PID, mappings or image base into a new
reader.

See the [tool inventory](../docs/TOOLS.md) and [development workflow](../docs/DEVELOPMENT.md).
