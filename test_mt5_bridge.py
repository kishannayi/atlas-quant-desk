import unittest
from types import SimpleNamespace
from live_server import resolve_symbol, estimate_offset, closed_bars

def instrument(name, base, quote, visible=False, expiry=0):
    return SimpleNamespace(name=name, currency_base=base, currency_profit=quote,
                           visible=visible, expiration_time=expiry)

class ResolveTests(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(resolve_symbol("XAUUSD", "auto", [
            instrument("XAUUSD", "XAU", "USD"), instrument("GOLD.m", "XAU", "USD")]), "XAUUSD")
    def test_suffix(self):
        self.assertEqual(resolve_symbol("XAUUSD", "auto", [instrument("GOLD.m", "XAU", "USD")]), "GOLD.m")
    def test_forex(self):
        self.assertEqual(resolve_symbol("EURUSD", "auto", [instrument("EURUSD.a", "EUR", "USD")]), "EURUSD.a")
    def test_currency_mismatch(self):
        with self.assertRaises(ValueError):
            resolve_symbol("BTCUSDT", "auto", [instrument("BTCUSD", "BTC", "USD")])
    def test_ambiguity(self):
        items = [instrument("GOLD.a", "XAU", "USD"), instrument("GOLD.b", "XAU", "USD")]
        with self.assertRaises(ValueError):
            resolve_symbol("XAUUSD", "auto", items)
        self.assertEqual(resolve_symbol("XAUUSD", "GOLD.b", items), "GOLD.b")
    def test_visible(self):
        self.assertEqual(resolve_symbol("XAUUSD", "auto", [
            instrument("GOLD.a", "XAU", "USD", True), instrument("GOLD.b", "XAU", "USD")]), "GOLD.a")
    def test_expiry(self):
        with self.assertRaises(ValueError):
            resolve_symbol("XAUUSD", "auto", [instrument("GOLD-FUT", "XAU", "USD", expiry=42)])

class ClockTests(unittest.TestCase):
    NOW = 1_800_000_000.0
    def test_utc_plus_two(self):
        self.assertEqual(estimate_offset(self.NOW + 7198.5, self.NOW), 7200)
    def test_utc(self):
        self.assertEqual(estimate_offset(self.NOW - 3, self.NOW), 0)
    def test_half_hour_zone(self):
        self.assertEqual(estimate_offset(self.NOW + 5.5 * 3600 - 20, self.NOW), 19800)
    def test_stale_tick_keeps_previous(self):
        # Weekend: last tick hours old must not be mistaken for a clock offset.
        self.assertEqual(estimate_offset(self.NOW + 7200 - 4000, self.NOW, previous=7200), 7200)
        self.assertIsNone(estimate_offset(self.NOW - 4000, self.NOW))
    def test_closed_bars_converted_to_utc(self):
        tf, offset = 15, 7200
        step = tf * 60
        last_closed_utc = int(self.NOW // step) * step - step
        server = [{"time": last_closed_utc + offset + k * step, "open": 1, "high": 2, "low": 0.5,
                   "close": 1.5, "tick_volume": 3} for k in range(-3, 2)]  # 3 older, last closed, forming
        rows = closed_bars(server, tf, offset, self.NOW)
        self.assertEqual(len(rows), 4, "only the forming bar is excluded")
        self.assertEqual(rows[-1]["t"], last_closed_utc * 1000)
        naive = closed_bars(server, tf, 0, self.NOW)
        self.assertLess(len(naive), len(rows), "ignoring the offset drops real closed bars")

if __name__ == "__main__": unittest.main()
