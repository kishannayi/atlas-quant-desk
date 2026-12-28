"""Atlas read-only MT5 live OHLC bridge. Loopback only; never places orders."""
from __future__ import annotations
import argparse, json, math, sys, threading, time, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
PORT = 8765
GITHUB_ORIGIN = "https://kishannayi.github.io"
LOCK = threading.Lock()
SYMBOLS = ("XAUUSD", "BTCUSDT", "EURUSD")
PAIRS = {"XAUUSD": ("XAU", "USD"), "BTCUSDT": ("BTC", "USDT"), "EURUSD": ("EUR", "USD")}

def resolve_symbol(symbol, configured, available):
    """Match only the same base/quote pair; never guess across instruments."""
    base, quote = PAIRS[symbol]
    compatible = [i for i in available
                  if str(getattr(i, "currency_base", "")).upper() == base
                  and str(getattr(i, "currency_profit", "")).upper() == quote
                  and not getattr(i, "expiration_time", 0)]
    if configured != "auto":
        matches = [i for i in compatible if i.name == configured]
        if len(matches) == 1: return matches[0].name
        raise ValueError(f"{configured} is unavailable or not verified as {symbol}.")
    exact = [i for i in compatible if i.name.upper() == symbol]
    if len(exact) == 1: return exact[0].name
    candidates = compatible
    if len(candidates) == 1: return candidates[0].name
    if not candidates:
        raise ValueError(f"No verified {symbol} instrument on this broker.")
    visible = [i for i in candidates if getattr(i, "visible", False)]
    if len(visible) == 1: return visible[0].name
    raise ValueError(f"Multiple {symbol} symbols: {', '.join(i.name for i in candidates[:12])}. Set the exact symbol using the launcher argument.")

MAX_OFFSET = 14 * 3600

def estimate_offset(tick_seconds, now, previous=None):
    """Broker server clock minus UTC, rounded to 15 minutes.

    MT5 returns bar and tick times in the broker's server clock (often UTC+2/+3),
    not UTC. A tick is only trusted for this while it is recent; otherwise
    (market closed) the last offset learned from a live tick is kept."""
    if tick_seconds:
        diff = tick_seconds - now
        offset = int(round(diff / 900.0)) * 900
        if abs(offset) <= MAX_OFFSET and abs(diff - offset) <= 300:
            return offset
    return previous

def closed_bars(rates, tf, offset, now):
    """Convert server-clock bars to UTC milliseconds and drop the forming bar."""
    rows = []
    for r in rates:
        t = int(r["time"]) - offset
        if t + tf * 60 > now:
            continue
        rows.append({"t": t * 1000, "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]),
                     "c": float(r["close"]), "v": int(r["tick_volume"])})
    rows.sort(key=lambda r: r["t"])
    return rows

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold", default="auto", help="Exact MT5 Gold symbol or auto")
    parser.add_argument("--bitcoin", default="auto", help="Exact MT5 BTC/USDT symbol or auto; do not map a USD CFD to BTC/USDT")
    parser.add_argument("--forex", default="auto", help="Exact MT5 EUR/USD symbol or auto")
    parser.add_argument("--terminal", help="Optional MT5 terminal executable path")
    parser.add_argument("--allow-github", action="store_true", help="Allow the user's GitHub Pages origin to read the local bridge")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--server-utc-offset", type=float, default=None,
                        help="Broker server clock offset from UTC in hours (auto-detected from live ticks if omitted)")
    args = parser.parse_args()
    try:
        import MetaTrader5 as mt5
    except ImportError:
        sys.exit("MetaTrader5 is not installed in this Python interpreter. Use your MT5 Python environment on Windows.")
    opts = {"path":args.terminal} if args.terminal else {}
    if not mt5.initialize(**opts):
        sys.exit(f"MT5 initialization failed: {mt5.last_error()}. Open your connected terminal first.")
    frames={15:mt5.TIMEFRAME_M15,60:mt5.TIMEFRAME_H1,240:mt5.TIMEFRAME_H4}
    names=dict(zip(SYMBOLS,(args.gold,args.bitcoin,args.forex)))
    origin_set={f"http://127.0.0.1:{PORT}",f"http://localhost:{PORT}"}
    if args.allow_github:
        origin_set.add(GITHUB_ORIGIN)
    clock = {"offset": int(args.server_utc_offset * 3600) if args.server_utc_offset is not None else None,
             "fixed": args.server_utc_offset is not None}

    def server_offset(tick):
        if clock["fixed"]:
            return clock["offset"]
        seconds = (tick.time_msc / 1000.0) if tick and tick.time_msc else (tick.time if tick else 0)
        clock["offset"] = estimate_offset(seconds, time.time(), clock["offset"])
        return clock["offset"]

    def candles(symbol, tf):
        # Only read market data; no order functions, balance or account info.
        with LOCK:
            terminal = mt5.terminal_info()
            if terminal is None or not terminal.connected:
                raise ValueError("MT5 is not connected to its broker. Log in and check the connection.")
            available = mt5.symbols_get()
            if not available:
                raise ValueError("MT5 has not returned the broker instrument list.")
            broker = resolve_symbol(symbol, names[symbol], available)
            if not mt5.symbol_select(broker, True):
                raise ValueError(f"{broker} not available. Set the exact Market Watch symbol in launcher arguments.")
            tick=mt5.symbol_info_tick(broker)
            offset=server_offset(tick)
            if offset is None:
                raise ValueError("Broker server clock offset unknown (market closed, no live tick yet). Retry when the market is open or pass --server-utc-offset.")
            rows=[]
            for attempt in range(3):
                rates=mt5.copy_rates_from_pos(broker,frames[tf],0,2001)
                if rates is None:
                    raise ValueError("MT5 candle data unavailable; check terminal connectivity and history.")
                now=time.time()
                rows=closed_bars(rates,tf,offset,now)
                # The first request for a symbol/timeframe can return an outdated cache while
                # the terminal downloads history. Give it a moment, then re-read.
                if rows and now-(rows[-1]["t"]/1000+tf*60) <= (tf+3)*60: break
                if attempt<2: time.sleep(1.5)
        if len(rows)<100:
            raise ValueError(f"Only {len(rows)} closed candles returned. Load more broker history.")
        quote=None
        if tick:
            bid,ask=float(tick.bid),float(tick.ask)
            if math.isfinite(bid) and math.isfinite(ask) and min(bid, ask)>0:
                quote={"price":(bid+ask)/2,"t":int(tick.time_msc or tick.time*1000)-offset*1000}
        return {"symbol":symbol,"brokerSymbol":broker,"base":tf,"bars":rows,"quote":quote,"serverUtcOffsetSec":offset}

    def status():
        # Connection health only: terminal state and instrument mapping. No account or order data.
        with LOCK:
            terminal=mt5.terminal_info()
            available=mt5.symbols_get() or []
            info={"connected":bool(terminal and terminal.connected),
                  "broker":getattr(terminal,"company",None),"symbolsAvailable":len(available),
                  "readOnly":True,"instruments":{}}
            for symbol in SYMBOLS:
                try:
                    broker=resolve_symbol(symbol,names[symbol],available)
                    mt5.symbol_select(broker,True)
                    server_offset(mt5.symbol_info_tick(broker))
                    info["instruments"][symbol]={"brokerSymbol":broker}
                except ValueError as e:
                    info["instruments"][symbol]={"error":str(e)}
            info["serverUtcOffsetSec"]=clock["offset"]
        return info

    class Handler(BaseHTTPRequestHandler):
        def allowed(self):
            origin=self.headers.get("Origin")
            return not origin or origin in origin_set
        def common(self):
            origin=self.headers.get("Origin")
            if origin in origin_set:
                self.send_header("Access-Control-Allow-Origin",origin)
                self.send_header("Vary","Origin")
                self.send_header("Access-Control-Allow-Methods","GET, OPTIONS")
                self.send_header("Access-Control-Allow-Private-Network","true")
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
        def respond(self,status,body,mime="application/json"):
            data=body if isinstance(body,bytes) else json.dumps(body,allow_nan=False).encode()
            self.send_response(status);self.common()
            self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
        def do_OPTIONS(self):
            if not self.allowed():self.respond(403,{"error":"Origin not allowed"});return
            self.send_response(204);self.common();self.end_headers()
        def do_GET(self):
            if not self.allowed():self.respond(403,{"error":"Origin not allowed"});return
            parsed=urlparse(self.path)
            if parsed.path=="/favicon.ico":
                self.send_response(204);self.common();self.end_headers();return
            if parsed.path in ("/","/index.html"):
                html=ROOT/"Atlas_Quant_Desk.html"
                if not html.exists(): self.respond(404,{"error":"Dashboard HTML missing"});return
                # Mark only the HTML actually served by this bridge. Static GitHub
                # Pages remains unmarked, so no remote API origin is guessed.
                document=html.read_bytes().replace(b'<meta name="atlas-bridge" content="off">',b'<meta name="atlas-bridge" content="on">',1)
                self.respond(200,document,"text/html; charset=utf-8");return
            if parsed.path=="/api/status":
                try: self.respond(200,status())
                except Exception as e: self.respond(503,{"error":str(e)})
                return
            if parsed.path!="/api/candles": self.respond(404,{"error":"Not found"});return
            try:
                q=parse_qs(parsed.query)
                symbol=q.get("symbol",[""])[0];tf=int(q.get("tf",["0"])[0])
                if symbol not in names or tf not in frames: raise ValueError("Unsupported instrument or timeframe")
                self.respond(200,candles(symbol,tf))
            except Exception as e:
                self.respond(503,{"error":str(e)})
    server=ThreadingHTTPServer(("127.0.0.1",PORT),Handler)
    print(f"Read-only Atlas broker bridge running: http://127.0.0.1:{PORT}/")
    print("Select MT5 · PC bridge and connect. No account data or order endpoints.")
    if args.allow_github: print("GitHub origin allowed; browser may request local network access.")
    if not args.no_browser: webbrowser.open(f"http://127.0.0.1:{PORT}/")
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close();mt5.shutdown()
if __name__=="__main__":main()
