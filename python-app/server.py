
import math
import os
import socket
import time

from flask import Flask, jsonify, request

app = Flask(__name__)

HOSTNAME = socket.gethostname()
VERSION = os.getenv("APP_VERSION", "1.0")


@app.get("/api/message")
def message():
    return jsonify({
        "message": "Hello from Python 2.0!",
        "application": "Kubernetes homework"
    })


@app.get("/api/info")
def info():
    return jsonify({
        "hostname": HOSTNAME,
        "version": VERSION
    })


@app.get("/health")
def health():
    return jsonify({"status": "UP"}), 200


def is_prime(number):
    if number < 2:
        return False

    for divisor in range(2, math.isqrt(number) + 1):
        if number % divisor == 0:
            return False

    return True


@app.get("/api/compute")
def compute():
    try:
        seconds = float(request.args.get("seconds", 5))

        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError()

        seconds = min(seconds, 15)

    except ValueError:
        return jsonify({"error": "Invalid seconds"}), 400

    start = time.monotonic()
    deadline = start + seconds

    number = 2
    count = 0

    while time.monotonic() < deadline:
        if is_prime(number):
            count += 1
        number += 1

    return jsonify({
        "hostname": HOSTNAME,
        "execution_time": round(time.monotonic() - start, 2),
        "calculation": "prime numbers",
        "result": count
    })


def run():
    app.run(
        host="0.0.0.0",
        port=5000,
        threaded=True
    )
