# The system development libraries the two Tauri apps (ui/, rag-ui/) build against, for a
# host that lacks them and gives no admin rights to install them (a JRC VDI). Nothing else:
# the toolchains (cargo/rustup, node/npm), node_modules and target/ stay the host user's,
# reached through the home directory that tauri-box.sh mounts at the same path.
# Built by tauri-box.sh from stdin (no build context); `make ui` / `make rag-ui` use it
# when `pkg-config webkit2gtk-4.1` fails on the host.
#
# Same release as the JRC VDI (Ubuntu 24.04), so a host-installed toolchain runs unchanged.
FROM docker.io/library/ubuntu:24.04

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      build-essential pkg-config file curl wget ca-certificates git \
      libwebkit2gtk-4.1-dev libxdo-dev libssl-dev libayatana-appindicator3-dev librsvg2-dev \
      libgl1-mesa-dri fontconfig \
 && rm -rf /var/lib/apt/lists/*
