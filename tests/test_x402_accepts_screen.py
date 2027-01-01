import json, os, sys, unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from x402_accepts_screen import (NoUsableAccepts, filter_accepts, is_blocked,
                                 screen_accepts, select_accept)

FIXTURES = json.load(open(os.path.join(
    os.path.dirname(__file__), "..", "examples", "accepts.example.json")))


def acc(name=None):
    return {"scheme": "exact", "extra": ({"name": name} if name else {})}


class ScreenTests(unittest.TestCase):
    def test_blocked_name_case_and_whitespace_insensitive(self):
        self.assertTrue(is_blocked(acc("GatewayWalletBatched")))
        self.assertTrue(is_blocked(acc(" gatewaywalletbatched ")))
        self.assertFalse(is_blocked(acc("Example USD Coin")))

    def test_missing_extra_is_usable(self):
        self.assertFalse(is_blocked({"scheme": "exact"}))
        self.assertFalse(is_blocked(acc()))
        self.assertFalse(is_blocked({"extra": None}))

    def test_sdk_objects(self):
        blocked = SimpleNamespace(extra=SimpleNamespace(name="GatewayWalletBatched"))
        usable = SimpleNamespace(extra={"name": "Example USD Coin"})
        self.assertTrue(is_blocked(blocked))
        self.assertEqual(filter_accepts([blocked, usable]), [usable])

    def test_mixed_fixture_selects_usable(self):
        chosen = select_accept(FIXTURES["mixed"])
        self.assertEqual(chosen["extra"]["name"], "Example USD Coin")

    def test_blocked_only_fails_clearly(self):
        with self.assertRaises(NoUsableAccepts) as ctx:
            select_accept(FIXTURES["blocked_only"])
        self.assertEqual(ctx.exception.offered, 1)

    def test_empty_fails_clearly(self):
        with self.assertRaises(NoUsableAccepts) as ctx:
            select_accept(FIXTURES["empty"])
        self.assertEqual(ctx.exception.offered, 0)

    def test_predicate_applies_after_screen(self):
        cheap = dict(acc("Example USD Coin"), amount="100")
        dear = dict(acc("Example USD Coin"), amount="900")
        chosen = select_accept([acc("GatewayWalletBatched"), dear, cheap],
                               predicate=lambda a: int(a["amount"]) <= 500)
        self.assertIs(chosen, cheap)
        with self.assertRaises(NoUsableAccepts):
            select_accept([dear], predicate=lambda a: False)

    def test_custom_blocklist_by_capability(self):
        offers = [acc("BatchOnlyV2"), acc("Example USD Coin")]
        self.assertEqual(len(filter_accepts(offers)), 2)  # not blocked by default
        usable, blocked = screen_accepts(offers, blocked_names={"batchonlyv2"})
        self.assertEqual((len(usable), len(blocked)), (1, 1))

    def test_order_preserved(self):
        a, b = acc("A Coin"), acc("B Coin")
        self.assertEqual(filter_accepts([a, acc("GatewayWalletBatched"), b]), [a, b])


if __name__ == "__main__":
    unittest.main()
