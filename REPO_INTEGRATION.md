# Existing-component integration matrix

These roles are chosen from the user's 25-repo installation manifest, not verified installations. Atlas V1 implements a standalone JavaScript engine, local CSV import, optional CCXT and MetaTrader5 Python export and an inventory probe. The missing installations cannot be used directly in this workspace.

| Repository | Intended role | V1 status |
|---|---|---|
| Freqtrade | Crypto paper-only strategy benchmark | Planned, not connected |
| CCXT | Public crypto candle ingestion | Optional read-only export implemented, not tested against an exchange |
| Nautilus Trader | Event-driven execution simulation / adapter parity | Planned |
| Lean | Multi-asset historical validation | Planned |
| vectorbt | Batch parameter exploration with nested chronological validation | Planned |
| backtesting.py | Independent engine comparison | Planned |
| Financial Services | Fundamental and macro reporting | Planned for contextual research only |
| Claude trading skills | Backtest audit, data quality, exposure, calendar methodology | Design roles mapped only |
| Day Trader Skill | Setup, entry, exit, risk and journal roles | Design roles mapped only |
| Jane Street Agent Skills | Educational review / research explanations | Optional, not connected |
| 51bodila CLAUDE.md | Source review process | Not imported |
| Quant Trading Math | Independent verification of return, position sizing, volatility formulas | V1 implements its own basic math; no source imported |
| EDGAR Tools | Stock fundamentals/filings, not intraday Gold | Optional only |
| TradingAgents | News / macro / opposing research arguments | Planned; LLM/data credentials required |
| AI Hedge Fund | Equity-related research, not core gold price rules | Optional only |
| LangAlpha | Financial research UI/agents | Planned |
| Kronos | Forecast feature, never authoritative signal | Planned; weights and calibrated validation required |
| Vibe-Trading | Natural-language research interface | Planned |
| RD-Agent | Offline factor research, leakage audit | Planned |
| Jesse | Crypto simulator cross-check | Planned |
| Kraken CLI | Exchange-specific market-data/paper adapter | Planned |
| Hummingbot | Market-making / arbitrage, separate strategy family | Not relevant to core XAUUSD |
| Alpaca MCP | Equity/crypto research data | Planned, not used for XAUUSD CFD |
| Oracle3 | Prediction-market context, separate strategy family | Not relevant to core XAUUSD |
| Replica Skill | Generic design/testing methods | Not used to copy an existing interface |

## Recommended next validation sequence
1. Run local probe and confirm installation paths/venvs.
2. Collect broker-specific completed historical Gold candles, check timestamps/gaps and data rights.
3. Compare Atlas signals with one independent simulator (backtesting.py or vectorbt), including realistic costs and instrument specification.
4. Evaluate fixed model on multiple unseen chronological windows; report all tested settings and datasets, trade count, costs, equity path, uncertainty and downside.
5. Add live-read-only quotes, calendar and macro filters only after source validation. Paper trade and monitor failure conditions independently.
6. Evaluate Kronos on past-only data against naive baselines before using any forecast; never disguise a forecast as a guaranteed price.
No unattended real orders or credentials in this project.
