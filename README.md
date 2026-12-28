# Atlas Quant Desk 1.0 — Independent research terminal

## Start on Windows 11
1. Extract the ZIP to an ordinary local folder (e.g. Documents/AtlasQuantDesk).
2. Double-click `START_ATLAS.bat`, or open `Atlas_Quant_Desk.html` in Edge/Chrome.
3. No installation, account, API key, Python or internet is needed for the built-in demonstration.
4. The default Gold demonstration intentionally ends near a pending SELL setup so you can inspect the **illustrative** entry, stop, targets and replay. It uses deterministic synthetic, not market, candles.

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
The HTML doesn't connect to a broker itself. You can import the following CSV columns:
`timestamp,open,high,low,close,volume` (volume optional). Use UTC candle opening timestamps and only completed candles. Select the intended instrument first, then import. 1/5/15/30/60/240 minute source bars supported; only compatible aggregation timeframes are enabled. Higher timeframe buckets must contain all constituent candles. Missing history may prevent regime warmup; ideally use thousands of 15m bars. A symbol with custom broker precision can display rounded prices.

### MT5 Gold export (Windows; optional)
Use the Python interpreter where MetaTrader5 is already installed. Open your terminal with a connected demo account and confirm the exact symbol in Market Watch (XAUUSD, GOLD, XAUUSDm etc.). Read-only bridge:

```bat
python bridge.py mt5 --symbol XAUUSD --timeframe M15 --bars 6000 --output gold_data.csv
```

Select XAUUSD inside the desk, click Import OHLC CSV and choose gold_data.csv. The bridge excludes the current forming bar. It calls no order functionality. If MetaTrader5 isn't available, export CSV manually from your data provider instead. Keep checking for new closed bars by re-exporting and importing. No automated refresh is included.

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
Integration roles are specified in REPO_INTEGRATION.md; only the built-in engine and CSV bridge are implemented. The original installed directories described in the supplied manifest were not visible in this workspace. Remote agent workflows, economic calendar, real-time streaming, backtesting engine comparison and Kronos models are not wired. No LLM is required for V1; it is a deterministic rules engine. Do not use any claims of profitability from synthetic data.

## Validation
`node tests.js` tests 27 combinations (3 markets × 3 intervals × 3 strategies), causal-prefix invariance at all chart intervals, OHLC parsing, trade ordering, stop-priority behavior and accounting. `python -m py_compile bridge.py` verifies Python syntax. Actual MT5/CCXT exports need testing in your installed environment and market connectivity. The local browser executable was missing, so browser verification was unavailable in the file-building environment; open index.html or the GitHub Pages deployment when enabled.

## Source
- `engine.js` — deterministic indicators, signals, research execution and CSV validation.
- `app.js` — dashboard interaction, canvas chart and export.
- `index.template.html` — UI and styles.
- `build.py` — bundles engine/UI scripts into the standalone single HTML file.
- `bridge.py` — read-only export / environment discovery.
- `tests.js` — Node assertion tests.
