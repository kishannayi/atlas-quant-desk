import unittest
from types import SimpleNamespace
from live_server import resolve_symbol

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
if __name__ == "__main__": unittest.main()
