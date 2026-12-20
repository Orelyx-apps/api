"""Prints the last candles of one pool. Python 3.8+: python3 examples/candles.py POOL_ID [TF]

POOL_ID is the 32-byte pool id from /api/market (`poolId`) or /api/pools (`id`). TF is 1, 5, 15, 60, 240 or 1440 minutes.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

BASE = os.environ.get("ORELYX_BASE", "https://orelyx.vercel.app")
if len(sys.argv) < 2:
    sys.exit("usage: python3 examples/candles.py POOL_ID [TF]")
pool = sys.argv[1]
tf = sys.argv[2] if len(sys.argv) > 2 else "5"

try:
    with urllib.request.urlopen(f"{BASE}/api/pools/{pool}/ohlcv?tf={tf}", timeout=20) as r:
        candles = json.load(r)["candles"]
except urllib.error.HTTPError as e:
    sys.exit(f"candles: HTTP {e.code} {e.read().decode()}")

for c in candles[-5:]:
    t = datetime.fromtimestamp(c["time"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
    print(f'{t}  open {c["open"]:.8g}  high {c["high"]:.8g}  low {c["low"]:.8g}  close {c["close"]:.8g}  volume {c["volume"]:.4g}')
