#!/usr/bin/env python3
"""MCP server for TheIToons Data API.

Minimal Model Context Protocol server with no third party dependencies.
Two transports:
  stdio            newline delimited JSON-RPC, key from THEITOONS_API_KEY
  streamable HTTP  POST /mcp, key from the X-API-Key header (or Bearer token)

The caller key is forwarded to the native API on each tool call.
No key is stored in this code or on disk by this server.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SERVER_NAME = "theitoons-data"
SERVER_VERSION = "1.0.0"
API_BASE = os.environ.get("THEITOONS_API_BASE", "https://anyapi.preraktrivedi.com").rstrip("/")
# Public URL shown to clients. Differs from API_BASE when the hosted server
# calls the native API over a private container network.
PUBLIC_BASE = os.environ.get("THEITOONS_PUBLIC_BASE", "https://app.theitoons.com").rstrip("/")
UPSTREAM_TIMEOUT = float(os.environ.get("THEITOONS_TIMEOUT", "90"))
MAX_RESULT_CHARS = 200000
SUPPORTED_PROTOCOLS = ["2025-06-18", "2025-03-26", "2024-11-05"]

_here = Path(__file__).resolve().parent
with open(_here / "tools.json", encoding="utf-8") as fh:
    TOOLS = json.load(fh)["tools"]
TOOL_BY_NAME = {t["name"]: t for t in TOOLS}


def public_tools():
    return [
        {
            "name": t["name"],
            "description": t["description"],
            "inputSchema": t["inputSchema"],
        }
        for t in TOOLS
    ]


def call_native(tool, arguments, api_key):
    """POST to the native API. Returns (status, parsed_or_text)."""
    body = json.dumps(arguments or {}).encode("utf-8")
    req = urllib.request.Request(
        API_BASE + tool["path"],
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-API-Key": api_key,
            "User-Agent": "mcp-theitoons-data/" + SERVER_VERSION,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=UPSTREAM_TIMEOUT) as resp:
            raw = resp.read().decode("utf-8", "replace")
            status = resp.status
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        status = exc.code
    except Exception as exc:  # network, timeout, DNS
        return 0, {"error": "upstream_unreachable", "message": str(exc)}
    try:
        return status, json.loads(raw)
    except ValueError:
        return status, raw


def tool_result(tool, arguments, api_key):
    if not api_key:
        return {
            "content": [
                {
                    "type": "text",
                    "text": (
                        "Missing API key. Send your TheIToons Data API key in the "
                        "X-API-Key header (remote HTTP) or set THEITOONS_API_KEY "
                        "(stdio). Pricing and key info: " + PUBLIC_BASE + "/developers"
                    ),
                }
            ],
            "isError": True,
        }
    status, data = call_native(tool, arguments, api_key)
    if isinstance(data, (dict, list)):
        text = json.dumps(data, ensure_ascii=False)
    else:
        text = str(data)
    if len(text) > MAX_RESULT_CHARS:
        text = text[:MAX_RESULT_CHARS] + "\n[truncated by MCP server]"
    result = {"content": [{"type": "text", "text": text}], "isError": status < 200 or status >= 300}
    if isinstance(data, dict) and len(text) <= MAX_RESULT_CHARS:
        result["structuredContent"] = data
    if result["isError"]:
        result["content"][0]["text"] = (
            f"Native API returned HTTP {status} for {tool['sku']}: " + text
        )
    return result


def handle_rpc(msg, api_key):
    """Handle one JSON-RPC message. Returns a response dict, or None for notifications."""
    if not isinstance(msg, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}
    method = msg.get("method")
    msg_id = msg.get("id")
    params = msg.get("params") or {}
    is_notification = "id" not in msg

    def ok(result):
        return None if is_notification else {"jsonrpc": "2.0", "id": msg_id, "result": result}

    def err(code, message):
        return None if is_notification else {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": code, "message": message},
        }

    if method == "initialize":
        requested = params.get("protocolVersion")
        version = requested if requested in SUPPORTED_PROTOCOLS else "2025-03-26"
        return ok(
            {
                "protocolVersion": version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": (
                    "Tools wrap TheIToons Data API (Instagram, YouTube, Google Maps, "
                    "Google Search, web scrape). Each tool call is billed per successful "
                    "call to the API key supplied by the caller. Prices are in each tool "
                    "description and at " + PUBLIC_BASE + "/developers"
                ),
            }
        )
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": public_tools()})
    if method == "tools/call":
        name = params.get("name")
        tool = TOOL_BY_NAME.get(name)
        if tool is None:
            return err(-32602, f"Unknown tool: {name}")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            return err(-32602, "arguments must be an object")
        return ok(tool_result(tool, arguments, api_key))
    if method == "prompts/list":
        return ok({"prompts": []})
    if method == "resources/list":
        return ok({"resources": []})
    if method == "resources/templates/list":
        return ok({"resourceTemplates": []})
    return err(-32601, f"Method not found: {method}")


def handle_payload(payload, api_key):
    """Handle a single message or a batch. Returns response payload or None."""
    if isinstance(payload, list):
        responses = [r for r in (handle_rpc(m, api_key) for m in payload) if r is not None]
        return responses or None
    return handle_rpc(payload, api_key)


def run_stdio():
    api_key = os.environ.get("THEITOONS_API_KEY", "")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except ValueError:
            print(json.dumps({"jsonrpc": "2.0", "id": None,
                              "error": {"code": -32700, "message": "Parse error"}}), flush=True)
            continue
        response = handle_payload(payload, api_key)
        if response is not None:
            print(json.dumps(response, ensure_ascii=False), flush=True)


class Handler(BaseHTTPRequestHandler):
    server_version = "mcp-theitoons-data/" + SERVER_VERSION
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    def _send(self, status, body=b"", content_type="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-API-Key, Authorization, Mcp-Session-Id, MCP-Protocol-Version")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _api_key(self):
        key = self.headers.get("X-API-Key", "").strip()
        if key:
            return key
        auth = self.headers.get("Authorization", "").strip()
        if auth.lower().startswith("bearer "):
            return auth[7:].strip()
        return ""

    def do_OPTIONS(self):
        self._send(204)

    def do_GET(self):
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        if path in ("/health", "/mcp/health"):
            self._send(200, {"ok": True, "server": SERVER_NAME, "version": SERVER_VERSION,
                             "tools": len(TOOLS), "apiBase": PUBLIC_BASE})
        elif path in ("/", "/mcp"):
            self._send(200, {
                "server": SERVER_NAME,
                "version": SERVER_VERSION,
                "transport": "streamable-http",
                "endpoint": "/mcp",
                "tools": len(TOOLS),
                "auth": "Send your TheIToons Data API key in the X-API-Key header on POST /mcp.",
                "pricing": PUBLIC_BASE + "/developers",
                "openapi": PUBLIC_BASE + "/openapi.json",
            })
        else:
            self._send(404, {"error": "not_found"})

    def do_POST(self):
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        if path != "/mcp":
            self._send(404, {"error": "not_found", "hint": "POST JSON-RPC to /mcp"})
            return
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._send(400, {"jsonrpc": "2.0", "id": None,
                             "error": {"code": -32700, "message": "Parse error"}})
            return
        response = handle_payload(payload, self._api_key())
        if response is None:
            self._send(202)
        else:
            self._send(200, response)


def run_http(host, port):
    httpd = ThreadingHTTPServer((host, port), Handler)
    sys.stderr.write(f"{SERVER_NAME} {SERVER_VERSION} listening on {host}:{port}, {len(TOOLS)} tools, api {API_BASE}\n")
    httpd.serve_forever()


def main():
    parser = argparse.ArgumentParser(description="MCP server for TheIToons Data API")
    parser.add_argument("--http", action="store_true", help="serve streamable HTTP instead of stdio")
    parser.add_argument("--host", default=os.environ.get("MCP_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("MCP_PORT", os.environ.get("PORT", "8090"))))
    args = parser.parse_args()
    if args.http or os.environ.get("MCP_TRANSPORT") == "http":
        run_http(args.host, args.port)
    else:
        run_stdio()


if __name__ == "__main__":
    main()
