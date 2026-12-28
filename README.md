# Atlas Quant Desk 1.1 — Independent research terminal

## Start on Windows 11
1. Extract the ZIP to an ordinary local folder (e.g. Documents/AtlasQuantDesk).
2. Double-click `START_ATLAS.bat`, or open `Atlas_Quant_Desk.html` in Edge/Chrome.
3. No installation, account, API key, Python or internet is needed for the built-in demonstration.
4. Live mode starts by default. Explicitly choose Demo to view deterministic synthetic candles. No demo price is used for live analysis.

## Working model
- Choose XAUUSD, BTCUSDT or EURUSD, then 15m/1H/4H and a strategy.
- The chart marks prior 20-bar liquidity bands, EMA20, EMA50, setup diamonds, entries, stop-loss, TP1 guide and TP2 exit.
- Sweep hypothesis: previous 20 completed bars form liquidity extremes; a sweep and reclaim with candle direction, local EMA trend, closed higher-timeframe EMA50 regime and RSI filter creates a conditional order.
- Breakout hypothesis: confirmed close beyond the prior channel, same regime filters.
- Entry is beyond signal high/low by 0.1 ATR; SL beyond opposite extreme by 0.15 ATR and at least 1.1 ATR away; TP1 1R guide, full model exit TP2 2R (targets fixed to trigger, so gap-fill realized R differs).
- Entry triggers only after the setup candle closes. Order expires after 8 bars. In ambiguous OHLC bars the stop takes precedence; same-bar target after entry is not credited.
- The planner shows WAIT if no valid active order. Last setup jumps to an earlier accepted setup; replay moves through subsequent closed candles. This is not a forecast of what will definitely happen.
- One active order/position, default 0.5% modeled capital risk, adjustable costs, 2% daily closed-loss entry gate. Not a hard loss cap; gap losses and trading friction can exceed budget.
- Holdout is final 30% by chronology, starting flat; no automatic tuning. Chart event markers are the full historical research simulation. Holdout metrics count closed trades only, and drawdown is realized (not open-position mark to market).
- Trade planner size = modeled units, not broker lots. Actual CFD sizing needs broker tick value, contract size, margin and quote/account conversion.

## Real historical candles (read-only)
You can connect live providers as described below, or import historical CSV with these columns:
`timestamp,open,high,low,close,volume` (volume optional). Use UTC candle opening timestamps and only completed candles. Select the intended instrument first, then import. 1/5/15/30/60/240 minute source bars supported; only compatible aggregation timeframes are enabled. Higher timeframe buckets must contain all constituent candles. Missing history may prevent regime warmup; ideally use thousands of 15m bars. A symbol with custom broker precision can display rounded prices.

### MT5 Gold export (Windows; optional)
Use the Python interpreter where MetaTrader5 is already installed. Open your terminal with a connected demo account and confirm the exact symbol in Market Watch (XAUUSD, GOLD, XAUUSDm etc.). Read-only bridge:

```bat
python bridge.py mt5 --symbol XAUUSD --timeframe M15 --bars 6000 --output gold_data.csv
```

Select XAUUSD inside the desk, click Import OHLC CSV and choose gold_data.csv. The bridge excludes the current forming bar. It calls no order functionality. If MetaTrader5 isn't available, export CSV manually from your data provider instead. Keep checking for new closed bars by re-exporting and importing. The live MT5 bridge below automates read-only refresh.

### CCXT public crypto example
Use the interpreter in your installed CCXT environment. Exchange market availability and history limits vary:
```bat
python bridge.py ccxt --exchange kraken --symbol BTC/USDT --timeframe 15m --bars 2000 --output btc_data.csv
```
Then select BTCUSDT and import. Crypto exchange quotes are not XAUUSD data.

### Existing repo inventory
```bat
python bridge.py probe --root "C:\Users\YOUR_NAME\trading"
```
Change to your actual directory. Linux example: `python bridge.py probe --root /home/user/trading`.
This discovers all 25 repo directory names from the provided manifest and checks selected Python packages in the current interpreter. It does not import/run repos, activate venvs or validate credentials. It does not modify existing files. Run it from individual installed environments for visibility there.

## Architecture / roadmap
```
Read-only OHLC sources / CSV
    -> validation + closed-bar aggregation
    -> EMA / ATR / RSI / liquidity rules
    -> higher-timeframe regime gate
    -> conditional order lifecycle / risk sizing
    -> chart + chronological replay + holdout
    -> CSV journal
```
Integration roles are specified in REPO_INTEGRATION.md; only the built-in engine and CSV bridge are implemented. The original installed directories described in the supplied manifest were not visible in this workspace. Remote agent workflows, economic calendar, real-time streaming, backtesting engine comparison and Kronos models are not wired. The signal engine is deterministic; it is not a trained AI model. Do not use any claims of profitability from synthetic data.

## Validation
`node tests.js` tests 27 combinations (3 markets × 3 intervals × 3 strategies), causal-prefix invariance at all chart intervals, OHLC parsing, trade ordering, stop-priority behavior and accounting. `python -m py_compile bridge.py` verifies Python syntax. Actual MT5/CCXT exports and authenticated provider requests need testing in your installed environment and market connectivity. The local browser executable was missing, so browser verification was unavailable in the file-building environment; see delivered demo if published.

## Source
- `engine.js` — deterministic indicators, signals, research execution and CSV validation.
- `app.js` — dashboard interaction, canvas chart and export.
- `index.template.html` — UI and styles.
- `build.py` — bundles engine/UI scripts into the standalone single HTML file.
- `bridge.py` — read-only export / environment discovery.
- `tests.js` — Node assertion tests.

## V1.1 live market mode
Live is the default. Demo and CSV remain explicit research modes; they are never substituted for live candles. If a provider fails, the desk returns WAIT FOR DATA rather than fabricating signals.

- **Auto · public feeds:** Gold uses the Gold API XAU spot quote, which is quoted separately from candle prices and updates at roughly 30 seconds; it does not supply intraday OHLC. BTC/USDT receives actual Binance public spot candles, if available in your region/browser. EUR/USD requires a candle provider. No Gold crypto proxy is substituted.
- **Twelve Data:** Select the provider and enter a personal read-only market-data key (not a broker login or trade key) on the dashboard. The key stays in current page memory, is sent only to Twelve Data and is never committed, stored persistently or collected by Atlas. Verify the provider's entitlement for XAU/USD, EUR/USD and BTC/USDT; commodity intraday data can require an eligible subscription. Provider CORS or quota may affect access. The current timeframe requests real historical/recent closed candle bars; refreshes every two minutes while the page is visible.
- **MT5 broker (PC):** Extract the project or clone it, open connected MetaTrader 5 on Windows, use the Python interpreter where MetaTrader5 is installed, and run `START_MT5_LIVE.bat`. The app serves its own local page at http://127.0.0.1:8765 and auto-selects MT5. The launcher looks for the existing Python/MetaTrader5 installation and automatically identifies matching non-expiring broker instruments using base/quote metadata. It prefers the exact canonical ticker; ambiguous matches require an explicit override (e.g. `START_MT5_LIVE.bat --gold GOLD.m --forex EURUSD.a`). BTC/USDT differs from BTC/USD and is never substituted. Disconnected terminals are rejected. No packages are installed automatically. The bridge binds to loopback only, is read-only, and never reads account balances or sends orders. The optional GitHub Pages connection may require browser local-network permission; local dashboard is the reliable route on the same PC. It does not expose a public tunnel or allow a phone to reach your PC.
- **Broker server clock:** MT5 reports bar and tick times in the broker's server time zone (often UTC+2/UTC+3), not UTC. The bridge detects the offset from a live tick (rounded to 15 minutes) and converts every candle and quote to UTC, so the freshness gate and chart times are correct. When the market is closed and no live tick has been seen yet, it refuses rather than guess; pass `--server-utc-offset 2` (hours) to `START_MT5_LIVE.bat` or `bridge.py mt5` to set it explicitly. H4 candles keep the broker's own session boundaries. `http://127.0.0.1:8765/api/status` shows connection, broker name, symbol count, resolved instruments and the detected offset (no account data).
- Auto/BTC and MT5 candles update approximately every minute; Twelve Data candles update every two minutes; current forming candles are excluded. Data freshness is based on the newest closed bar's timestamp, not merely whether a request succeeds. Stale data, disconnects, unavailable symbols, and insufficient history can result in WAIT.
- **Live data, simulated trades:** the engine recomputes signals, risk and simulated historical metrics from genuine closed bars. It does not send broker orders. Quotes can differ from broker executable prices. Paper positions and metrics are not a real account balance or proof of profit.

Provider references: https://gold-api.com/faqs ; https://twelvedata.com/docs ; https://support.twelvedata.com/en/articles/5656039-how-to-get-historical-prices ; https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints .

MT5 connector unit tests: `python -m unittest test_mt5_bridge.py` covers exact and suffixed symbols, currency mismatch, ambiguity, expiring instruments, server-clock offset detection and UTC conversion of closed bars. These are fixture tests, not a live broker connection.


## Private mobile dashboard (optional)
GitHub Pages is static; selecting MT5 from a phone tries the phone's localhost, not your Windows PC. To view the same read-only broker feed on an authorized phone, use a private HTTPS reverse proxy to the existing PC bridge. For example, after installing and signing into Tailscale on the PC and phone, restrict tailnet access to intended devices, keep the bridge bound to 127.0.0.1:8765, and (from an administrator PowerShell) run:

```powershell
tailscale serve --bg http://127.0.0.1:8765
tailscale serve status
```

Open the private HTTPS URL printed by Serve on the phone, with Tailscale connected. Enable tailnet HTTPS when prompted. This bridge-served page automatically selects MT5 and requests the same-origin API. Do not use Funnel, public tunnels, router port forwarding, or publish broker credentials/data to GitHub. Keep MT5, the bridge, the PC network and the private VPN running. On a shared tailnet, verify access controls before enabling Serve. The GitHub Pages link remains the public frontend, not the mobile broker feed. See https://tailscale.com/docs/reference/tailscale-cli/serve .

## Use the same GitHub Pages web address with private MT5 data
After Tailscale Serve is configured as above and both devices are connected, open the existing GitHub Pages dashboard, choose **MT5 · Private web connection**, paste the HTTPS origin printed by `tailscale serve status` (only a clean device.tailnet.ts.net HTTPS origin), and press Connect / refresh. The origin is saved in this browser only; the bridge requests carry no broker credentials and no market data is written to GitHub. Keep `--allow-github` enabled (the launcher does this), which permits only the known GitHub Pages origin rather than wildcard CORS. Private tailnet access controls still apply; do not use Funnel. Some mobile browsers block cross-origin access to private addresses or ask for local-network permission. If the hosted UI cannot reach the private bridge, open the exact private HTTPS dashboard URL directly (same-origin) instead. For browser-only access without a PC/VPN, use an entitled Twelve Data market-data key; that is a different feed than Vantage. No actual remote broker connection can be claimed until it is verified from the intended client.
