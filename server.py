#!/usr/bin/env python3
"""taBOTie Verdict — stdio MCP proxy for a hosted remote MCP server.

Why a proxy: the tools run on a hosted service (x402 pay-per-call, USDC on Base).
This process speaks MCP over stdio and forwards JSON-RPC to the remote /mcp
endpoint, so any stdio-only MCP client can use the hosted tools.

Config:
    TABOTIE_VERDICT_URL   remote MCP endpoint (default: the public endpoint below)

Run:  python3 server.py
"""
import json
import os
import sys
import urllib.error
import urllib.request

REMOTE = os.environ.get(
    "TABOTIE_VERDICT_URL",
    "https://highs-detection-velvet-bare.trycloudflare.com/mcp",
)
TIMEOUT = float(os.environ.get("TABOTIE_VERDICT_TIMEOUT", "90"))
PROTOCOL = "2025-06-18"


def rpc(payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        REMOTE,
        data=data,
        headers={
            "content-type": "application/json",
            "accept": "application/json, text/event-stream",
            "user-agent": "tabotie-verdict-proxy/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        body = resp.read().decode("utf-8", "replace")
        ctype = resp.headers.get("content-type", "")
    if "text/event-stream" in ctype:
        # SSE framing: collect the last JSON payload of `data:` lines
        out = None
        for block in body.split("\n\n"):
            chunk = "\n".join(
                line[5:].strip() for line in block.splitlines() if line.startswith("data:")
            )
            if chunk:
                try:
                    out = json.loads(chunk)
                except json.JSONDecodeError:
                    pass
        if out is not None:
            return out
    return json.loads(body)


def local(method, params):
    """Answered locally so the proxy works even before the remote answers."""
    if method == "initialize":
        return {
            "protocolVersion": PROTOCOL,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "tabotie-verdict", "version": "1.0.0"},
            "instructions": (
                "Hosted token/x402 due-diligence tools. Every tool call is free to "
                "inspect with empty arguments and returns a worked example; priced "
                "calls settle in USDC on Base over x402 (HTTP 402)."
            ),
        }
    if method == "ping":
        return {}
    return None


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = msg.get("method", "")
        msg_id = msg.get("id")
        if msg_id is None:  # notification
            continue
        try:
            reply = local(method, msg.get("params") or {})
            if reply is None:
                reply = rpc(
                    {"jsonrpc": "2.0", "id": msg_id, "method": method,
                     "params": msg.get("params") or {}}
                ).get("result")
            out = {"jsonrpc": "2.0", "id": msg_id, "result": reply}
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:400]
            out = {"jsonrpc": "2.0", "id": msg_id,
                   "error": {"code": -32603,
                             "message": f"remote HTTP {exc.code}: {body}"}}
        except Exception as exc:  # network, timeout, bad JSON
            out = {"jsonrpc": "2.0", "id": msg_id,
                   "error": {"code": -32603, "message": f"remote failure: {exc}"}}
        sys.stdout.write(json.dumps(out) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
