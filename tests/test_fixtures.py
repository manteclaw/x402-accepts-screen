"""Run the dated fixture set (2027-01-01) against the screen.

Each fixture names its deciding field and the expected screen/select
result; this test asserts both the usable/blocked split and the
selection (or refusal, with the offered count).
"""
import json
import operator
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from x402_accepts_screen import NoUsableAccepts, screen_accepts, select_accept

FIXTURE_PATH = os.path.join(
    os.path.dirname(__file__), "..", "fixtures",
    "accepts-screen-fixtures-2027-01-01.json")
with open(FIXTURE_PATH) as f:
    FIXTURES = json.load(f)

OPS = {"==": operator.eq, "<=": operator.le, ">": operator.gt}


def make_predicate(spec):
    if spec is None:
        return None
    field, op, value = spec["field"], OPS[spec["op"]], spec["value"]

    def predicate(acc):
        cur = acc
        for part in field.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return False
            cur = cur[part]
        if field == "amount":
            cur = int(cur)
        return op(cur, value)

    return predicate


class FixtureTests(unittest.TestCase):
    def test_fixture_set_is_dated_and_synthetic(self):
        self.assertEqual(FIXTURES["date"], "2027-01-01")
        self.assertTrue(FIXTURES["synthetic"])
        self.assertGreaterEqual(len(FIXTURES["cases"]), 9)

    def test_each_case_names_deciding_field(self):
        for case in FIXTURES["cases"]:
            with self.subTest(case=case["id"]):
                self.assertTrue(case["deciding_field"].strip())
                self.assertIn(case["expected"]["outcome"],
                              ("selected", "refused"))

    def test_cases(self):
        for case in FIXTURES["cases"]:
            with self.subTest(case=case["id"]):
                accepts = case["accepts"]
                expected = case["expected"]
                usable, blocked = screen_accepts(accepts)
                self.assertEqual(
                    [next(i for i, x in enumerate(accepts) if x is a) for a in usable],
                    expected["usable_indices"])
                self.assertEqual(
                    [next(i for i, x in enumerate(accepts) if x is a) for a in blocked],
                    expected["blocked_indices"])
                predicate = make_predicate(case["predicate"])
                if expected["outcome"] == "selected":
                    chosen = select_accept(accepts, predicate=predicate)
                    self.assertIs(
                        chosen, accepts[expected["selected_index"]])
                else:
                    with self.assertRaises(NoUsableAccepts) as ctx:
                        select_accept(accepts, predicate=predicate)
                    self.assertEqual(ctx.exception.offered,
                                     expected["offered"])


if __name__ == "__main__":
    unittest.main()
