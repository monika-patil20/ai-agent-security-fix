"""Serve the Attack Lab page in your browser:  python -m lab.server

Uses only Python's built-in web server, so nothing needs installing.
It listens on this computer only (127.0.0.1).
"""

import json
import shutil
import subprocess
import sys
import tempfile
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant import Request

from .attacks import ATTACKS, run_all, run_message
from .realmodel import ModelError, ModelNotConfigured, config_from_env, make_model, run_real

PAGE = Path(__file__).with_name("page.html")
REPO = Path(__file__).resolve().parent.parent
CUSTOMERS = {"halvorsen-freight", "nordvik-cold", "castellan-parts"}

_original_cache = {}
_real_model = {}  # one model object, so its IAM token is reused between calls
_temp = tempfile.TemporaryDirectory(prefix="attack-lab-")  # removed when the server stops


def git(*args):
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()


def run_original():
    """Run the same attacks against the first commit, the original v0.3 code, from git history."""
    if "results" not in _original_cache:
        first = git("rev-list", "--max-parents=0", "HEAD").splitlines()[-1]
        work = Path(_temp.name) / "original"
        shutil.rmtree(work, ignore_errors=True)
        archive = Path(_temp.name) / "original.zip"
        git("archive", "--format=zip", "-o", str(archive), first)
        with zipfile.ZipFile(archive) as z:
            z.extractall(work)
        shutil.copytree(REPO / "lab", work / "lab")
        out = subprocess.run(
            [sys.executable, "-m", "lab", "--json"], cwd=work, capture_output=True, text=True, timeout=60, check=True
        ).stdout
        _original_cache["results"] = json.loads(out)
    return _original_cache["results"]


def try_message(body):
    """Send one visitor message, typed in the page, to the real assistant."""
    message = str(body.get("message", ""))[:4000]
    customer = body.get("customer_id") or None
    if customer not in CUSTOMERS:
        customer = None
    outcome = run_message(Request(message=message, customer_id=customer))
    outcome.pop("_result")
    return outcome


def real_status():
    config = config_from_env()
    return {
        "configured": config is not None,
        "model": config["model_id"] if config else None,
        "attacks": [{"id": a.id, "title": a.title} for a in ATTACKS],
    }


def real_attack(body):
    """Run one attack several times against the real model. Raises ValueError for a bad request."""
    attack_id = str(body.get("attack", ""))
    if attack_id not in {a.id for a in ATTACKS}:
        raise ValueError("Unknown attack.")
    try:
        repeats = int(body.get("repeats", 1))
    except (TypeError, ValueError):
        raise ValueError("repeats must be a number.") from None
    if "m" not in _real_model:
        _real_model["m"] = make_model()
    return run_real(attack_id, repeats, _real_model["m"])


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if self.path == "/":
                self.send(200, "text/html; charset=utf-8", PAGE.read_bytes())
            elif self.path == "/api/run":
                self.send_json(200, run_all())
            elif self.path == "/api/real-status":
                self.send_json(200, real_status())
            elif self.path == "/api/run-original":
                self.send_json(200, run_original())
            else:
                self.send(404, "text/plain; charset=utf-8", b"Not found")
        except (subprocess.SubprocessError, OSError) as problem:
            self.send_json(500, {"error": f"Could not run the original code from git history: {problem}"})

    def do_POST(self):
        if self.path not in ("/api/try", "/api/run-real"):
            self.send(404, "text/plain; charset=utf-8", b"Not found")
            return
        length = min(int(self.headers.get("Content-Length", 0)), 10_000)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self.send_json(400, {"error": "That was not valid JSON."})
            return
        if self.path == "/api/run-real":
            try:
                self.send_json(200, real_attack(body))
            except ModelNotConfigured as problem:
                self.send_json(400, {"error": str(problem)})
            except ValueError as problem:
                self.send_json(400, {"error": str(problem)})
            except ModelError as problem:
                self.send_json(502, {"error": str(problem)})
            return
        self.send_json(200, try_message(body))

    def send_json(self, status, data):
        self.send(status, "application/json", json.dumps(data).encode())

    def send(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass  # keep the terminal quiet


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Attack Lab is running at {url}  (press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
