# word-cloud

A small local web app: upload a text file (a book, an article, a transcript) and see its repeated phrases and word frequencies. The analysis runs entirely on your machine — the file never leaves it.

There are two implementations. Most people want **Option A**.

## Option A — zero-dependency, curl-installable (Node.js)

The whole UI and analysis run in your browser. No Python, no virtualenv, no dependencies to install. Works on macOS, Linux, and WSL.

### Run it (no GitHub account required)

```sh
curl -fsSL https://raw.githubusercontent.com/sethsaler/word-cloud/main/run.sh | bash
```

That downloads the app, starts a localhost server, and opens your browser. Requirements: **Node.js** (`node` on your PATH — get it from https://nodejs.org).

### Run from a clone

```sh
git clone https://github.com/sethsaler/word-cloud.git
cd word-cloud
./run.sh
```

Files: `server.js` (zero-dependency Node HTTP server), `index.html` (self-contained UI + in-browser analysis: word frequencies, word-cloud visualization, and repeated 2/3/4-word phrase tables).

## Option B — Python version with PDF/DOCX/RTF support

A server-side analyzer that handles plain text plus PDF, DOCX, and RTF files, and reports each phrase's occurrences with location and surrounding context. Useful when you need richer file-format support or occurrence locations.

### Install

```sh
curl -fsSL https://raw.githubusercontent.com/sethsaler/word-cloud/main/install.sh | sh
```

Requirements: **Python 3** (`python3` on your PATH). The installer creates a virtualenv and installs `pdfminer.six` and `striprtf` for PDF/RTF support (TXT and DOCX work without them).

### Run from a clone

```sh
git clone https://github.com/sethsaler/word-cloud.git
cd word-cloud
```

Then either:

- **Option A:** `./run.sh` (Node launcher)
- **Option B:** `python3 server.py` (Python server)

Files: `server.py` + `analyzer.py` (analysis server), `static/` (UI), `install.sh` (Python installer), `requirements.txt`, `tests/`.

## Privacy

Both versions run locally. In Option A the uploaded text is processed only in your browser and is not sent to the server. In Option B the text is processed by the local Python server but never leaves your machine.
