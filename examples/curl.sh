#!/bin/sh
# Calls every public route once. Usage: sh examples/curl.sh [POOL_ID]
BASE="${ORELYX_BASE:-https://orelyx.vercel.app}"

echo "== launcher";  curl -s "$BASE/api/launcher-live"
echo; echo "== market (first 400 bytes)"; curl -s "$BASE/api/market" | head -c 400; echo " ..."
echo "== pools (3 memecoins)"; curl -s "$BASE/api/pools?kind=meme&limit=3" | head -c 400; echo " ..."
echo "== health"; curl -s -w "\nstatus %{http_code}\n" "$BASE/api/health" | head -c 600

if [ -n "$1" ]; then
  echo; echo "== pool $1"; curl -s "$BASE/api/pools/$1"
  echo; echo "== candles $1 (5 minutes)"; curl -s "$BASE/api/pools/$1/ohlcv?tf=5" | head -c 300; echo " ..."
fi
