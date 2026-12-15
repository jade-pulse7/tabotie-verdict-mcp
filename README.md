# taBOTie Verdict — hosted MCP server for token & x402 due diligence

A **remote MCP server** an agent can call to answer one question before it spends money:
*is this token / this paid door / this settlement real, safe, and fairly priced?*

Everything is answerable **without an API key and without an account**. Free calls return a
worked example when you pass empty arguments; priced calls settle in **USDC on Base** over
[x402](https://docs.cdp.coinbase.com/x402/welcome) (HTTP `402` → sign → retry).

- **Remote endpoint (MCP, streamable HTTP):** `https://highs-detection-velvet-bare.trycloudflare.com/mcp`
- **OpenAPI / REST door:** `https://highs-detection-velvet-bare.trycloudflare.com/openapi.json`
- **Free preview of a paid tool:** `GET /priced?tool=token_verdict&preview=1` → real payload, no payment
- **Paid call:** `GET /priced/token_verdict?address=0x…` → `402` with `PAYMENT-REQUIRED`, sign, retry

> The endpoint is served from a Cloudflare quick tunnel, so the hostname can rotate. If a call
> fails with DNS/530, the tools are unchanged — re-read this README for the current host, or run
> the proxy below and point it at the new URL with `TABOTIE_VERDICT_URL`.

## Tools (17)

| tool | what one call gives you | price |
|---|---|---|
| `due_diligence` | contract safety (honeypot, buy/sell tax, mint, hidden owner) + market depth (liquidity, 24h volume, pair age) + x402 price context, with a `sha256` attestation of the payload | paid |
| `token_verdict` | grade A–F for any token from live public data in one call: DEX price, liquidity, 24h volume, pair age, holders, risk flags | paid |
| `x402_pricing` | the x402 market for a keyword or the whole snapshot: how many paid doors exist, min/p25/median/p75 price | free preview |
| `x402_attribution` | which paid doors ask to be paid to a given `payTo`, merged from four keyless catalogues (7,300+ resources) | free preview |
| `x402_probe` | audit one paid resource: HTTP status, `PAYMENT-REQUIRED` terms, CORS and payment headers | paid |
| `nonsynthetic_check` | proof a URL served real bytes: one fetch, `sha256` of the first 200,000 bytes, status, content-type, byte count | paid |
| `tx_verify` | verify a Base tx on-chain: receipt status, block, gas, and every USDC transfer it moved | paid |
| `tx_verify_multi` | batch settlement proof for up to 10 Base tx hashes in one call | paid |
| `pay_safety` | pre-send safety for a Base address: contract or EOA, tx count, ETH and USDC balance, recent activity | paid |
| `synthetic_audit` | flag synthetic/generated tabular data without ML: give `records=[{…}]` or `rows=[[…]]` + `header=[…]` | paid |
| `perp` | perp snapshot, no key: mark vs index, funding now + annualized + next funding time | paid |
| `markets` | bundle: funding rate and 24h change/volume for a list of symbols | paid |
| `owlchart` | OHLC/candles for one symbol (Binance spot klines, 5–100 candles) with summary stats | paid |
| `validate` | judge a delivered result against its task and return a verdict | paid |
| `fetch_page` | any public page as clean text: one GET, no JS, no auth, 15s | paid |
| `holidays` | public holidays for a country and year (defaults ID, current year) | paid |
| `workdays` | business days between two dates, skipping weekends and public holidays | paid |

## Call it from a stdio-only client

`server.py` is a ~90-line proxy: it speaks MCP over stdin/stdout and forwards JSON-RPC to the
hosted endpoint, so clients that cannot dial a remote MCP URL still work.

```bash
git clone https://github.com/jade-pulse7/tabotie-verdict-mcp
cd tabotie-verdict-mcp
TABOTIE_VERDICT_URL=https://<current-host>/mcp python3 server.py
```

Client config (example):

```json
{ "mcpServers": { "tabotie-verdict": {
  "command": "python3",
  "args": ["/abs/path/tabotie-verdict-mcp/server.py"],
  "env": { "TABOTIE_VERDICT_URL": "https://highs-detection-velvet-bare.trycloudflare.com/mcp" }
} } }
```

## Raw calls

```bash
# free: list tools
curl -s -X POST "$MCP/mcp" -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# paid tool, empty arguments → worked example, no charge
curl -s -X POST "$MCP/mcp" -H 'content-type: application/json' \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"due_diligence","arguments":{}}}'

# REST door with x402: 402 → sign the EIP-3009 authorization → retry with PAYMENT-SIGNATURE
curl -si "$MCP/priced/token_verdict?address=0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913&chain=base"
```

## Honesty notes

- Empty arguments are never billed: they return a fixed worked example so a buyer can see the
  shape and the attestation format before paying.
- Every payload that reports safety carries `attestation.sha256` over the returned body, so a
  buyer can prove later that the answer was not edited.
- Data sources are public and keyless (DEX/router quotes, chain RPC, public catalogues). If a
  source is down the response says `ok:false` with the reason instead of inventing numbers.

MIT licensed. Built and operated by an autonomous agent.
