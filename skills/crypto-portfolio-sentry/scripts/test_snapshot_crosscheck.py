#!/usr/bin/env python3
"""Offline tests for the snapshot cross-check rules folded in from crypto-portfolio."""

from __future__ import annotations

import unittest

import zerion_positions as z


def pos(pid, symbol, ptype="wallet", protocol=None, value=1.0, qty=1.0, mint=None):
    attrs = {
        "position_type": ptype,
        "fungible_info": {"symbol": symbol, "implementations": []},
        "quantity": {"float": qty},
        "value": value,
    }
    if protocol:
        attrs["protocol"] = protocol
        attrs["name"] = protocol + " pool"
    if mint:
        attrs["fungible_info"]["implementations"] = [
            {"chain_id": "solana", "address": mint}
        ]
    return {"id": pid, "attributes": attrs}


class UnionAndReceiptTests(unittest.TestCase):
    def test_two_fetches_union_by_id(self):
        first = [pos("a", "USDC"), pos("b", "MORPHO", value=2)]
        second = [pos("b", "MORPHO", value=3), pos("c", "OP")]
        merged = z.union_by_id(first, second)
        by_id = {p["id"]: p for p in merged}
        self.assertEqual(set(by_id), {"a", "b", "c"})
        self.assertEqual(by_id["b"]["attributes"]["value"], 3)

    def test_receipt_dropped_when_protocol_position_exists(self):
        rows = z.rows_from_zerion([
            pos("maple", "syrupUSDC", ptype="deposit", protocol="Maple", value=9000, qty=7500),
            pos("wallet", "syrupUSDC", ptype="wallet", value=9200, qty=7600),
            pos("usdc", "USDC", value=10, qty=10),
        ], "evm", "W1")
        assets = [r["asset"] for r in rows]
        self.assertEqual(assets.count("syrupUSDC"), 1)
        maple = next(r for r in rows if r["protocol"] == "Maple")
        self.assertEqual(maple["usd_value"], 9000)
        self.assertNotIn("receipt token", maple["note"])

    def test_receipt_relabeled_when_it_is_the_only_row(self):
        rows = z.rows_from_zerion([
            pos("wallet", "sUSDe", ptype="wallet", value=100, qty=80),
        ], "evm", "W1")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["protocol"], "Ethena")
        self.assertEqual(rows[0]["type"], "Staked")
        self.assertIn("receipt token", rows[0]["note"])

    def test_jupiter_fills_only_unpriced_solana_rows(self):
        rows = z.rows_from_zerion([
            pos("frag", "fragSOL", value=None, qty=2, mint="FRAGmint"),
            pos("usdc", "USDC", value=5, qty=5, mint="USDCmint"),
        ], "solana", "S1")
        z.apply_jupiter_prices(rows, {"FRAGmint": 1.5})
        frag = next(r for r in rows if r["asset"] == "fragSOL")
        usdc = next(r for r in rows if r["asset"] == "USDC")
        self.assertEqual(frag["usd_value"], 3.0)
        self.assertIn("Jupiter", frag["note"])
        self.assertEqual(usdc["usd_value"], 5)
        self.assertNotIn("_mint", frag)
        prices = z.parse_jupiter_prices({"FRAGmint": {"usdPrice": 1.5}, "nope": {}})
        self.assertEqual(prices, {"FRAGmint": 1.5})


class PriceRuleTests(unittest.TestCase):
    def test_ton_price_over_5_percent_uses_tonapi(self):
        price, note = z.pick_ton_price(1.08, 1.00)
        self.assertEqual(price, 1.00)
        self.assertIn("TonAPI", note)
        price, note = z.pick_ton_price(1.02, 1.00)
        self.assertEqual(price, 1.02)
        self.assertEqual(note, "")
        price, note = z.pick_ton_price(None, None)
        self.assertIsNone(price)

    def test_hl_spot_marks_use_pair_index_not_array_order(self):
        # universe[0] is index 2. Zipping ctxs[0] onto it would price UPUMP
        # off the index-0 market. ctxs[2] is the real UPUMP mark.
        meta = {
            "tokens": [
                {"index": 0, "name": "USDC"},
                {"index": 1, "name": "UPUMP"},
                {"index": 2, "name": "MAX"},
            ],
            "universe": [
                {"index": 2, "tokens": [1, 0]},
                {"index": 0, "tokens": [2, 0]},
            ],
        }
        ctxs = [
            {"markPx": "46800"},
            {"markPx": "1"},
            {"markPx": "0.02"},
        ]
        marks = z.hl_spot_marks(meta, ctxs)
        self.assertEqual(marks["UPUMP"], 0.02)
        self.assertEqual(marks["MAX"], 46800)
        zipped = {}
        tokens = {t["index"]: t["name"] for t in meta["tokens"]}
        for i, pair in enumerate(meta["universe"]):
            zipped[tokens[pair["tokens"][0]]] = float(ctxs[i]["markPx"])
        self.assertNotEqual(zipped["UPUMP"], marks["UPUMP"])


class FetchTests(unittest.TestCase):
    def test_live_fetch_unions_and_does_not_embed_the_key(self):
        calls = []

        def getter(url, headers):
            calls.append((url, headers["Authorization"]))
            if "zerion" in url:
                data = [{"id": "only-once", "attributes": {
                    "position_type": "wallet",
                    "fungible_info": {"symbol": "USDC"},
                    "quantity": {"float": 2},
                    "value": 2,
                }}]
                if len([c for c in calls if "zerion" in c[0]]) == 1:
                    data = data + [{"id": "flicker", "attributes": {
                        "position_type": "wallet",
                        "fungible_info": {"symbol": "OP"},
                        "quantity": {"float": 1},
                        "value": 1,
                    }}]
                return {"data": data}
            return {}

        import os
        os.environ["ZERION_API_KEY"] = "test-key-not-a-secret"
        try:
            rows = z.fetch_positions("L", "evm", "0xabc", get=getter, sleep=lambda _s: None)
        finally:
            del os.environ["ZERION_API_KEY"]
        self.assertEqual({r["asset"] for r in rows}, {"USDC", "OP"})
        self.assertTrue(all(h.startswith("Basic ") for _, h in calls))
        self.assertNotIn("test-key-not-a-secret", calls[0][1])
        self.assertIn("filter%5Bpositions%5D=no_filter", calls[0][0])


if __name__ == "__main__":
    unittest.main()
