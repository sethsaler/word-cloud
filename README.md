# Book Phrase Analyzer

A small, private web app for finding repeated 3–6 word phrases in a manuscript. It runs entirely on your Mac: files are read by the local app and never uploaded.

## Install (from the zip)

1. Unzip `book-phrase-analyzer.zip` (double-click it) — you'll get a `book-phrase-analyzer` folder.
2. Open **Terminal** (press ⌘+Space, type "Terminal", Enter).
3. Type `sh ` (with a trailing space), then drag the `install.sh` file from the folder onto the Terminal window, and press Enter.

The installer sets everything up and puts a double-clickable **Book Phrase Analyzer.command** on your Desktop. From then on, just double-click that to open the app in your browser.

Everything is local: your manuscript never leaves the Mac, and no internet connection is needed to analyze it.

## Run from a checkout

```sh
./run.sh
```

Use `python3 server.py --no-browser` for a server without opening a browser, or `--port 8756` to request a particular port. If that port is busy, the next available port is selected.

Supported formats are UTF-8/Latin-1 TXT and Markdown, DOCX (stdlib parser), PDF (optional `pdfminer.six`), and RTF (optional `striprtf`, with a basic fallback). To run the tests:

```sh
python3 -m unittest discover -s tests
```

All analysis is local and offline. Optional package installation is only for PDF/RTF support.
