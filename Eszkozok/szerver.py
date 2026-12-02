#!/usr/bin/env python3
"""Egyszerű statikus kiszolgáló a Unity WebGL-buildhez.

Használat:  python3 szerver.py [port] [mappa]      (alapértelmezés: 8080, ../WebGL)
A Unity gzip-tömörített fájljaihoz (.gz / .unityweb) beállítja a
Content-Encoding fejlécet, a .wasm-hoz a helyes MIME-típust.
"""
import http.server
import os
import sys
from functools import partial

HERE = os.path.dirname(os.path.abspath(__file__))


class UnityHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".wasm": "application/wasm", ".js": "application/javascript",
                      ".data": "application/octet-stream", ".json": "application/json"}

    def guess_type(self, path):
        base = path
        for ext in (".gz", ".br", ".unityweb"):
            if base.endswith(ext):
                base = base[: -len(ext)]
        return super().guess_type(base)

    def end_headers(self):
        p = self.path.split("?")[0]
        if p.endswith(".gz") or p.endswith(".unityweb"):
            self.send_header("Content-Encoding", "gzip")
        elif p.endswith(".br"):
            self.send_header("Content-Encoding", "br")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, fmt, *args):
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    root = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "WebGL")
    handler = partial(UnityHandler, directory=os.path.abspath(root))
    httpd = http.server.ThreadingHTTPServer(("0.0.0.0", port), handler)
    print(f"Csillagrév: http://localhost:{port}/  ({os.path.abspath(root)})")
    httpd.serve_forever()


if __name__ == "__main__":
    main()
