"""The eight templates render missing readings without repeated placeholders."""
import unittest

from .liquidity_reporter import BUILDERS


class EmptyBulletinTests(unittest.TestCase):
    def test_empty_inputs(self):
        self.assertEqual(set(BUILDERS), set("usd eur gbp jpy chf nzd cad aud".split()))
        for currency, builder in BUILDERS.items():
            bulletin = builder({}, {}, {})
            for key in ("cb_message", "treasury_message"):
                with self.subTest(currency=currency, key=key):
                    for placeholder in ("sin dato (sin dato)", "sin dato sin dato",
                                        "sin dato · sin dato", "NZ$—", "—"):
                        self.assertNotIn(placeholder, bulletin[key])


if __name__ == "__main__":
    unittest.main()
