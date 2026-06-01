import unittest
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
    ValidationError
)

class TestValidators(unittest.TestCase):

    def test_validate_symbol_valid(self):
        self.assertEqual(validate_symbol("btcusdt"), "BTCUSDT")
        self.assertEqual(validate_symbol(" ETHUSDT  "), "ETHUSDT")
        self.assertEqual(validate_symbol("1000SHIBUSDT"), "1000SHIBUSDT")

    def test_validate_symbol_invalid(self):
        with self.assertRaises(ValidationError):
            validate_symbol("")
        with self.assertRaises(ValidationError):
            validate_symbol("BTC-USDT")  # Contains hyphens
        with self.assertRaises(ValidationError):
            validate_symbol("B")         # Too short
        with self.assertRaises(ValidationError):
            validate_symbol("BTCUSD_LONGER_THAN_TWELVE") # Too long

    def test_validate_side_valid(self):
        self.assertEqual(validate_side("buy"), "BUY")
        self.assertEqual(validate_side("  SELL  "), "SELL")

    def test_validate_side_invalid(self):
        with self.assertRaises(ValidationError):
            validate_side("HOLD")
        with self.assertRaises(ValidationError):
            validate_side("")

    def test_validate_type_valid(self):
        self.assertEqual(validate_type("market"), "MARKET")
        self.assertEqual(validate_type("limit"), "LIMIT")
        self.assertEqual(validate_type("stop_market"), "STOP_MARKET")

    def test_validate_type_invalid(self):
        with self.assertRaises(ValidationError):
            validate_type("STOP_LIMIT")
        with self.assertRaises(ValidationError):
            validate_type("TRAILING_STOP")

    def test_validate_quantity_valid(self):
        self.assertEqual(validate_quantity("0.001"), 0.001)
        self.assertEqual(validate_quantity(1.5), 1.5)

    def test_validate_quantity_invalid(self):
        with self.assertRaises(ValidationError):
            validate_quantity("-0.1")
        with self.assertRaises(ValidationError):
            validate_quantity(0)
        with self.assertRaises(ValidationError):
            validate_quantity("invalid_num")
        with self.assertRaises(ValidationError):
            validate_quantity(None)

    def test_validate_price_limit_order(self):
        # Limit order requires valid price
        self.assertEqual(validate_price("60000.5", "LIMIT"), 60000.5)
        self.assertEqual(validate_price(0.01, "limit"), 0.01)

        with self.assertRaises(ValidationError):
            validate_price(None, "LIMIT")
        with self.assertRaises(ValidationError):
            validate_price("", "LIMIT")
        with self.assertRaises(ValidationError):
            validate_price("-5", "LIMIT")
        with self.assertRaises(ValidationError):
            validate_price("abc", "LIMIT")

    def test_validate_price_non_limit(self):
        # Market order ignores or returns None for price
        self.assertIsNone(validate_price("60000.5", "MARKET"))
        self.assertIsNone(validate_price(None, "MARKET"))

    def test_validate_stop_price_stop_market_order(self):
        # STOP_MARKET requires valid stop price
        self.assertEqual(validate_stop_price("58000", "STOP_MARKET"), 58000.0)
        self.assertEqual(validate_stop_price(0.1, "STOP_MARKET"), 0.1)

        with self.assertRaises(ValidationError):
            validate_stop_price(None, "STOP_MARKET")
        with self.assertRaises(ValidationError):
            validate_stop_price("", "STOP_MARKET")
        with self.assertRaises(ValidationError):
            validate_stop_price("-1", "STOP_MARKET")

    def test_validate_stop_price_non_stop(self):
        self.assertIsNone(validate_stop_price("58000", "LIMIT"))
        self.assertIsNone(validate_stop_price(None, "LIMIT"))

if __name__ == '__main__':
    unittest.main()
