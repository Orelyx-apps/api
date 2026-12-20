// Lists the coins launched on Orelyx with price and market cap. Node 18+: node examples/market.mjs [SYMBOL ...]
const BASE = process.env.ORELYX_BASE ?? "https://orelyx.vercel.app";

const res = await fetch(`${BASE}/api/market`);
if (!res.ok) {
  console.error(`market: HTTP ${res.status}`);
  process.exit(1);
}
const { coins } = await res.json();
const wanted = process.argv.slice(2).map((s) => s.toUpperCase());
const rows = coins.filter((c) => !wanted.length || wanted.includes(c.symbol.toUpperCase()));
for (const c of rows) {
  const price = c.priceUsd < 0.01 ? c.priceUsd.toExponential(3) : c.priceUsd.toFixed(4);
  console.log(`${c.symbol.padEnd(8)} $${price.padStart(12)}  24h ${c.change24h.toFixed(1).padStart(7)}%  mcap $${Math.round(c.mcapUsd).toLocaleString("en-US")}  curve ${c.curve.toFixed(1)}%`);
}
console.log(`${rows.length} coin(s)`);
