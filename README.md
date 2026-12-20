# Orelyx API

The public read API of [Orelyx](https://orelyx.vercel.app) at **`https://orelyx.vercel.app/api`**: every coin launched on
Orelyx with its live price, the busiest Uniswap v4 pools of Robinhood Chain, candles for one pool, the Launcher's
parameters read from the chain and a health report.

Every route here is a `GET`, needs no key and answers JSON. Errors answer `{ "error": "..." }` with a 4xx or 5xx status. Block numbers travel as strings because JSON numbers cannot
hold every block number safely.

## Examples (no dependencies)

```bash
sh examples/curl.sh [POOL_ID]      # curl: every route once
node examples/market.mjs [SYMBOL]  # Node 18+: coins with price, 24h change, market cap and curve
python3 examples/candles.py POOL_ID 5   # Python 3.8+: the last five candles of a pool
```

The base URL is one constant at the top of each example. It can be overridden with the `ORELYX_BASE` environment
variable, for example to point at a local copy.

## Routes

| Route | Returns | Cache |
| :--- | :--- | :--- |
| `GET /api/market` | Every coin launched on Orelyx with its live price | 15 s, stale up to 120 s |
| `GET /api/pools` | The busiest Uniswap v4 pools of the last 10 minutes, with paging and search | 3 s, stale up to 10 s |
| `GET /api/pools/:id` | The pool key, the two assets and the quote price of one pool | 30 s |
| `GET /api/pools/:id/ohlcv?tf=…` | Candles of one pool | none |
| `GET /api/launcher-live` | The Launcher's parameters and the latest block, read from the chain | 10 s, stale up to 20 s |
| `GET /api/health` | Chain head, market snapshot lag and the result of each check | none |

The cache is on the CDN (`Cache-Control: public, s-maxage=…`), so many clients share one request.

### Market

`GET /api/market` answers `{ "coins": [ … ] }`, one object per coin launched by the Orelyx Launcher:

```json
{
  "id": "0x…",
  "poolId": "0x…",
  "name": "Example",
  "symbol": "EXM",
  "lore": "",
  "image": "https://…",
  "links": { "x": "https://…" },
  "gradient": "…",
  "creator": "0x…",
  "createdAt": 1797773730,
  "createdBlock": "133049587",
  "priceUsd": 0.0000123,
  "change24h": 12.5,
  "mcapUsd": 12300,
  "volumeUsd": 840.2,
  "trades24h": 31,
  "curve": 4.2,
  "spark": [0.0000101, 0.0000123]
}
```

| Field | Meaning |
| :--- | :--- |
| `id` | The coin's token address |
| `poolId` | The Uniswap v4 pool id, to use with `/api/pools/:id` |
| `creator` | The wallet that launched the coin, as recorded by the Launcher |
| `createdAt`, `createdBlock` | Unix seconds and block of the launch. `createdBlock` is a string |
| `priceUsd`, `mcapUsd` | Price in USD and price times the fixed supply of 1,000,000,000 |
| `change24h` | Percent change over 24 hours (since the opening price for a coin younger than a day) |
| `volumeUsd`, `trades24h` | Volume and number of swaps over 24 hours |
| `curve` | Share of the supply already bought out of the locked pool, 0 to 100 |
| `lore`, `image`, `links` | Display data that the creator signed with their wallet. `image` and the links are optional |

502 with `{ "error": "Could not read the market" }` when the chain cannot be read.

### Pools

`GET /api/pools` answers with the busiest pools of the last 10 minutes, any token, ordered by 1-day volume when known and
by 10-minute volume otherwise:

```json
{ "updatedAt": 1797773730750, "windowSeconds": 600, "ethUsd": 1569.2, "totalTrades": 912, "activePools": 140, "volumeUsd": 48210.5, "total": 140, "pools": [ … ] }
```

| Query parameter | Meaning |
| :--- | :--- |
| `kind` | `meme` for community tokens, `all` for every pool (default) |
| `q` | Search in the symbol, name, token address or pool id (at most 64 characters) |
| `offset`, `limit` | Paging. `limit` is 1 to 100 and defaults to 50 |

With no query parameter the route returns the first 40 pools. One pool in `pools`:

| Field | Meaning |
| :--- | :--- |
| `id`, `key` | The pool id and its pool key (`currency0`, `currency1`, `fee`, `tickSpacing`, `hooks`) |
| `base`, `quote` | The two assets as `{ address, symbol, decimals }` |
| `baseIs0` | `true` when `base` is `currency0` |
| `fee`, `hooked` | The fee from the key and whether the pool has a hook |
| `priceUsd`, `priceQuote`, `quoteUsd` | Price in USD (`null` when the quote has no USD price), price in the quote asset and the quote asset's USD price |
| `change`, `volumeUsd`, `trades`, `lastTradeAgo`, `spark` | Move, volume, number of swaps and seconds since the last swap, over the 10 minute window, and a small price series |
| `kind` | `meme`, or `major` for ETH, stablecoins and tokenized stocks |
| `name`, `image`, `change1h`, `change24h`, `volume24h`, `fdv`, `liquidity` | From public market-data sources when they have the pool. Missing for new pools |

`GET /api/pools/:id` answers with the pool key, `base`, `quote`, `baseIs0`, `quoteUsd` and `hooked` of one pool. The id is
`0x` and 64 hex characters: 400 `{ "error": "Not a pool id" }` otherwise, 404 when the pool does not exist and 502 when
the chain cannot be read.

### Candles

`GET /api/pools/:id/ohlcv?tf=5` answers `{ "candles": [ … ], "full": true }`, oldest first:

```json
{ "time": 1797773700, "open": 0.0000101, "high": 0.0000125, "low": 0.0000099, "close": 0.0000123, "volume": 210.4 }
```

`time` is the start of the candle in unix seconds. Recent candles are built from the swaps that the server read on chain.
Older history comes from a public market-data source, and `full` is `false` when none was available.

| `tf` | Candle |
| :--- | :--- |
| `1` (default) | 1 minute |
| `5` | 5 minutes |
| `15` | 15 minutes |
| `60` | 1 hour |
| `240` | 4 hours |
| `1440` | 1 day |

400 `{ "error": "Bad pool id or timeframe" }` for a malformed pool id or an unknown `tf`.

### Launcher

`GET /api/launcher-live` reads the Launcher contract on every request and answers:

```json
{
  "block": "142651526",
  "launcher": "0xc443BE67e2DAfCf19b9Cdbbf41B65e9C5930A080",
  "poolManager": "0x8366a39CC670B4001A1121B8F6A443A643e40951",
  "positionManager": "0x58daec3116aae6D93017bAAea7749052E8a04fA7",
  "treasury": "0x979B295977ee405b58870b401a47EF66C5e79F29",
  "creatorBps": 8500,
  "tradeFeePpm": 9000,
  "snipeFeePpm": 990000,
  "snipeSeconds": 6,
  "maxFirstBuyWei": "1000000000000000000",
  "ethUsd": 1569.24,
  "at": 1797773730750
}
```

Fees are in parts per million (`9000` is 0.9%). The values come from the contract in
[Orelyx-apps/contracts](https://github.com/Orelyx-apps/contracts). 404 when no Launcher is configured and 502 when the
chain cannot be read.

### Health

`GET /api/health` reads the latest block, one contract read, the ETH price and the market snapshot, and answers:

```json
{ "head": "142651526", "dataBlock": "142651500", "dataAgeSec": 1, "lag": 26, "launcherBlock": "133049587", "maxLag": 3000, "maxAgeSec": 300, "ok": true, "results": [ … ] }
```

| Field | Meaning |
| :--- | :--- |
| `head` | The latest block of Robinhood Chain |
| `dataBlock` | The block the market snapshot was read up to |
| `lag` | `head` minus `dataBlock`, in blocks |
| `dataAgeSec` | Age in seconds of the latest block |
| `launcherBlock` | The block of the newest launch the market has found |
| `results` | One entry per check (`blockNumber`, `contractRead`, `ethUsd`, `market`) with `ok`, `ms` and the value or the error |
| `ok` | `true` when every check passed, `lag` is under `maxLag` (3000 blocks) and `dataAgeSec` is under `maxAgeSec` (300) |

The status is 200 when `ok` is `true` and 503 when not.

## Related

[docs](https://github.com/Orelyx-apps/docs) (how Orelyx works) · [interfaces](https://github.com/Orelyx-apps/interfaces) (ABIs and addresses) · [contracts](https://github.com/Orelyx-apps/contracts) (the Launcher's source)

## License

MIT
