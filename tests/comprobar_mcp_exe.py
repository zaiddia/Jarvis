"""12.134: ¿el ejecutable contesta a otras IA (Antigravity, Claude Desktop)? Lo usa compilar.bat después de armarlo.

    python tests/comprobar_mcp_exe.py dist\\jarvis\\jarvis.exe
"""
import json
import subprocess
import sys


def main(cmd):
    pide = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}, {"jsonrpc": "2.0", "method": "notifications/initialized"}, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
    r = subprocess.run([*cmd, "--mcp"], input="".join(json.dumps(x) + "\n" for x in pide).encode("utf-8"), capture_output=True, timeout=90)
    try:
        xs = [json.loads(x) for x in r.stdout.decode("utf-8").splitlines() if x.strip()]
        ok = xs[0]["result"]["serverInfo"]["name"] == "jarvis" and "en español" in xs[1]["result"]["tools"][0]["description"]
    except (ValueError, KeyError, IndexError):
        ok = False
    print("El ejecutable contesta a otras IA." if ok else f"No contestó bien: {r.stdout[:300]!r} {r.stderr[-600:]!r}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
