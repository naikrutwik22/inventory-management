"""Run the real CSV explorer without MongoDB or Python package installation.

python3 preview_analytics.py   -> http://127.0.0.1:5500/?view=analytics
Only analytics endpoints are served; other project features use the normal API.
"""
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from favorita_explorer import explorer


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(Path(__file__).parent.parent / "frontend"), **kwargs)

    def do_GET(self):
        url = urlparse(self.path)
        if not url.path.startswith("/analytics/"):
            return super().do_GET()
        try:
            params = parse_qs(url.query)
            if url.path == "/analytics/filters":
                data = explorer.metadata()
            elif url.path == "/analytics/explore":
                data = explorer.dashboard(params)
            elif url.path == "/analytics/export.csv":
                explorer.normalize(params)
                self.send_response(200)
                self.send_header("Content-Type", "text/csv; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="favorita-filtered.csv"')
                self.end_headers()
                for chunk in explorer.export_csv(params):
                    self.wfile.write(chunk.encode())
                return
            else:
                self.send_error(404)
                return
            self.send_json(data)
        except (ValueError, FileNotFoundError) as exc:
            self.send_json({"detail": str(exc)}, 422)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            import traceback
            traceback.print_exc()
            self.send_json({"detail": "The dataset could not be queried. Check the server log."}, 500)

    def send_json(self, data, status=200):
        body = json.dumps(data, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print("Preparing real Favorita data…", flush=True)
    explorer.prepare()
    print("Analytics ready: http://127.0.0.1:5500/?view=analytics&preview=1", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 5500), Handler).serve_forever()
