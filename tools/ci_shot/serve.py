#!/usr/bin/env python3
"""Static server with gzip Content-Encoding for Unity WebGL builds (CI QA).
Usage: serve.py [port] [root]
"""
import http.server
import os
import sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
ROOT = sys.argv[2] if len(sys.argv) > 2 else "webgl_build"


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def end_headers(self):
        if self.path.split("?")[0].endswith(".gz"):
            self.send_header("Content-Encoding", "gzip")
            self.send_header(
                "Content-Type",
                "application/javascript" if ".js" in self.path else "application/octet-stream",
            )
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("serving %s on :%d" % (os.path.abspath(ROOT), PORT), flush=True)
    http.server.ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
