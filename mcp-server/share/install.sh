#!/usr/bin/env bash
# Set up the Nómos legislation search for Claude Code and OpenCode (Linux, macOS).
#
#   ./install.sh               both assistants, whichever are installed
#   ./install.sh claude        Claude Code only
#   ./install.sh opencode      OpenCode only
#   ./install.sh --uninstall   remove what this script set up
#
# It copies the server into your home folder, asks once for the connection
# string the Nómos team sent you, tests the connection, and registers the
# server in each assistant for all your projects. The connection string is kept
# in one file only you can read; no assistant's configuration holds it.
# Run the script again to change the connection string or to install a newer
# version of the server.
set -euo pipefail

NAME=nomos-legislation
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
DIR=${XDG_DATA_HOME:-$HOME/.local/share}/nomos-legislation-mcp
SERVER=$DIR/nomos_legislation_mcp.py
URL_FILE=$DIR/database-url
UV_DOCS=https://docs.astral.sh/uv/getting-started/installation/

say() { printf '%s\n' "$*"; }
fail() {
    printf 'Error: %s\n' "$*" >&2
    exit 1
}

clients="" uninstall=0
for arg in "$@"; do
    case $arg in
        claude | opencode) clients="$clients $arg" ;;
        --uninstall) uninstall=1 ;;
        -h | --help)
            sed -n '2,14p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
            exit 0
            ;;
        *) fail "unknown argument '$arg' (see --help)" ;;
    esac
done
[ -n "$clients" ] || clients=" claude opencode"
wanted() { case "$clients " in *" $1 "*) return 0 ;; *) return 1 ;; esac }
has() { command -v "$1" >/dev/null 2>&1; }

if [ "$uninstall" = 1 ]; then
    if has claude && claude mcp remove "$NAME" --scope user >/dev/null 2>&1; then
        say "Claude Code: removed."
    fi
    rm -f "$SERVER" "$URL_FILE"
    rmdir "$DIR" 2>/dev/null || true
    say "Removed the server and the stored connection string from $DIR."
    if has opencode; then
        say "OpenCode has no command to remove a server: delete the \"$NAME\" entry from its"
        say "opencode.json by hand ('opencode debug paths' shows the config folder)."
    fi
    exit 0
fi

# --- uv, by its full path: an assistant started from the desktop may not have your shell's PATH
find_uv() {
    if has uv; then
        command -v uv
        return
    fi
    local candidate
    for candidate in "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv" /opt/homebrew/bin/uv /usr/local/bin/uv; do
        if [ -x "$candidate" ]; then
            printf '%s\n' "$candidate"
            return
        fi
    done
    return 1
}
UV=$(find_uv) || fail "uv is not installed. Install it ($UV_DOCS), open a new terminal and run this script again."

# --- the server
[ -f "$HERE/nomos_legislation_mcp.py" ] || fail "nomos_legislation_mcp.py must be in the same folder as this script."
mkdir -p "$DIR"
chmod 700 "$DIR"
[ "$HERE/nomos_legislation_mcp.py" -ef "$SERVER" ] || cp "$HERE/nomos_legislation_mcp.py" "$SERVER"

# --- the connection string: NOMOS_DATABASE_URL if set, else asked for, else the one already stored
url=${NOMOS_DATABASE_URL:-}
if [ -z "$url" ] && [ -t 0 ]; then
    if [ -s "$URL_FILE" ]; then
        prompt="Connection string (press Enter to keep the one already stored): "
    else
        prompt="Connection string from the Nómos team (postgresql://...; it is not shown as you paste it): "
    fi
    read -r -s -p "$prompt" url
    echo
fi
url=${url//[[:space:]]/}
if [ -n "$url" ]; then
    case $url in
        postgresql://* | postgres://*) ;;
        *) fail "that is not a connection string: it must start with postgresql://" ;;
    esac
    (
        umask 077
        printf '%s\n' "$url" >"$URL_FILE"
    )
    chmod 600 "$URL_FILE"
elif [ ! -s "$URL_FILE" ]; then
    fail "no connection string given. Run this script in a terminal, or set NOMOS_DATABASE_URL first."
fi
unset url

# --- test it the way the assistants will run it
say "Testing the connection (the first run downloads a few small Python packages)..."
check=0
env -u NOMOS_DATABASE_URL "$UV" run "$SERVER" --check || check=$?

# --- register, for all projects
if wanted claude; then
    if ! has claude; then
        say "Claude Code: not found on this machine, skipped."
    else
        claude mcp remove "$NAME" --scope user >/dev/null 2>&1 || true
        if claude mcp add --scope user "$NAME" -- "$UV" run "$SERVER" >/dev/null; then
            say "Claude Code: registered. It appears under /mcp in your next session."
        else
            say "Claude Code: could not register the server (see the message above)."
        fi
    fi
fi
if wanted opencode; then
    if ! has opencode; then
        say "OpenCode: not found on this machine, skipped."
    elif opencode mcp add --help 2>&1 | grep -q -e '--global'; then
        if opencode mcp add --global "$NAME" -- "$UV" run "$SERVER" </dev/null >/dev/null; then
            say "OpenCode: registered. Restart OpenCode to load it."
        else
            say "OpenCode: could not register the server (see the message above)."
        fi
    else
        say "OpenCode: this version cannot be set up by a script. Add this to the \"mcp\" section"
        say "of your global opencode.json (usually ~/.config/opencode/opencode.json):"
        say "  \"$NAME\": {\"type\": \"local\", \"command\": [\"$UV\", \"run\", \"$SERVER\"], \"enabled\": true}"
    fi
fi

if [ "$check" != 0 ]; then
    say ""
    say "The connection test failed (see the message above), so the assistants cannot search yet."
    say "Once the cause is fixed, run this script again."
    exit 2
fi
say ""
say "Done. Ask your assistant: \"Use the Nómos tools to tell me what the legislation corpus covers.\""
