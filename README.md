# word-cloud

A small local web app: upload a text file (a book, an article, a transcript) and see its repeated phrases and word frequencies. The analysis runs entirely in your browser — the file never leaves your machine.

## Run it

```sh
curl -fsSL https://raw.githubusercontent.com/sethsaler/word-cloud/main/run.sh | bash
```

That's it. It downloads the app, starts a localhost server, and opens your browser to it. No GitHub account required.

### Requirements

- **Node.js** must be installed (`node` on your PATH). Get it from https://nodejs.org.
- macOS, Linux, or WSL. (On Windows, use WSL or run `node server.js` after cloning.)

### Run from a clone

```sh
git clone https://github.com/sethsaler/word-cloud.git
cd word-cloud
./run.sh
```

## How it works

- `server.js` — zero-dependency Node HTTP server (built-in `http` module) that serves the UI on an ephemeral localhost port.
- `index.html` — self-contained UI + analysis. File upload, drag-and-drop, word-cloud visualization, and repeated-phrase tables (2/3/4-word n-grams). All processing is client-side.
- `run.sh` — launcher. When piped from curl it fetches `server.js` and `index.html` from `raw.githubusercontent.com` (no auth needed for public repos) into `~/.cache/word-cloud`, then starts the server. When run from a clone it uses the local files directly.

## Privacy

Your uploaded text is processed only in your browser. It is not sent to the localhost server or anywhere else.
