#!/bin/bash
# usage (from the project folder): ./dev/shoot.sh <state> <port> <width> <outfile> [mobile]
ROOT="$PWD"          # run it from the project folder
cd "$(dirname "$0")"
PY="$ROOT/../../.venv/bin/python"
$PY preview.py "$1" "$2" > /tmp/ptw_preview_$2.log 2>&1 &
PID=$!
for i in $(seq 1 30); do curl -s -o /dev/null http://127.0.0.1:$2 && break; sleep 0.5; done
$PY - "$2" "$3" "$ROOT/$4" "$5" <<'PYEOF'
import sys, cdp
port, width, out, mobile = sys.argv[1], int(sys.argv[2]), sys.argv[3], len(sys.argv) > 4 and sys.argv[4] == "mobile"
b = cdp.Browser(port=9400 + int(port) % 100)
b.open(f"http://127.0.0.1:{port}", width=width, mobile=mobile, wait=6)
b.shot(out)
print("overflow-x:", b.js("document.documentElement.scrollWidth > document.documentElement.clientWidth"), "| viewport", b.js("window.innerWidth"))
b.close()
PYEOF
kill $PID 2>/dev/null; wait $PID 2>/dev/null
echo "saved $4"
