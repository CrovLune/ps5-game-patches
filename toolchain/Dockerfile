# Build a replacement SDK environment from a selected upstream SDK release archive.
# This recipe does not claim to reproduce the historical recovery image bit-for-bit.
FROM ubuntu:24.04
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    bash ca-certificates clang-18 lld-18 llvm-18 make unzip \
    && rm -rf /var/lib/apt/lists/*
ARG SDK_SHA256
COPY ps5-payload-sdk.zip /tmp/ps5-payload-sdk.zip
RUN test -n "$SDK_SHA256" \
    && printf '%s  /tmp/ps5-payload-sdk.zip\n' "$SDK_SHA256" | sha256sum -c - \
    && unzip -q /tmp/ps5-payload-sdk.zip -d /opt \
    && test -x /opt/ps5-payload-sdk/bin/prospero-clang \
    && rm /tmp/ps5-payload-sdk.zip
ENV PS5_PAYLOAD_SDK=/opt/ps5-payload-sdk
ENV PATH=/opt/ps5-payload-sdk/bin:$PATH
WORKDIR /work
ENTRYPOINT ["/bin/bash"]
