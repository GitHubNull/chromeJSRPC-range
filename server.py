from __future__ import annotations

import argparse
import base64
import binascii
import threading
import urllib.parse
from typing import Any

from flask import Flask, abort, jsonify, render_template, request, session

from levels import CHAPTERS, TOTAL_LEVELS, get_level

ACCOUNTS = {"demo": "range-pass"}
VAULT_ACCOUNTS = {"vault-user": "Vault#2026"}
RSA_KEY_BYTES = 256
RSA_N = int(
    "b4ed05eb53a4ff917207d1a441a6eb1bf9ebe7fd6f737d0a33b6131a0b3eaf6939bba2928345b613"
    "219d4db6a1268737e8c2e5951b713b2c406288f1faf9c7dad5b8a8791c9d8001448a636c52f72d"
    "68183556c0809496215848fb1ee5c24ddb2c1993492b96bd08638d4ace9c78cd6344e1a490dfcb"
    "d33fc5c6abc81fe51689e81ac811403994a14c900dc4c8d2c26cc38f15b3db5e387821775f767d"
    "f3909e7eeb35932f75dc59d8efe1036d94b1bfb9af2f608ecd6cb82f3218ad5e1bf3ac34025f0d"
    "10fadbd80291709155ec3f62907c38aa3d96df1209a4bd4e432fcfb197f926e984832ecae6ce09"
    "9533f8d6bc1baee27f51da32b8140315a2a17e31c7",
    16,
)
RSA_D = int(
    "0dcd2ef069570d852e2a5931ab2dc282f07e5b1a1825ba84cc0bb84aa4fa492debbb8686a000f207"
    "64e9b7adeb7e76e8d596add0c16127df13a245f414edccf317ee9830ca4ab17867496f402a2c0a33"
    "5b4abbad6a4c40ba411e80198bf4008b16ed74862bb9b9fdd3d4f41498171703dae8a3971c45fe28"
    "153c37351d9f14d2f09eae56f35c0ef9ffa3246f42116bd746fbd0fe50f0749c88574ca5c572fcaf"
    "b6e98fe5ebabbf5ffa8a2d0394bb92ced3759e4a03caa99f232966c624f9b8197759be2cd3336f10"
    "86c699f94e90c6fcd6e35022e43cc892f5132771b5dec85c6ebc520255cbfe6fc5806366611cb549"
    "9977398c7fb2a011e54e323b6c1d0971",
    16,
)
STRICT_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "connect-src 'self'; object-src 'none'; base-uri 'none'"
)

_state_lock = threading.Lock()
_login_attempts: list[dict[str, Any]] = []
_vault_attempts: list[dict[str, Any]] = []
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


def rsa_decrypt_password(cipher_hex: str) -> str:
    if not isinstance(cipher_hex, str) or len(cipher_hex) != RSA_KEY_BYTES * 2:
        raise ValueError("cipher must be a 512-character hex string")
    try:
        cipher = int(cipher_hex, 16)
    except ValueError as exc:
        raise ValueError("cipher must be hex") from exc
    block = pow(cipher, RSA_D, RSA_N).to_bytes(RSA_KEY_BYTES, "big")
    if block[0] != 0x00 or block[1] != 0x02:
        raise ValueError("invalid PKCS#1 v1.5 block")
    sep = block.find(b"\x00", 2)
    if sep < 10:
        raise ValueError("invalid PKCS#1 v1.5 padding")
    return block[sep + 1 :].decode("utf-8")


def _error(status: int, code: str, message: str):
    return jsonify({"ok": False, "error": {"code": code, "message": message}}), status


def _json_object() -> dict[str, Any] | None:
    payload = request.get_json(silent=True)
    return payload if isinstance(payload, dict) else None


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = "chrome-jsrpc-range-session-secret"
    app.json.ensure_ascii = False

    @app.context_processor
    def _inject_globals():
        return {"total_levels": TOTAL_LEVELS}

    @app.after_request
    def _headers(response):
        response.headers["Cache-Control"] = "no-store"
        if request.path == "/strict":
            response.headers["Content-Security-Policy"] = STRICT_CSP
        return response

    @app.get("/")
    def index():
        return render_template("index.html", chapters=CHAPTERS, total_levels=TOTAL_LEVELS)

    @app.get("/lab/<int:number>")
    def lab_page(number: int):
        level = get_level(number)
        if level is None:
            abort(404)
        prev_level = get_level(number - 1) if number > 1 else None
        next_level = get_level(number + 1) if number < TOTAL_LEVELS else None
        return render_template(
            "lab.html",
            level=level,
            prev_level=prev_level,
            next_level=next_level,
            total_levels=TOTAL_LEVELS,
        )

    @app.errorhandler(404)
    def not_found(_error):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": {"code": "NOT_FOUND", "message": "not found"}}), 404
        return render_template("notfound.html"), 404

    @app.get("/login")
    def login_page():
        return render_template("login.html")

    @app.get("/checkout")
    def checkout_page():
        return render_template("checkout.html")

    @app.get("/strict")
    def strict_page():
        return render_template("strict.html")

    @app.get("/vault")
    def vault_page():
        return render_template("vault.html")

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
        return app.send_static_file("favicon.svg")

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

    @app.post("/api/vault/login")
    def api_vault_login():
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
            password = rsa_decrypt_password(cipher)
            ok = VAULT_ACCOUNTS.get(username) == password
        except (ValueError, UnicodeDecodeError):
            ok = False
        with _state_lock:
            _vault_attempts.append({"username": username, "ok": ok})
        if not ok:
            return _error(401, "BAD_CREDENTIALS", "invalid username or rsa cipher")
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
            vault_logins = [dict(item) for item in _vault_attempts]
            orders = [dict(item) for item in _orders]
        return jsonify(
            {
                "ok": True,
                "logins": logins,
                "vaultLogins": vault_logins,
                "orders": orders,
            }
        )

    @app.post("/api/reset")
    def api_reset():
        with _state_lock:
            _login_attempts.clear()
            _vault_attempts.clear()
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
