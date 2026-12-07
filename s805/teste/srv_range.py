"""Servidor HTTP de teste com Range (206), para o Kodi poder fazer seek/retomar.
Uso: python3 -I srv_range.py DIR HOST PORTA"""
import os, re, sys, shutil
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial

class H(SimpleHTTPRequestHandler):
    def send_head(self):
        path = self.translate_path(self.path)
        rng = self.headers.get("Range")
        if os.path.isdir(path) or not rng or not os.path.isfile(path):
            return super().send_head()
        m = re.match(r"bytes=(\d*)-(\d*)", rng)
        size = os.path.getsize(path)
        if not m:
            return super().send_head()
        a, b = m.group(1), m.group(2)
        if a == "":
            start, end = max(0, size - int(b)), size - 1
        else:
            start, end = int(a), (int(b) if b else size - 1)
        end = min(end, size - 1)
        if start >= size:
            self.send_error(416); return None
        f = open(path, "rb"); f.seek(start)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        self._left = end - start + 1
        return f
    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        super().end_headers()
    def copyfile(self, src, dst):
        left = getattr(self, "_left", None)
        if left is None:
            return shutil.copyfileobj(src, dst)
        try:
            while left > 0:
                buf = src.read(min(1 << 16, left))
                if not buf: break
                dst.write(buf); left -= len(buf)
        except (BrokenPipeError, ConnectionResetError):
            pass

d, host, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
ThreadingHTTPServer((host, port), partial(H, directory=d)).serve_forever()
