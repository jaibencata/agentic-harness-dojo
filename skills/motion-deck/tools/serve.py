#!/usr/bin/env python3
"""Serve a deck folder on localhost with caching off, so a reload always shows the latest files.

  python3 serve.py <deck folder> [--port 8000]

Binds to 127.0.0.1 only. Stop it with Ctrl-C. Runs on Python 3.8 or later, standard library only.
"""
import argparse
import functools
import http.server
import sys


class NoStore(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
                      '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png', '.webp': 'image/webp'}

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, fmt, *args):
        if len(args) > 1 and str(args[1])[:1] in '45':  # print only failed requests
            sys.stderr.write(f'{self.address_string()} {fmt % args}\n')


class QuietServer(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        # A browser that drops a request mid-download is normal; print a traceback only for real errors.
        if not isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError)):
            super().handle_error(request, client_address)


def serve(folder, port):
    handler = functools.partial(NoStore, directory=folder)
    return QuietServer(('127.0.0.1', port), handler)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--port', type=int, default=8000)
    a = ap.parse_args()
    with serve(a.folder, a.port) as srv:
        print(f'serving {a.folder} at http://127.0.0.1:{a.port}/  (Ctrl-C stops it)', flush=True)
        srv.serve_forever()


if __name__ == '__main__':
    main()
