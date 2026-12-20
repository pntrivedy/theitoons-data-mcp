#!/usr/bin/env python3
"""Smoke test. Starts the HTTP server on a local port, checks initialize,
tools/list and ping. If THEITOONS_API_KEY is set, also makes one real
google_search tool call. The key is never printed.
Usage: python3 smoke_test.py [base_url]
With base_url, tests that remote endpoint instead of starting a server.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

PORT = 18090


def rpc(base, payload, key=""):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["X-API-Key"] = key
    req = urllib.request.Request(base + "/mcp", data=json.dumps(payload).encode(),
                                 method="POST", headers=headers)
    with urllib.request.urlopen(req, timeout=90) as resp:
        raw = resp.read().decode()
        return resp.status, json.loads(raw) if raw else None


def main():
    base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else None
    proc = None
    if base is None:
        base = f"http://127.0.0.1:{PORT}"
        env = dict(os.environ, MCP_PORT=str(PORT))
        proc = subprocess.Popen([sys.executable, "server.py", "--http"],
                                cwd=os.path.dirname(os.path.abspath(__file__)), env=env)
        for _ in range(50):
            try:
                urllib.request.urlopen(base + "/mcp/health", timeout=2)
                break
            except Exception:
                time.sleep(0.2)
    try:
        status, init = rpc(base, {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                  "params": {"protocolVersion": "2025-03-26",
                                             "capabilities": {},
                                             "clientInfo": {"name": "smoke", "version": "1"}}})
        print("initialize", status, init["result"]["serverInfo"], init["result"]["protocolVersion"])
        status, listed = rpc(base, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tools = listed["result"]["tools"]
        print("tools/list", status, len(tools), "tools")
        assert len(tools) == 25
        status, pong = rpc(base, {"jsonrpc": "2.0", "id": 3, "method": "ping"})
        print("ping", status, pong["result"])
        key = os.environ.get("THEITOONS_API_KEY", "")
        if key:
            status, call = rpc(base, {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                                      "params": {"name": "google_search",
                                                 "arguments": {"query": "test"}}}, key)
            result = call["result"]
            text = result["content"][0]["text"]
            print("tools/call google_search", status, "isError", result["isError"],
                  "chars", len(text), "preview", text[:300])
            assert not result["isError"]
        else:
            print("tools/call skipped, THEITOONS_API_KEY not set")
        print("SMOKE OK")
    finally:
        if proc:
            proc.terminate()


if __name__ == "__main__":
    main()
