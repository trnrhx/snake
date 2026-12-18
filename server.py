#!/usr/bin/env python3
"""Minimal persistent score store API backed by /storage/scores.json."""

from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
import threading

STORAGE_DIR = os.environ.get("STORAGE_DIR", "/storage")
SCORES_FILE = os.path.join(STORAGE_DIR, "scores.json")
HOST = os.environ.get("API_HOST", "127.0.0.1")
PORT = int(os.environ.get("API_PORT", "8080"))
MAX_ENTRIES = 10
MAX_BODY_BYTES = 4096

_lock = threading.Lock()


def _ensure_storage():
    os.makedirs(STORAGE_DIR, exist_ok=True)


def _read_scores():
    _ensure_storage()
    if not os.path.exists(SCORES_FILE):
        return {"highScore": 0, "leaderboard": []}
    try:
        with open(SCORES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        high_score = int(data.get("highScore", 0))
        leaderboard = data.get("leaderboard", [])
        if not isinstance(leaderboard, list):
            leaderboard = []
        return {"highScore": max(0, high_score), "leaderboard": leaderboard[:MAX_ENTRIES]}
    except (OSError, ValueError, TypeError):
        return {"highScore": 0, "leaderboard": []}


def _write_scores(data):
    _ensure_storage()
    tmp_path = f"{SCORES_FILE}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, SCORES_FILE)


def _sanitize_name(raw):
    text = str(raw or "PLAYER").strip().upper()
    text = re.sub(r"[^A-Z0-9 _-]", "", text)[:10].strip()
    return text or "PLAYER"


class ScoreHandler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.rstrip("/") == "/api/scores":
            with _lock:
                data = _read_scores()
            self._send_json(200, data)
            return
        self._send_json(404, {"error": "not found"})

    def do_POST(self):
        if self.path.rstrip("/") != "/api/scores":
            self._send_json(404, {"error": "not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "invalid content length"})
            return

        if length <= 0 or length > MAX_BODY_BYTES:
            self._send_json(400, {"error": "invalid request body size"})
            return

        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            self._send_json(400, {"error": "invalid json"})
            return

        if not isinstance(payload, dict):
            self._send_json(400, {"error": "expected json object"})
            return

        try:
            score = int(payload.get("score", -1))
        except (ValueError, TypeError):
            self._send_json(400, {"error": "invalid score"})
            return

        if score < 0 or score > 400:
            self._send_json(400, {"error": "score out of range"})
            return

        name = _sanitize_name(payload.get("name"))
        now = datetime.now(timezone.utc).isoformat()

        with _lock:
            data = _read_scores()
            leaderboard = data["leaderboard"]
            if score > 0:
                leaderboard.append({"name": name, "score": score, "date": now})
                leaderboard.sort(key=lambda item: (-int(item.get("score", 0)), str(item.get("date", ""))))
                leaderboard = leaderboard[:MAX_ENTRIES]
            data["highScore"] = max(data["highScore"], score)
            data["leaderboard"] = leaderboard
            _write_scores(data)

        self._send_json(200, data)

    def log_message(self, fmt, *args):
        # Keep container logs concise; nginx already logs requests.
        return


def main():
    _ensure_storage()
    server = ThreadingHTTPServer((HOST, PORT), ScoreHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
