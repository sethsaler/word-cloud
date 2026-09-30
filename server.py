#!/usr/bin/env python3
"""Local-only web server for Book Phrase Analyzer."""

import argparse
import json
import mimetypes
import os
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser

from analyzer import WORD_RE, analyze, extract_text

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
MAX_RESULTS = 2000
MAX_BODY = 128 * 1024 * 1024
DEFAULT_NS = [3, 4, 5, 6]


def _clean_ns(raw):
    """Keep requested n-gram sizes sane: integers 1-12, at most 8 distinct."""
    if not isinstance(raw, (list, tuple)):
        return list(DEFAULT_NS)
    values = set()
    for item in raw:
        try:
            n = int(item)
        except (TypeError, ValueError):
            continue
        if 1 <= n <= 12:
            values.add(n)
    return sorted(values)[:8]


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type="text/html; charset=utf-8"):
        payload = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/":
            path = STATIC / "index.html"
        elif self.path.startswith("/static/"):
            path = (STATIC / self.path[len("/static/"):]).resolve()
            if STATIC not in path.parents:
                self._send(404, "Not found")
                return
        else:
            self._send(404, "Not found")
            return
        if not path.is_file():
            self._send(404, "Not found")
            return
        self._send(200, path.read_bytes(), mimetypes.guess_type(str(path))[0] or "application/octet-stream")

    def do_POST(self):
        if self.path != "/analyze":
            self._send(404, "Not found")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length > MAX_BODY:
            self._send(413, json.dumps({"error": "Upload too large (128 MB max)."}), "application/json; charset=utf-8")
            return
        try:
            body = self.rfile.read(length)
            content_type = self.headers.get("Content-Type", "")
            if content_type.startswith("multipart/form-data"):
                text, filename, options = self._multipart(body, content_type)
            else:
                payload = json.loads(body.decode("utf-8"))
                text = str(payload.get("text", ""))
                filename = "pasted.txt"
                options = payload
            ns = _clean_ns(options.get("ns", DEFAULT_NS))
            min_count = max(1, int(options.get("min_count", 2)))
            phrases = analyze(
                text,
                ns=ns,
                min_count=min_count,
                ignore_all_stopword_phrases=bool(options.get("ignore_stopwords", False)),
                collapse_subphrases=bool(options.get("collapse_subphrases", False)),
            )
            response = {
                "word_count": len(WORD_RE.findall(text)),
                "phrases": [item.to_dict() for item in phrases[:MAX_RESULTS]],
                "truncated": len(phrases) > MAX_RESULTS,
                "filename": filename,
            }
            self._send(200, json.dumps(response), "application/json; charset=utf-8")
        except Exception as exc:
            self._send(400, json.dumps({"error": str(exc)}), "application/json; charset=utf-8")

    @staticmethod
    def _multipart(body, content_type):
        header = ("Content-Type: " + content_type + "\r\n\r\n").encode("utf-8")
        message = BytesParser(policy=policy.default).parsebytes(header + body)
        text = ""
        filename = "manuscript.txt"
        options = {}
        for part in message.iter_parts():
            disposition = part.get("Content-Disposition", "")
            field = part.get_param("name", header="content-disposition")
            part_filename = part.get_filename()
            data = part.get_payload(decode=True) or b""
            if field == "file" or part_filename:
                filename = part_filename or filename
                text = extract_text(data, filename)
            elif field:
                value = data.decode(part.get_content_charset() or "utf-8", errors="replace")
                if field == "ns":
                    try:
                        options[field] = json.loads(value)
                    except json.JSONDecodeError:
                        options[field] = [int(item) for item in value.split(",") if item.strip()]
                elif field in {"min_count"}:
                    options[field] = int(value)
                elif field in {"ignore_stopwords", "collapse_subphrases"}:
                    options[field] = value.lower() in {"1", "true", "yes", "on"}
        if not text:
            raise ValueError("Please choose a manuscript file or paste some text.")
        return text, filename, options


def main():
    parser = argparse.ArgumentParser(description="Run Book Phrase Analyzer locally.")
    parser.add_argument("--port", type=int, default=8756)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    port = args.port
    while True:
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            port += 1
    url = "http://127.0.0.1:%d/" % port
    print("Book Phrase Analyzer: %s" % url, flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
