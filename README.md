# Meteora LP Risk Planner

A small planning tool for Solana liquidity providers. It uses CoinGecko pool data for Meteora pools to compare estimated fee income against impermanent loss, so the risk is visible before any capital is committed. It does not promise profit and it never touches a wallet.

Status: pool list, pool detail, fee vs impermanent loss simulator, screenshots, this README, and the recorded demo video are done (12 Dec 2026), with a simple minimal light UI redesign the same day.

## What it does

1. Lists Meteora pools on Solana from CoinGecko, searchable and sortable by volume, reserve, and price change.
2. Shows one pool in detail: pair, pool address, price, reserve, 24 hour volume, transactions, pool age, and daily price history. Every screen shows its data source endpoint and the time the data was fetched, so each number can be traced.
3. Simulates a position from capital, planned range width, duration, and a user chosen fee tier scenario. Reserve and 24h volume are copied from the selected CoinGecko pool. Output is estimated fees, impermanent loss at price moves from -75% to +100% including bad scenarios, net versus holding, and days of fees needed to cover impermanent loss. Scenarios outside the planned range are flagged, and a volume spike warning appears when 24h volume is more than 10x reserve or estimated fees exceed capital, because spikes fade and flat volume is a best case assumption.
4. Labels risk plainly: pool data changes, the fee tier is a user assumption, and results are not a profit promise. Values the API does not return are shown as missing, never filled in.

Out of scope: wallet connection, live transactions, automatic LP, buy signals, and guaranteed APY claims.

## How CoinGecko API is used

CoinGecko is the core data source. The app reads the Solana pool megafilter for the Meteora, Meteora DAMM v2, and Meteora DLMM DEX ids (`meteora`, `meteora-damm-v2`, `meteora-dlmm-pro`), single pool detail, and daily OHLCV. Reserve, volume, price, price change, transactions, FDV, and price history all come from CoinGecko.

One honest limitation: the pool fee percentage field came back empty for the Meteora pools checked during development, so the fee tier in the simulator is a scenario the user picks and is labelled as an assumption in the interface. It is never presented as an API value.

Data attribution: pool data by CoinGecko.

## How Solana is used

The planner is built for Solana liquidity provision. Every pool shown is a Meteora pool on Solana, identified by its Solana pool address, and the simulator models a Solana LP position against that pool data. No transaction is sent and no wallet is connected, by design, because this is a planning and risk tool.

## Simulator model and limitations

- Your pool share is capital divided by reserve plus capital.
- Estimated fees are 24h volume times your fee tier assumption times your share times days. That assumes volume stays flat, and it will not, so the app warns when 24h volume is more than 10x reserve or estimated fees exceed capital.
- Impermanent loss uses the full range constant product formula, IL = 2√r ÷ (1 + r) − 1, where r is the price ratio versus entry. Example check: $1,000 capital at a −75% price move gives −$125 of impermanent loss before fees.
- A concentrated DLMM position can lose more than this baseline and earns no fees while price sits outside the planned range, so scenarios beyond the range are flagged in the table.
- Net versus holding is estimated fees plus impermanent loss, before gas and swap costs. It is a scenario, not a profit promise and not a guaranteed APY.
- Values the API does not return, including the pool fee percentage for the Meteora pools checked, are shown as missing and never filled in. Empty or invalid simulator inputs are rejected as missing instead of being guessed.

## Setup

Requires Python 3 only, no packages to install.

1. Copy `.env.example` to `.env` and replace the placeholder with your own CoinGecko API key. Never commit a real key; `.env` is listed in `.gitignore`.
2. Run `python3 server.py`
3. Open http://127.0.0.1:8000

Optional: set `PORT` in `.env` to use a different local port. The key stays on the server side; the browser only talks to the local `/api/...` routes. Without a key the app still opens and shows a clear error state instead of invented data.

## Screenshots

Retaken 12 Dec 2026 after the minimal UI redesign, with live CoinGecko pool data; each screen shows a short source label and fetch time, with the full endpoint in the hover tooltip.

![Meteora pool list on Solana, sorted by 24h volume](screenshots/01-pool-list.png)

![Pool detail with reserve, volume, transactions, FDV, missing pool fee percentage, and daily OHLCV](screenshots/02-pool-detail.png)

![Fee vs impermanent loss simulator with volume spike warning and bad price scenarios](screenshots/03-fee-vs-il-simulator.png)

![Honest error state when no CoinGecko API key is configured](screenshots/04-api-error-state.png)
