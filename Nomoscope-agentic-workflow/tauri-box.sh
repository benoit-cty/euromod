#!/bin/sh
# Run one of the Tauri apps (`ui` or `rag-ui`) in `npm run tauri dev` inside a container
# that holds the WebKitGTK development libraries (tauri-dev.Dockerfile): for a host that
# lacks them and gives no admin rights to install them. `make ui` / `make rag-ui` call it
# when `pkg-config webkit2gtk-4.1` fails on the host.
#
# Only the -dev libraries come from the image. The home directory is mounted at the same
# path under the same uid, so cargo/rustup, node/npm, node_modules and target/ are the
# ones a host build would use. The window opens on the host's X11 display, the network is
# the host's (localhost means the same thing inside), and the database login is the
# repo-root .env's WORKFLOW_DATABASE_URL (the process environment wins), passed by name,
# never on a command line.
set -eu

app=${1:?usage: tauri-box.sh ui|rag-ui}
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/.." && pwd)
[ -d "$here/$app/src-tauri" ] || { echo "tauri-box.sh: no Tauri app '$app' in $here" >&2; exit 2; }
engine=${ENGINE:-$(command -v podman >/dev/null 2>&1 && echo podman || echo docker)}
image=${TAURI_IMAGE:-localhost/nomos-tauri-dev}

# Cached after the first build, so this is ~1 s when the Dockerfile has not changed.
echo "tauri-box: preparing the $image image (the first build takes a few minutes)" >&2
$engine build -q -t "$image" - < "$here/tauri-dev.Dockerfile" > /dev/null

if [ -z "${WORKFLOW_DATABASE_URL:-}" ] && [ -f "$root/.env" ]; then
  WORKFLOW_DATABASE_URL=$(sed -n 's/^WORKFLOW_DATABASE_URL=//p' "$root/.env" | tail -n1)
fi
set --
if [ -n "${WORKFLOW_DATABASE_URL:-}" ]; then export WORKFLOW_DATABASE_URL; set -- "$@" -e WORKFLOW_DATABASE_URL; fi

# The same uid inside, so files written to the mounted home stay the user's.
if [ "$engine" = podman ]; then set -- "$@" --userns=keep-id; else set -- "$@" --user "$(id -u):$(id -g)"; fi
case "$root/" in "$HOME"/*) ;; *) set -- "$@" -v "$root:$root" ;; esac

xauth=${XAUTHORITY:-$HOME/.Xauthority}
if [ -f "$xauth" ]; then set -- "$@" -e XAUTHORITY="$xauth" -v "$xauth:$xauth:ro"; fi
[ -d /usr/share/fonts ] && set -- "$@" -v /usr/share/fonts:/usr/share/fonts:ro
[ -t 0 ] && set -- "$@" -t

# Software rendering: a VDI's GL does not reach into the container, and WebKitGTK's
# DMA-BUF/compositing paths draw a blank window without it.
exec $engine run --rm -i --init --network host --security-opt label=disable \
  -e HOME -e USER -e PATH -e DISPLAY \
  -e LIBGL_ALWAYS_SOFTWARE=1 -e WEBKIT_DISABLE_DMABUF_RENDERER=1 \
  -e WEBKIT_DISABLE_COMPOSITING_MODE=1 -e NO_AT_BRIDGE=1 \
  -v "$HOME:$HOME" -v /tmp/.X11-unix:/tmp/.X11-unix \
  "$@" \
  -w "$here/$app" \
  "$image" sh -c '{ [ -d node_modules ] || npm install; } && exec npm run tauri dev'
