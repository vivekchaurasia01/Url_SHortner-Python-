from flask import Flask, request, redirect, render_template, url_for
import hashlib
import time
import os
import sqlite3
from utils.base62 import encode as base62_encode

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "urls.db")

def get_db_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS urls (
            code TEXT PRIMARY KEY,
            original TEXT NOT NULL,
            created_at REAL NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()

def save_url(code, original):
    conn = get_db_connection()
    conn.execute(
        "INSERT OR REPLACE INTO urls (code, original, created_at) VALUES (?, ?, ?)",
        (code, original, time.time()),
    )
    conn.commit()
    conn.close()

def get_original(code):
    conn = get_db_connection()
    row = conn.execute("SELECT original FROM urls WHERE code = ?", (code,)).fetchone()
    conn.close()
    return row[0] if row else None

def generate_code(url, min_len=6, max_len=12):
    # Use sha256 of URL + current time to get a large integer, then base62-encode it
    for attempt in range(6):
        salt = str(time.time_ns() + attempt).encode()
        h = hashlib.sha256(url.encode() + salt).digest()
        n = int.from_bytes(h, "big")
        b62 = base62_encode(n)
        # try lengths from min_len upward until max_len
        for L in range(min_len, max_len + 1):
            code = b62[:L]
            existing = get_original(code)
            if existing is None or existing == url:
                return code
    # fallback: return full b62 truncated to max_len
    return b62[:max_len]

app = Flask(__name__)

@app.before_first_request
def setup():
    init_db()

@app.route("/", methods=["GET"]) 
def index():
    conn = get_db_connection()
    rows = conn.execute("SELECT code, original, created_at FROM urls ORDER BY created_at DESC LIMIT 50").fetchall()
    conn.close()
    return render_template("index.html", rows=rows)

@app.route("/shorten", methods=["POST"]) 
def shorten():
    original = request.form.get("url", "").strip()
    if not original:
        return render_template("index.html", error="Please provide a URL")
    code = generate_code(original)
    save_url(code, original)
    short = request.host_url.rstrip("/") + "/" + code
    return render_template("result.html", original=original, short=short, code=code)

@app.route("/<code>")
def redirect_code(code):
    original = get_original(code)
    if original:
        return redirect(original)
    return ("Not found", 404)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
