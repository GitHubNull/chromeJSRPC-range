from __future__ import annotations

import argparse
import base64
import binascii
import threading
import urllib.parse
from typing import Any

from flask import Flask, jsonify, render_template, request, session

ACCOUNTS = {"demo": "range-pass"}
STRICT_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "connect-src 'self'; object-src 'none'; base-uri 'none'"
)

_state_lock = threading.Lock()
_login_attempts: list[dict[str, Any]] = []
_orders: list[dict[str, Any]] = []


def _js_encode_uri_component(text: str) -> str:
    return urllib.parse.quote(text, safe="-_.!~*'()")


def range_encode(data: str, key: str) -> str:
    text = _js_encode_uri_component(data) + "|" + _js_encode_uri_component(key)
    raw = bytes(ord(ch) ^ 0x5A for ch in text)
    return base64.b64encode(raw).decode("ascii")


def range_decode(cipher: str) -> tuple[str, str]:
    raw = base64.b64decode(cipher.encode("ascii"), validate=True)
    text = "".join(chr(byte ^ 0x5A) for byte in raw)
    encoded_data, sep, encoded_key = text.partition("|")
    if not sep:
        raise ValueError("missing key separator")
    return urllib.parse.unquote(encoded_data), urllib.parse.unquote(encoded_key)


def _error(status: int, code: str, message: str):
    return jsonify({"ok": False, "error": {"code": code, "message": message}}), status


def _json_object() -> dict[str, Any] | None:
    payload = request.get_json(silent=True)
    return payload if isinstance(payload, dict) else None


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = "chrome-jsrpc-range-session-secret"
    app.json.ensure_ascii = False

    @app.after_request
    def _headers(response):
        response.headers["Cache-Control"] = "no-store"
        if request.path == "/strict":
            response.headers["Content-Security-Policy"] = STRICT_CSP
        return response

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/login")
    def login_page():
        return render_template("login.html")

    @app.get("/checkout")
    def checkout_page():
        return render_template("checkout.html")

    @app.get("/strict")
    def strict_page():
        return render_template("strict.html")

    @app.get("/frame")
    def frame_page():
        return render_template("frame.html")

    @app.get("/frame-child")
    def frame_child_page():
        return render_template("frame-child.html")

    @app.get("/tabs-active")
    def tabs_active_page():
        return render_template("tabs.html")

    @app.get("/tabs-order")
    def tabs_order_page():
        return render_template("tabs.html")

    @app.get("/api/health")
    def api_health():
        return jsonify({"status": "ok", "service": "chromeJSRPC-range"})

    @app.get("/favicon.ico")
    def favicon():
        return "", 204

    @app.post("/api/login")
    def api_login():
        payload = _json_object()
        if payload is None:
            return _error(400, "BAD_REQUEST", "JSON body required")
        username = payload.get("username")
        cipher = payload.get("cipher")
        if (
            not isinstance(username, str)
            or not username
            or not isinstance(cipher, str)
            or not cipher
        ):
            return _error(400, "BAD_REQUEST", "username and cipher are required")
        ok = False
        try:
            password, key = range_decode(cipher)
            ok = key == username and ACCOUNTS.get(username) == password
        except (binascii.Error, ValueError, UnicodeError):
            ok = False
        with _state_lock:
            _login_attempts.append({"username": username, "ok": ok})
        if not ok:
            return _error(401, "BAD_CREDENTIALS", "invalid username or password")
        session["user"] = username
        return jsonify({"ok": True, "user": username})

    @app.post("/api/logout")
    def api_logout():
        session.pop("user", None)
        return jsonify({"ok": True})

    @app.get("/api/me")
    def api_me():
        return jsonify({"ok": True, "user": session.get("user")})

    @app.post("/api/orders")
    def api_create_order():
        payload = _json_object()
        if payload is None:
            return _error(400, "BAD_REQUEST", "JSON body required")
        order_id = payload.get("orderId")
        amount = payload.get("amount")
        signature = payload.get("signature")
        if not isinstance(order_id, str) or not order_id:
            return _error(400, "BAD_REQUEST", "orderId must be a non-empty string")
        if isinstance(amount, bool) or not isinstance(amount, (int, str)):
            return _error(400, "BAD_REQUEST", "amount must be an integer or string")
        if not isinstance(signature, str) or not signature:
            return _error(400, "BAD_REQUEST", "signature must be a non-empty string")
        expected = "sig:" + range_encode(f"{order_id}:{amount}", "order")
        if signature != expected:
            return _error(400, "BAD_SIGNATURE", "order signature mismatch")
        record = {"orderId": order_id, "amount": amount, "signature": signature}
        with _state_lock:
            _orders.append(record)
        return jsonify({"ok": True, "orderId": order_id, "signature": signature})

    @app.get("/api/orders")
    def api_list_orders():
        with _state_lock:
            orders = [dict(item) for item in _orders]
        return jsonify({"ok": True, "orders": orders})

    @app.get("/api/records")
    def api_records():
        with _state_lock:
            logins = [dict(item) for item in _login_attempts]
            orders = [dict(item) for item in _orders]
        return jsonify({"ok": True, "logins": logins, "orders": orders})

    @app.post("/api/reset")
    def api_reset():
        with _state_lock:
            _login_attempts.clear()
            _orders.clear()
        session.clear()
        return jsonify({"ok": True})

    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="chromeJSRPC test target range (Flask)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8787)
    args = parser.parse_args()
    app = create_app()
    print(f"range server listening on http://{args.host}:{args.port}", flush=True)
    app.run(host=args.host, port=args.port, debug=False, use_reloader=False, threaded=True)


if __name__ == "__main__":
    main()
