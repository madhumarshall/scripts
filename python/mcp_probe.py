# Purpose: Probes an MCP server; optional tool calls can execute actions.
# How to run: PowerShell: python $SCRIPTS_HOME/python/mcp_probe.py -- <server-command>
# Replace <placeholders>; do not type the angle brackets.
"""Probe any stdio MCP server: initialize, list tools, optional tool call.
Usage: python mcp_probe.py [--call TOOL key=value ...] -- <server command...>"""
import json, shutil, subprocess, sys

args = sys.argv[1:]
call = None
if args and args[0] == "--call":
    sep = args.index("--")
    kv = dict(a.split("=", 1) for a in args[2:sep])
    call = (args[1], {k: int(v) if v.isdigit() else v for k, v in kv.items()})
    args = args[sep:]
if args and args[0] == "--":
    args = args[1:]
args[0] = shutil.which(args[0]) or args[0]
p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.DEVNULL, text=True, encoding="utf-8")


def send(m):
    p.stdin.write(json.dumps(m) + "\n"); p.stdin.flush()


def recv():
    while True:
        line = p.stdout.readline()
        if not line:
            sys.exit("server exited")
        if line.strip().startswith("{"):
            return json.loads(line)


send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-03-26", "capabilities": {},
    "clientInfo": {"name": "probe", "version": "1"}}})
print("server:", recv()["result"]["serverInfo"].get("name"))
send({"jsonrpc": "2.0", "method": "notifications/initialized"})
send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
tools = [t["name"] for t in recv()["result"]["tools"]]
print(f"tools ({len(tools)}):", ", ".join(tools))
if call:
    send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
          "params": {"name": call[0], "arguments": call[1]}})
    print(json.dumps(recv().get("result", {}))[:400])
p.kill()
