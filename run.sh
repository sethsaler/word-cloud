#!/usr/bin/env bash
# word-cloud local launcher.
#
#   Run from a clone:   ./run.sh
#   One-line install:   curl -fsSL https://raw.githubusercontent.com/sethsaler/word-cloud/main/run.sh | bash
#
# No GitHub account is required on either side: all files are fetched over
# HTTPS from raw.githubusercontent.com, which serves public repos without auth.
set -euo pipefail

REPO="sethsaler/word-cloud"
BRANCH="main"
RAW="https://raw.githubusercontent.com/${REPO}/${BRANCH}"
CACHE_DIR="${WORDCLOUD_CACHE:-${HOME}/.cache/word-cloud}"

err()  { printf '\033[31mword-cloud:\033[0m %s\n' "$*" >&2; exit 1; }
note() { printf '\033[36mword-cloud:\033[0m %s\n' "$*"; }

command -v node >/dev/null 2>&1 || err "Node.js is required but was not found.
Install it from https://nodejs.org (or via your package manager), then re-run this command."

# Use local files when run from a clone; otherwise download into the cache dir.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd)"
if [ -f "$SCRIPT_DIR/server.js" ] && [ -f "$SCRIPT_DIR/index.html" ]; then
  APP_DIR="$SCRIPT_DIR"
else
  APP_DIR="$CACHE_DIR"
  mkdir -p "$APP_DIR"
  note "Fetching the latest word-cloud…"
  for f in server.js index.html; do
    curl -fsSL "$RAW/$f" -o "$APP_DIR/$f" \
      || err "Could not download $f from $RAW/$f (check your internet connection)."
  done
fi

OUT="$(mktemp -t wordcloud.XXXXXX)"
trap 'kill "$NODE_PID" 2>/dev/null || true; rm -f "$OUT"' EXIT
: > "$OUT"

node "$APP_DIR/server.js" >"$OUT" 2>&1 &
NODE_PID=$!

URL=""
for _ in $(seq 1 100); do
  if ! kill -0 "$NODE_PID" 2>/dev/null; then
    cat "$OUT" >&2
    err "The server exited before it started. See the output above."
  fi
  URL="$(grep -o 'http://localhost:[0-9]\+' "$OUT" | head -n1 || true)"
  [ -n "$URL" ] && break
  sleep 0.1
done

[ -n "$URL" ] || err "The server did not report a URL in time."

note "Running at $URL"
note "Open it in your browser, or press Ctrl-C to stop."

if   command -v open      >/dev/null 2>&1; then open      "$URL" >/dev/null 2>&1 || true
elif command -v xdg-open  >/dev/null 2>&1; then xdg-open  "$URL" >/dev/null 2>&1 || true
fi

wait "$NODE_PID"
