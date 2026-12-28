"""Read-only data bridge and environment probe for Atlas Quant Desk.
No broker order calls, API credentials, installs or remote code execution."""
import argparse, csv, importlib.util, json, os, sys, time
from pathlib import Path
from datetime import datetime, timezone

REPOS = {
    "freqtrade":"freqtrade", "ccxt":"ccxt", "nautilus_trader":"nautilus_trader",
    "Lean":None, "vectorbt":"vectorbt", "backtesting.py":"backtesting",
    "financial-services":None, "claude-trading-skills":None, "day-trader-skill":None,
    "agent_skills":None, "CLAUDE.md-for-Opus-Sonnet-5.6":None,
    "quant-trading-math":None, "edgartools":"edgar", "TradingAgents":None,
    "ai-hedge-fund":None, "LangAlpha":"langalpha", "Kronos":None,
    "Vibe-Trading":None, "RD-Agent":"rdagent", "jesse":"jesse",
    "kraken-cli":None, "hummingbot":"hummingbot", "alpaca-mcp-server":None,
    "oracle3-prediction-market-agent":"oracle3", "replica-skill":None,
}

def available(module):
    try:
        return bool(module and importlib.util.find_spec(module))
    except (ImportError, ValueError):
        return False

def probe(root):
    root = Path(root).expanduser()
    paths = [root, root/"repos", root/"new-repos", root/"apps", Path.home()]
    report=[]
    for repo, module in REPOS.items():
        found = [str(p/repo) for p in paths if (p/repo).is_dir()]
        report.append({"repo":repo,"directory_found":found,"import_visible_in_current_python":available(module) if module else None})
    print(json.dumps({"python":sys.executable,"scan_roots":[str(x) for x in paths],"repos":report,"MetaTrader5_visible":available("MetaTrader5"),"note":"Directory detection is not a functional test. Other virtual environments are not imported."},indent=2))

def write(rows, output):
    if not rows:
        raise RuntimeError("No closed candles returned.")
    p=Path(output).expanduser()
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("w", newline="", encoding="utf-8") as f:
        writer=csv.writer(f)
        writer.writerow(["timestamp","open","high","low","close","volume"])
        writer.writerows(rows)
    print(f"Saved {len(rows)} closed candles -> {p.resolve()}")

def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat().replace("+00:00","Z")

def ccxt_data(a):
    try:
        import ccxt
    except ImportError as e:
        raise RuntimeError("CCXT not visible. Use the Python interpreter in your installed trading environment.") from e
    allowed={"kraken","binance","bybit","coinbase","okx"}
    if a.exchange not in allowed:
        raise RuntimeError(f"Supported public exchanges: {', '.join(sorted(allowed))}")
    ex=getattr(ccxt,a.exchange)({"enableRateLimit":True})
    duration=int(ex.parse_timeframe(a.timeframe))*1000
    now=ex.milliseconds()
    since=now-a.bars*duration
    seen={}
    for _ in range(min(30,(a.bars+199)//200+3)):
        batch=ex.fetch_ohlcv(a.symbol,a.timeframe,since=since,limit=min(a.bars,1000))
        if not batch:
            break
        for t,o,h,l,c,v in batch:
            if t+duration<=now:
                seen[t]=[iso(t/1000),o,h,l,c,v or 0]
        new=batch[-1][0]+duration
        if new<=since or new>=now-duration:
            break
        since=new
    write([seen[t] for t in sorted(seen)[-a.bars:]],a.output)

def mt5_data(a):
    try:
        import MetaTrader5 as mt5
    except ImportError as e:
        raise RuntimeError("MetaTrader5 Python package is not visible. Use your installed Windows MT5 Python environment.") from e
    frames={"M1":mt5.TIMEFRAME_M1,"M5":mt5.TIMEFRAME_M5,"M15":mt5.TIMEFRAME_M15,"M30":mt5.TIMEFRAME_M30,"H1":mt5.TIMEFRAME_H1,"H4":mt5.TIMEFRAME_H4}
    kwargs={}
    if a.terminal:
        kwargs["path"]=a.terminal
    if not mt5.initialize(**kwargs):
        raise RuntimeError(f"MT5 initialization failed: {mt5.last_error()}")
    try:
        if not mt5.symbol_select(a.symbol,True):
            raise RuntimeError(f"Symbol unavailable: {a.symbol}. Use the exact name from MT5 Market Watch.")
        # MT5 bar times are in the broker server clock, not UTC.
        from live_server import estimate_offset
        if a.server_utc_offset is not None:
            offset=int(a.server_utc_offset*3600)
        else:
            tick=mt5.symbol_info_tick(a.symbol)
            offset=estimate_offset((tick.time_msc/1000.0) if tick and tick.time_msc else (tick.time if tick else 0),time.time())
            if offset is None:
                raise RuntimeError("Cannot detect the broker server clock offset (no recent tick). Pass --server-utc-offset HOURS.")
        print(f"Broker server clock: UTC{offset/3600:+g}h; timestamps converted to UTC.")
        rates=mt5.copy_rates_from_pos(a.symbol,frames[a.timeframe],1,a.bars)
        if rates is None:
            raise RuntimeError(f"MT5 no data: {mt5.last_error()}")
        rows=[[iso(int(r["time"])-offset),float(r["open"]),float(r["high"]),float(r["low"]),float(r["close"]),int(r["tick_volume"])] for r in rates]
        write(rows,a.output)
    finally:
        mt5.shutdown()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    pr=sub.add_parser("probe")
    pr.add_argument("--root",default=os.getenv("ATLAS_TRADING_ROOT",str(Path.home()/"trading")))
    c=sub.add_parser("ccxt");c.add_argument("--exchange",default="kraken");c.add_argument("--symbol",default="BTC/USDT");c.add_argument("--timeframe",default="15m",choices=["1m","5m","15m","30m","1h","4h"]);c.add_argument("--bars",type=int,default=2000);c.add_argument("--output",default="market_data.csv")
    m=sub.add_parser("mt5");m.add_argument("--symbol",default="XAUUSD");m.add_argument("--timeframe",default="M15",choices=["M1","M5","M15","M30","H1","H4"]);m.add_argument("--bars",type=int,default=6000);m.add_argument("--terminal",default=None);m.add_argument("--output",default="gold_data.csv");m.add_argument("--server-utc-offset",type=float,default=None)
    a=parser.parse_args()
    if hasattr(a,"bars") and not (100<=a.bars<=100000):
        parser.error("--bars must be between 100 and 100000")
    try:
        {"probe":lambda:probe(a.root),"ccxt":lambda:ccxt_data(a),"mt5":lambda:mt5_data(a)}[a.command]()
    except Exception as e:
        print(f"ERROR: {e}",file=sys.stderr)
        return 1
    return 0
if __name__=="__main__":
    sys.exit(main())
