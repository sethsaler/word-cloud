#!/bin/sh
# Usage: curl -fsSL https://raw.githubusercontent.com/OWNER/REPO/main/install.sh | sh
set -eu

REPO_RAW_BASE="${REPO_RAW_BASE:-https://raw.githubusercontent.com/OWNER/REPO/main}"
APP_DIR="${HOME}/Library/Application Support/BookPhraseAnalyzer"
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" 2>/dev/null && pwd || true)"
FILES="analyzer.py server.py requirements.txt run.sh install.sh static/index.html static/app.js static/style.css"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is required. Install Apple's command-line tools with: xcode-select --install" >&2
  exit 1
fi
mkdir -p "$APP_DIR/static"
for file in $FILES; do
  target="$APP_DIR/$file"
  mkdir -p "$(dirname "$target")"
  if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/$file" ]; then
    cp "$SCRIPT_DIR/$file" "$target"
  else
    curl -fL "$REPO_RAW_BASE/$file" -o "$target"
  fi
done
python3 -m venv "$APP_DIR/.venv"
if ! "$APP_DIR/.venv/bin/python" -m pip install -r "$APP_DIR/requirements.txt"; then
  echo "Warning: optional PDF/RTF packages could not be installed; TXT, DOCX, and basic RTF still work." >&2
fi
LAUNCHER="$HOME/Desktop/Book Phrase Analyzer.command"
cat > "$LAUNCHER" <<EOF
#!/bin/sh
cd "$APP_DIR"
exec "$APP_DIR/.venv/bin/python" server.py
EOF
chmod +x "$LAUNCHER" "$APP_DIR/run.sh"
echo
echo "Book Phrase Analyzer is installed."
echo "Double-click '$LAUNCHER' to open it."
echo "Your manuscripts stay on this Mac; the app runs at http://127.0.0.1:8756."
