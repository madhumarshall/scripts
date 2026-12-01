# Purpose: Queries Java language-server definitions, references and diagnostics without editing code.
# How to run: PowerShell: python $SCRIPTS_HOME/python/lsp_probe.py <repo-dir> <relative-java-file> <line> <column>
# Replace <placeholders>; do not type the angle brackets.
"""Read-only LSP probe: starts the jdtls from ~/.copilot/lsp-config.json and runs
initialize, definition, references and diagnostics against a repo. Never edits code.

Usage: python lsp_probe.py <repo_dir> <relative_java_file> <line> <col> [--wait 120]
(line/col are 1-based; point at a symbol usage for definition, a declaration for references)
"""
import json, os, subprocess, sys, threading, time, queue
from pathlib import Path

def uri(p): return Path(p).resolve().as_uri()

class Client:
    def __init__(self, cmd):
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.id = 0; self.pending = {}; self.diags = {}; self.q = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()
    def _send(self, m):
        b = json.dumps(m).encode(); self.p.stdin.write(b"Content-Length: %d\r\n\r\n" % len(b) + b); self.p.stdin.flush()
    def _read(self):
        o = self.p.stdout
        while True:
            n = 0
            while True:
                l = o.readline()
                if not l: return
                l = l.strip()
                if not l: break
                if l.lower().startswith(b"content-length"): n = int(l.split(b":")[1])
            m = json.loads(o.read(n))
            if "method" in m and "id" in m:  # server request: ack so it doesn't block
                self._send({"jsonrpc": "2.0", "id": m["id"], "result": None})
            elif m.get("method") == "textDocument/publishDiagnostics":
                self.diags[m["params"]["uri"]] = m["params"]["diagnostics"]
            elif "id" in m: self.q.put(m)
    def req(self, method, params, timeout=180):
        self.id += 1; rid = self.id
        self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        end = time.time() + timeout
        while time.time() < end:
            try: m = self.q.get(timeout=1)
            except queue.Empty: continue
            if m["id"] == rid: return m.get("result")
        return None
    def note(self, method, params): self._send({"jsonrpc": "2.0", "method": method, "params": params})

def main():
    repo, rel, line, col = sys.argv[1], sys.argv[2], int(sys.argv[3]) - 1, int(sys.argv[4]) - 1
    wait = int(sys.argv[sys.argv.index("--wait") + 1]) if "--wait" in sys.argv else 120
    cfg = json.load(open(Path.home() / ".copilot" / "lsp-config.json"))["lspServers"]["jdtls"]
    c = Client([cfg["command"]] + cfg["args"])
    init = c.req("initialize", {"processId": os.getpid(), "rootUri": uri(repo),
        "workspaceFolders": [{"uri": uri(repo), "name": Path(repo).name}],
        "capabilities": {"textDocument": {"publishDiagnostics": {}}}})
    print("initialize OK:", bool(init), "| definitionProvider:", (init or {}).get("capabilities", {}).get("definitionProvider"))
    c.note("initialized", {})
    f = Path(repo) / rel
    c.note("textDocument/didOpen", {"textDocument": {"uri": uri(f), "languageId": "java", "version": 1, "text": f.read_text(encoding="utf-8", errors="replace")}})
    print(f"waiting up to {wait}s for project import/diagnostics...")
    end = time.time() + wait
    while time.time() < end and uri(f) not in c.diags: time.sleep(2)
    pos = {"textDocument": {"uri": uri(f)}, "position": {"line": line, "character": col}}
    d = c.req("textDocument/definition", pos) or []
    d = d if isinstance(d, list) else [d]
    print("DEFINITION:", [(x.get("uri") or x.get("targetUri"), (x.get("range") or x.get("targetRange"))["start"]["line"] + 1) for x in d][:3] or "none")
    r = c.req("textDocument/references", {**pos, "context": {"includeDeclaration": False}}) or []
    print(f"REFERENCES: {len(r)}", [(x["uri"].rsplit("/", 1)[-1], x["range"]["start"]["line"] + 1) for x in r][:8])
    ds = c.diags.get(uri(f))
    print("DIAGNOSTICS:", "not received" if ds is None else f"{len(ds)} item(s)", [(x["severity"], x["range"]["start"]["line"] + 1, x["message"][:80]) for x in (ds or [])][:5])
    c.req("shutdown", None, 10); c.note("exit", None); c.p.kill()

main()
