#!/usr/bin/env python3
"""Local test dashboard for the Higgsfield media inference API.

Runs on 127.0.0.1 only. The API key is read from `.env` (repo root or this
folder) and used **server-side** — it is never sent to the browser. The
browser talks only to this local server, which proxies to Higgsfield.
"""

import os
from pathlib import Path

import requests
from flask import Flask, Response, jsonify, request, send_file

BASE = "https://platform.higgsfield.ai"

# name -> (endpoint path, "image" | "video")
MODELS = {
    "qwen-image-3":       ("/alibaba/qwen-image-3/text-to-image",       "image"),
    "nano-banana-2-lite": ("/nano-banana-2/lite/text-to-image",         "image"),
    "gpt-image-2":        ("/openai/gpt-image-2",                       "image"),
    "minimax-h3":         ("/minimax/h3/text-to-video",                "video"),
    "ltx-2.5-pro":        ("/lightricks/ltx-2.5/text-to-video/pro",    "video"),
    "kling-3.0":          ("/kling-video/v3.0/std/text-to-video",      "video"),
    "veo-3.1-fast":       ("/veo3.1/fast/text-to-video",               "video"),
}


def load_env():
    """Load KEY=VALUE lines from .env in this folder or the repo root."""
    here = Path(__file__).resolve().parent
    for candidate in (here / ".env", here.parent / ".env"):
        if candidate.exists():
            for line in candidate.read_text().splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    name, value = line.split("=", 1)
                    os.environ.setdefault(name.strip(), value.strip())
            return str(candidate)
    return None


ENV_PATH = load_env()


def auth_headers():
    key_id = os.environ.get("HF_API_KEY_ID", "")
    secret = os.environ.get("HF_API_KEY_SECRET", "")
    return {
        "Authorization": f"Key {key_id}:{secret}",
        "Content-Type": "application/json",
    }


app = Flask(__name__)


@app.get("/")
def index():
    return send_file(Path(__file__).with_name("index.html"))


@app.get("/api/keystatus")
def keystatus():
    key_id = os.environ.get("HF_API_KEY_ID", "")
    secret = os.environ.get("HF_API_KEY_SECRET", "")
    preview = ""
    if key_id:
        preview = key_id[:4] + "…" + key_id[-2:] if len(key_id) > 6 else "set"
    return jsonify({
        "has_key": bool(key_id and secret),
        "key_id_preview": preview,
        "env_path": ENV_PATH or "(none found)",
        "models": {name: kind for name, (path, kind) in MODELS.items()},
    })


@app.post("/api/generate")
def generate():
    data = request.get_json(force=True, silent=True) or {}
    model = data.get("model")
    prompt = (data.get("prompt") or "").strip()

    if model not in MODELS:
        return jsonify({"error": f"unknown model: {model}"}), 400
    if not prompt:
        return jsonify({"error": "prompt is required"}), 400

    path, kind = MODELS[model]
    try:
        resp = requests.post(
            BASE + path, headers=auth_headers(),
            json={"prompt": prompt}, timeout=60,
        )
    except requests.RequestException as exc:
        return jsonify({"error": f"network error: {exc}"}), 502

    try:
        body = resp.json()
    except ValueError:
        body = {"error": (resp.text or f"HTTP {resp.status_code}")[:500]}

    body["_http_status"] = resp.status_code
    body["_kind"] = kind
    return jsonify(body), (200 if resp.ok else resp.status_code)


@app.get("/api/status")
def status():
    url = request.args.get("url", "")
    if not url.startswith(BASE):
        return jsonify({"error": "invalid status url"}), 400
    try:
        resp = requests.get(url, headers=auth_headers(), timeout=30)
        body = resp.json()
    except requests.RequestException as exc:
        return jsonify({"error": f"network error: {exc}"}), 502
    except ValueError:
        return jsonify({"error": f"HTTP {resp.status_code}"}), 502
    return jsonify(body), (200 if resp.ok else resp.status_code)


@app.get("/api/download")
def download():
    """Stream a result URL back with an attachment header so the browser
    always saves it (cross-origin CDN links otherwise just open)."""
    url = request.args.get("url", "")
    name = request.args.get("name", "download")
    if not url.startswith("https://"):
        return jsonify({"error": "invalid url"}), 400
    try:
        upstream = requests.get(url, stream=True, timeout=180)
    except requests.RequestException as exc:
        return jsonify({"error": str(exc)}), 502
    ctype = upstream.headers.get("Content-Type", "application/octet-stream")
    return Response(
        upstream.iter_content(chunk_size=8192),
        headers={
            "Content-Type": ctype,
            "Content-Disposition": f'attachment; filename="{name}"',
        },
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print(f"\n  Higgsfield test dashboard  ->  http://127.0.0.1:{port}")
    print(f"  key loaded from: {ENV_PATH or '(no .env found!)'}\n")
    app.run(host="127.0.0.1", port=port, debug=False)
