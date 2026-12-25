"""Measure API response times against a deployed stack.

Usage:  python tests/perf/latency.py https://xxxx.execute-api.ap-south-1.amazonaws.com [runs]
Creates a throwaway account, calls each endpoint `runs` times (default 20) and prints p50/p95/max in ms.
The first request after idle includes a Lambda cold start, so it is reported separately.
"""
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
import uuid

base = sys.argv[1].rstrip("/")
runs = int(sys.argv[2]) if len(sys.argv) > 2 else 20


def call(method, path, body=None, token=None):
    req = urllib.request.Request(base + path, method=method, data=json.dumps(body).encode() if body else None)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            payload = json.loads(r.read() or b"{}")
            status = r.status
    except urllib.error.HTTPError as e:
        payload, status = json.loads(e.read() or b"{}"), e.code
    return status, payload, (time.perf_counter() - start) * 1000


email = f"perf-{uuid.uuid4().hex[:8]}@example.com"
status, body, cold = call("POST", "/auth/register", {"name": "Perf Test", "email": email, "password": "PerfTest123"})
assert status == 201, body
token = body["token"]
print(f"register (includes cold start): {cold:.0f} ms\n")

targets = [
    ("login", "POST", "/auth/login", {"email": email, "password": "PerfTest123"}),
    ("list resumes", "GET", "/resumes", None),
    ("stats", "GET", "/stats", None),
    ("rank", "GET", "/rank", None),
    ("chat", "POST", "/chat", {"message": "top 3 candidates"}),
]
print(f"{'endpoint':<14}{'p50':>8}{'p95':>8}{'max':>8}   (ms, {runs} runs)")
for name, method, path, body in targets:
    times = []
    for _ in range(runs):
        status, _, ms = call(method, path, body, token)
        assert status == 200, (name, status)
        times.append(ms)
    times.sort()
    print(f"{name:<14}{statistics.median(times):>8.0f}{times[int(len(times) * 0.95) - 1]:>8.0f}{times[-1]:>8.0f}")

status, _, _ = call("GET", "/resumes")
print(f"\nunauthenticated request rejected: {status == 401} (status {status})")
