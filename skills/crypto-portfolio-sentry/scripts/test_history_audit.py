#!/usr/bin/env python3
"""Offline tests for the history audit.

Fixtures are generic. Figures for the missed-position reconciliation are
the public amounts from the Dec 2026 yield audit (AlienBase, Beefy CLM,
Stargate on Avalanche, Pearl/USDR, Silo, Morpho oevUSDC, the Merkl
Resolv compensation, TON, Solana). Wallet addresses here are synthetic —
owner addresses are not stored in this skill.
"""

from __future__ import annotations

import csv
import unittest
from datetime import datetime, timezone
from pathlib import Path

import history_audit as ha

W = "0x" + "aa" * 20
W2 = "0x" + "bb" * 20
EOA = "0x" + "cc" * 20
USDC = "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
USDBC = "0xd9aaec86b65d86f6a7b5b1b0c42ffa531710b6ca"
ETH_USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
POLY_USDC = "0x2791bca1f2de4661ed88a30c99a7a9449aa84174"
AVAX_USDC = "0xb97ef9ef8734c71904d8002f8b6bc66dd9c48a6e"
OP_USDC = "0x0b2c639c533813f4aa9d7837caf62653d097ff85"
ALIEN = "0xe6345a32ebf5e36a8fcc13610967127a67d077ef"
CLM_BASE = "0xc2bc4dfcc6757c7815ddb84d6f19e7e21d61f968"
CLM_OP = "0x450a5a7a65c9a6010f9f8b8d123ec8f99bfcbf95"
MOO_AVAX = "0x3c2131a02659343d68c211aaa686750be37d88c4"
PEARL = "0xd74b5df80347ce9c81b91864df6a50ffafe44aa5"
STARGATE = "0x1205f31718499dbf1fca446663b532ef87481fe1"
SILO_SHARE = "0x583912292928aa54244f2bb5422daf268e7be77f"
OEV = "0x68aea7b82df6ccdf76235d46445ed83f85f845a3"
EXM = "0x23479229e52ab6aad312d0b03df9f33b46753b5e"
NPM = "0xe62adb491707513ea98b957d9adb73d8d23e191c"
LZ = "0x3c2269811836af69497e5f486a85d7316753cf62"
USDR = "0x40379a439d4f6795b6fc9aa5687db461677a2dba"
STORM = "0:33e9e84d7cbefff0d23b395875420e3a1ecb82e241692be89c7ea2bd27716b77"
EVAA = "0:bcad466a47fa565750729565253cd073ca24d856804499090c2100d95c809f9e"
TON_USDT = "0:b113a994b5024a16719f69139328eb759596c38a25f59028b146fecdc3621dfe"
CUSDC = "CusdcMintGroundTruth11111111111111111111111"
CUSDS = "CusdsMintGroundTruth11111111111111111111111"
JL = "j14XLJZSVMcUYpAfajdZRpnfHUpJieZHS4aPektLWvh"
FRAG = "FRAGSEthVFL7fdqM8hxfxkfCZzUvmg21cqPJVvC1qdbo"
SOL_USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
SOL_USDS = "USDSwr9ApdHk5bvJKMjzff41FfuX8bSxdKcR81vTwcA"
HLP = "0xdfc24b077bc1425ad1dea75bcb6f8158e10df303"
REWARD_STG = "0x" + "11" * 20
REWARD_SILO = "0x" + "12" * 20
REWARD_AERO = "0x" + "13" * 20
STG_TOKEN = "0x" + "22" * 20
AERO_TOKEN = "0x" + "23" * 20


def ts(day: str) -> int:
    return int(datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())


def L(**kwargs) -> ha.LedgerRow:
    base = dict(
        chain="base", wallet=W, ts=ts("2024-01-01"), tx_hash="0x1",
        token_addr=USDC, symbol="USDC", direction="in", counterparty=EOA,
        amount=0.0, usd=0.0, is_stable=True, is_spam=False,
        counterparty_is_contract=True, campaign=None, decimals=6, amount_raw="0",
    )
    base.update(kwargs)
    if base["chain"] in ha.EVM_CHAINS or base["chain"] == "hyperliquid":
        base["wallet"] = base["wallet"].lower()
        base["token_addr"] = base["token_addr"].lower() if str(base["token_addr"]).startswith("0x") else base["token_addr"]
        base["counterparty"] = base["counterparty"].lower() if str(base["counterparty"]).startswith("0x") else base["counterparty"]
    return ha.LedgerRow(**base)


class FakeClient:
    def __init__(self, gets=None, posts=None):
        self.gets_routes = gets or []
        self.post_routes = posts or []
        self.urls = []

    def get(self, url):
        self.urls.append(url)
        for pred, resp in self.gets_routes:
            if pred(url):
                return resp
        return ha.HttpResponse(404, {})

    def post(self, url, payload):
        for pred, resp in self.post_routes:
            if pred(url, payload):
                return resp
        return ha.HttpResponse(404, {})


def v1_transfer(tx, token, value, frm, to, symbol="USDC", decimals="6", stamp="1700000000"):
    return {
        "hash": tx, "timeStamp": stamp, "from": frm, "to": to,
        "contractAddress": token, "value": value, "tokenSymbol": symbol,
        "tokenDecimal": decimals,
    }


class FetchTests(unittest.TestCase):
    def test_v1_paginates_and_repeated_page_is_truncation(self):
        page_size = 2
        page1 = [
            v1_transfer("0xa", USDC, "1000000", EOA, W),
            v1_transfer("0xb", USDC, "2000000", EOA, W),
        ]

        def route(url):
            if "action=tokentx" not in url:
                return None
            if "page=1" in url:
                return ha.HttpResponse(200, {"status": "1", "result": page1})
            if "page=2" in url:
                return ha.HttpResponse(200, {"status": "1", "result": list(page1)})
            return None

        client = FakeClient(gets=[(lambda url: True, None)])
        # predicate wrapper
        client.get = lambda url: route(url) or ha.HttpResponse(404, {})
        with self.assertRaises(ha.HistoryError) as caught:
            ha.fetch_blockscout_v1(client, "https://base.blockscout.com", W, page_size)
        self.assertEqual(caught.exception.kind, "truncated")

    def test_v1_walks_a_second_page_when_the_first_is_full(self):
        page1 = [v1_transfer("0xa", USDC, "1000000", EOA, W)]
        page2 = [v1_transfer("0xb", USDC, "1000000", EOA, W)]

        def get(url):
            if "page=1" in url:
                return ha.HttpResponse(200, {"status": "1", "result": page1})
            if "page=2" in url:
                return ha.HttpResponse(200, {"status": "1", "result": page2})
            if "page=3" in url:
                return ha.HttpResponse(200, {"status": "0", "message": "No transactions found", "result": []})
            return ha.HttpResponse(404, {})

        client = FakeClient()
        client.get = get
        rows = ha.fetch_blockscout_v1(client, "https://base.blockscout.com", W, page_size=1)
        self.assertEqual([r["hash"] for r in rows], ["0xa", "0xb"])

    def test_v2_follows_cursor_and_403_is_not_an_empty_wallet(self):
        def get(url):
            if url.endswith("type=ERC-20"):
                return ha.HttpResponse(200, {
                    "items": [{"tx_hash": "0xa"}],
                    "next_page_params": {"block_number": 1, "index": 1},
                })
            if "block_number=1" in url:
                return ha.HttpResponse(200, {"items": [{"tx_hash": "0xb"}], "next_page_params": None})
            return ha.HttpResponse(403, {})

        client = FakeClient()
        client.get = get
        items = ha.fetch_blockscout_v2(client, "https://base.blockscout.com", W)
        self.assertEqual([i["tx_hash"] for i in items], ["0xa", "0xb"])

        denied = FakeClient()
        denied.get = lambda url: ha.HttpResponse(403, {"message": "blocked"})
        with self.assertRaises(ha.HistoryError) as caught:
            ha.fetch_blockscout_v2(denied, "https://base.blockscout.com", W)
        self.assertEqual(caught.exception.kind, "denied")

    def test_fallback_prefers_the_fuller_source_and_discards_a_truncated_page(self):
        """Blockscout v1 repeats its only page (the old silent cap). Rabby has the rest."""
        only = [v1_transfer("0xshort", USDC, "1000000", EOA, W, stamp="1700000002")]

        def get(url):
            if "/api/v2/" in url:
                return ha.HttpResponse(403, {})
            if "action=tokentx" in url:
                return ha.HttpResponse(200, {"status": "1", "result": only})
            if "all_history_list" in url:
                if "start_time=" in url:
                    return ha.HttpResponse(200, {"history_list": [], "token_dict": {}})
                return ha.HttpResponse(200, {
                    "history_list": [
                        rabby_item("0xshort", 1700000002, receives=[(USDC, 1.0, EOA)]),
                        rabby_item("0xalien", 1692835200, sends=[(USDBC, 2999.25, ALIEN)],
                                   receives=[(ALIEN, 1.0, ALIEN)]),
                    ],
                    "token_dict": {
                        USDC: {"symbol": "USDC", "decimals": 6},
                        USDBC: {"symbol": "USDbC", "decimals": 6},
                        ALIEN: {"symbol": "mooAlienBase", "decimals": 18},
                    },
                })
            return ha.HttpResponse(404, {})

        # v1 page size 1 so the single-row page is "full" and page 2 repeats it.
        client = FakeClient()
        client.get = get
        # The repeated page: page=2 also returns `only` because the predicate
        # doesn't look at the page number. That raises truncated. Good.
        result = ha.fetch_evm_chains(W, ["base"], client, ha.load_registry(), page_size=1)["base"]
        self.assertTrue(result.complete)
        self.assertEqual(result.source, "rabby")
        hashes = {r.tx_hash for r in result.rows}
        self.assertIn("0xalien", hashes)
        self.assertTrue(any(e.kind == "truncated" for e in result.attempts))

    def test_all_sources_denied_is_incomplete_not_a_silent_empty(self):
        client = FakeClient()
        client.get = lambda url: ha.HttpResponse(403, {})
        result = ha.fetch_evm_chains(W, ["base"], client, ha.load_registry())["base"]
        self.assertFalse(result.complete)
        self.assertEqual(result.rows, [])

    def test_agreeing_empty_sources_are_a_real_empty_history(self):
        def get(url):
            if "/api/v2/" in url:
                return ha.HttpResponse(200, {"items": [], "next_page_params": None})
            if "action=tokentx" in url:
                return ha.HttpResponse(200, {"status": "0", "message": "No transactions found", "result": []})
            if "all_history_list" in url:
                return ha.HttpResponse(200, {"history_list": [], "token_dict": {}})
            return ha.HttpResponse(404, {})

        client = FakeClient()
        client.get = get
        result = ha.fetch_evm_chains(W, ["avalanche"], client, ha.load_registry())["avalanche"]
        self.assertTrue(result.complete)
        self.assertEqual(result.rows, [])

    def test_rabby_pagination_and_vault_price_is_not_a_nav(self):
        pages = {
            None: [
                rabby_item("0xnew", 300, receives=[(USDC, 5.0, EOA)]),
                rabby_item("0xmid", 200, receives=[(ALIEN, 2.0, ALIEN)], price=999),
            ],
            200: [rabby_item("0xold", 100, receives=[(USDC, 1.0, EOA)])],
        }

        def get(url):
            if "start_time=200" in url:
                batch = pages[200]
            elif "start_time=" in url:
                batch = []
            else:
                batch = pages[None]
            return ha.HttpResponse(200, {
                "history_list": batch,
                "token_dict": {
                    USDC: {"symbol": "USDC", "decimals": 6},
                    ALIEN: {"symbol": "mooAlien", "decimals": 18, "price": 999},
                },
            })

        client = FakeClient()
        client.get = get
        items, token_dict = ha.fetch_rabby_all(client, W, page_count=2)
        self.assertEqual([it["id"] for it in items], ["0xnew", "0xmid", "0xold"])
        rows = ha.normalize_rabby(items, token_dict, W, "base", ha.load_registry())
        alien = next(r for r in rows if r.token_addr == ALIEN)
        self.assertIsNone(alien.usd)
        usdc = [r for r in rows if r.is_stable]
        self.assertTrue(all(r.usd == r.amount for r in usdc))

    def test_ton_pagination_normalizes_usdt_symbol(self):
        def get(url):
            if "before_lt=" not in url:
                return ha.HttpResponse(200, {
                    "events": [
                        ton_event("e1", 1700000000, TON_USDT, "USD\u20ae", "UQ_test", STORM, "5000000"),
                        ton_event("e1b", 1700000001, TON_USDT, "USDT", "UQ_test", STORM, "1000000"),
                    ],
                    "next_from": "50",
                })
            return ha.HttpResponse(200, {
                "events": [ton_event("e2", 1700000100, TON_USDT, "USD\u20ae", STORM, "UQ_test", "2000000")],
            })

        client = FakeClient()
        client.get = get
        events = ha.fetch_ton_events(client, "UQ_test", limit=2)
        self.assertEqual([e["event_id"] for e in events], ["e1", "e1b", "e2"])
        rows = ha.normalize_ton_events(events, "UQ_test", ha.load_registry())
        self.assertTrue(all(r.symbol == "USDT" and r.is_stable for r in rows))
        self.assertEqual(sum(r.amount for r in rows if r.direction == "out"), 6.0)
        self.assertEqual(sum(r.amount for r in rows if r.direction == "in"), 2.0)

    def test_ton_full_page_without_cursor_is_truncated(self):
        client = FakeClient()
        client.get = lambda url: ha.HttpResponse(200, {
            "events": [ton_event(f"e{i}", i, TON_USDT, "USDT", "UQ_test", STORM, "1") for i in range(2)],
        })
        with self.assertRaises(ha.HistoryError) as caught:
            ha.fetch_ton_events(client, "UQ_test", limit=2)
        self.assertEqual(caught.exception.kind, "truncated")

    def test_solana_signature_pagination_and_balance_delta(self):
        pages = []

        def post(url, payload):
            before = payload["params"][1].get("before")
            if before is None:
                return ha.HttpResponse(200, {"result": [
                    {"signature": "sigA"}, {"signature": "sigB"},
                ]})
            if before == "sigB":
                return ha.HttpResponse(200, {"result": [{"signature": "sigC"}]})
            return ha.HttpResponse(200, {"result": []})

        client = FakeClient()
        client.post = post
        sigs = ha.fetch_solana_signatures(client, "http://rpc", "WalletSol", limit=2)
        self.assertEqual([s["signature"] for s in sigs], ["sigA", "sigB", "sigC"])

        stuck = FakeClient()
        stuck.post = lambda url, payload: ha.HttpResponse(200, {"result": [{"signature": "sigA"}, {"signature": "sigB"}]})
        with self.assertRaises(ha.HistoryError) as caught:
            ha.fetch_solana_signatures(stuck, "http://rpc", "WalletSol", limit=2)
        self.assertEqual(caught.exception.kind, "truncated")

        tx = {
            "signature": "sig1",
            "blockTime": 1700000000,
            "meta": {
                "err": None,
                "preTokenBalances": [
                    bal("WalletSol", SOL_USDC, 100),
                    bal("ReserveSol", SOL_USDC, 0),
                    bal("WalletSol", CUSDC, 0),
                ],
                "postTokenBalances": [
                    bal("WalletSol", SOL_USDC, 74),
                    bal("ReserveSol", SOL_USDC, 26),
                    bal("WalletSol", CUSDC, 20),
                ],
            },
        }
        reg = ha.load_registry(extra={
            f"solana:{CUSDC}": {
                "protocol": "Solend (Save)", "vault": "cUSDC", "asset_type": "USDC lending",
                "role": "vault_receipt", "counts_in_yield": True,
            },
        })
        rows = ha.normalize_solana_tx(tx, "WalletSol", reg)
        usdc_out = next(r for r in rows if r.token_addr == SOL_USDC)
        self.assertEqual(usdc_out.direction, "out")
        self.assertEqual(usdc_out.amount, 26)
        self.assertTrue(usdc_out.is_stable)
        self.assertEqual(usdc_out.counterparty, "ReserveSol")
        share = next(r for r in rows if r.token_addr == CUSDC)
        self.assertEqual(share.direction, "in")


class LabelAndRewardTests(unittest.TestCase):
    def test_spam_regex_does_not_eat_reward_words(self):
        for symbol in ("Reward", "MERKL", "claim", "redeem", "STG", "mooAlienBase"):
            self.assertFalse(ha.is_spam_symbol(symbol), symbol)
        self.assertTrue(ha.is_spam_symbol("claim at https://scam.example"))
        self.assertTrue(ha.is_spam_symbol("airdrop.xyz"))
        self.assertTrue(ha.is_spam_symbol("free \u0422okens"))

    def test_address_wins_over_symbol_substring(self):
        reg = ha.load_registry()
        # The old labeler: symbol prefix moo/rcow → Beefy, yv → Yearn.
        self.assertEqual(_old_symbol_protocol("mooSiloUSDC"), "Beefy")
        self.assertEqual(_old_symbol_protocol("yvUSDC"), "Yearn")
        self.assertEqual(_old_symbol_protocol("rcowUniswapBaseUSDC-USDT"), "Other")
        silo = ha.label_protocol("base", SILO_SHARE, reg)
        oev = ha.label_protocol("ethereum", OEV, reg)
        clm = ha.label_protocol("base", CLM_BASE, reg)
        self.assertEqual(silo["protocol"], "Silo")
        self.assertEqual(oev["protocol"], "Morpho")
        self.assertEqual(clm["protocol"], "Beefy (CLM)")

    def test_unpriced_reward_is_kept_unknown(self):
        reg = ha.load_registry()
        rows = [L(
            chain="base", tx_hash="0xrew", token_addr=AERO_TOKEN, symbol="AERO",
            direction="in", counterparty=ha.MERKL_DISTRIBUTOR, amount=10, usd=None,
            is_stable=False, counterparty_is_contract=True,
        )]
        positions, gaps = ha.build_positions(rows, reg, now_ts=ts("2026-12-09"), labels={W: "W1"})
        self.assertEqual(len(positions), 1)
        self.assertIsNone(positions[0].pnl)
        self.assertTrue(any("no price" in g for g in gaps))
        self.assertNotEqual(positions[0].pnl, 0)

    def test_chain_coverage_matches_the_ground_truth_set(self):
        for chain in ha.GROUND_TRUTH_CHAINS:
            plan = ha.chain_plan(chain)
            if chain == "real":
                self.assertEqual(plan["status"], "unsupported")
                self.assertIn("halted", plan["fallback"])
                self.assertIn("Do not invent", plan["fallback"])
            else:
                self.assertEqual(plan["status"], "supported", chain)
                self.assertTrue(plan["fetchers"], chain)
        self.assertIn("polygon", ha.EVM_CHAINS)
        self.assertIn("avalanche", ha.EVM_CHAINS)
        src = Path(ha.__file__).read_text()
        self.assertNotIn("44637", src)
        self.assertNotIn("1782432000", src)
        self.assertNotIn("offset=10000", src)


class AccountingTests(unittest.TestCase):
    def test_cluster_interwallet_nets_to_zero_and_rotation_conserves(self):
        vault_a = "0x" + "a1" * 20
        vault_b = "0x" + "b1" * 20
        reg = ha.load_registry(extra={
            f"base:{vault_a}": {"protocol": "VaultA", "vault": "A", "asset_type": "USDC", "role": "vault_receipt", "counts_in_yield": True},
            f"base:{vault_b}": {"protocol": "VaultB", "vault": "B", "asset_type": "USDC", "role": "vault_receipt", "counts_in_yield": True},
        })
        rows = [
            L(tx_hash="fund", ts=1, direction="in", counterparty=EOA, amount=1000, usd=1000,
              counterparty_is_contract=False),
            L(tx_hash="depA", ts=2, direction="out", counterparty=vault_a, amount=1000, usd=1000),
            L(tx_hash="depA", ts=2, token_addr=vault_a, symbol="A", direction="in",
              counterparty=vault_a, amount=10, usd=None, is_stable=False),
            L(tx_hash="wdA", ts=3, direction="in", counterparty=vault_a, amount=1010, usd=1010),
            L(tx_hash="wdA", ts=3, token_addr=vault_a, symbol="A", direction="out",
              counterparty=vault_a, amount=10, usd=None, is_stable=False),
            L(tx_hash="depB", ts=4, direction="out", counterparty=vault_b, amount=1010, usd=1010),
            L(tx_hash="depB", ts=4, token_addr=vault_b, symbol="B", direction="in",
              counterparty=vault_b, amount=10, usd=None, is_stable=False),
            # Inter-wallet stable move. Cluster must ignore it; a single-wallet book must not.
            L(tx_hash="move", ts=5, wallet=W, direction="out", counterparty=W2, amount=5, usd=5,
              counterparty_is_contract=False),
            L(tx_hash="move", ts=5, wallet=W2, direction="in", counterparty=W, amount=5, usd=5,
              counterparty_is_contract=False),
        ]

        def valuator(wallet, chain, key):
            if key == vault_b:
                return ha.Valuation(1025, "stub")
            return None

        report = ha.audit(
            rows, reg, now_ts=10, valuator=valuator,
            labels={W: "W1", W2: "W2"}, owned={W, W2}, cluster=True,
        )
        by_proto = {p.protocol: p for p in report.positions if p.protocol != "Unattributed"}
        self.assertAlmostEqual(by_proto["VaultA"].pnl, 10, places=2)
        self.assertAlmostEqual(by_proto["VaultB"].pnl, 15, places=2)
        self.assertAlmostEqual(report.anchor, 25, places=2)
        self.assertAlmostEqual(report.residual, 0, places=2)
        cin, cout, _ = ha.capital_flows(rows, {W, W2}, reg)
        self.assertEqual(cin, 1000)
        self.assertEqual(cout, 0)
        cin_one, cout_one, _ = ha.capital_flows(rows, {W}, reg)
        self.assertEqual(cout_one, 5)

    def test_idle_sanity_refuses_a_divergent_read(self):
        ha.assert_idle_sanity(100, 100)
        ha.assert_idle_sanity(100, 200)  # diff 100 < $500 floor
        with self.assertRaises(RuntimeError) as caught:
            ha.assert_idle_sanity(10000, 11000)
        self.assertIn("refusing to emit a PnL number", str(caught.exception))
        reg = ha.load_registry()
        rows = [L(direction="in", counterparty=EOA, amount=1000, usd=1000, counterparty_is_contract=False)]
        with self.assertRaises(RuntimeError):
            ha.audit(rows, reg, owned={W}, idle_rpc=5000)

    def test_open_apy_uses_the_supplied_now(self):
        vault = "0x" + "d4" * 20
        reg = ha.load_registry(extra={
            f"base:{vault}": {"protocol": "V", "vault": "V", "asset_type": "USDC", "role": "vault_receipt", "counts_in_yield": True},
        })
        rows = [
            L(ts=ts("2024-01-01"), tx_hash="d", direction="out", counterparty=vault, amount=1000, usd=1000),
            L(ts=ts("2024-01-01"), tx_hash="d", token_addr=vault, symbol="V", direction="in",
              counterparty=vault, amount=1, usd=None, is_stable=False),
        ]

        def valuator(wallet, chain, key):
            return ha.Valuation(1100, "stub")

        early = ha.audit(rows, reg, now_ts=ts("2025-01-01"), valuator=valuator, labels={W: "W1"}, owned={W})
        late = ha.audit(rows, reg, now_ts=ts("2026-01-01"), valuator=valuator, labels={W: "W1"}, owned={W})
        self.assertGreater(early.positions[0].apy, late.positions[0].apy)
        self.assertEqual(early.positions[0].withdrawn, "open")

    def test_merkl_compensation_lands_on_exmusdc(self):
        reg = ha.load_registry()
        rows = [
            L(tx_hash="dep", ts=ts("2025-10-24"), direction="out", counterparty=EXM, amount=10000, usd=10000),
            L(tx_hash="dep", ts=ts("2025-10-24"), token_addr=EXM, symbol="exmUSDC", direction="in",
              counterparty=EXM, amount=9601.44, usd=None, is_stable=False),
            L(tx_hash="comp", ts=ts("2026-06-25"), direction="in", counterparty=ha.MERKL_DISTRIBUTOR,
              amount=5110.46, usd=5110.46),
        ]
        payload = [{
            "chainId": 8453,
            "rewards": [{
                "token": {"address": USDC, "symbol": "USDC", "decimals": 6},
                "breakdowns": [{"reason": "resolv-compensation", "claimed": "5110460000"}],
            }],
        }]

        def valuator(wallet, chain, key):
            if key == EXM:
                return ha.Valuation(0, "maxWithdraw 0", stuck=True)
            return None

        report = ha.audit(
            rows, reg, now_ts=ts("2026-12-09"), valuator=valuator,
            labels={W: "W1"}, owned={W}, merkl_payload=payload,
        )
        exm = next(p for p in report.positions if "exmUSDC" in p.vault)
        self.assertEqual(exm.protocol, "Morpho")
        self.assertAlmostEqual(exm.compensation, 5110.46, places=2)
        self.assertAlmostEqual(exm.pnl, -4889.54, places=2)
        self.assertEqual(exm.withdrawn, "open")
        self.assertTrue(any("not netted silently" in n for n in exm.notes))
        # The compensation is not a zeroed extra row and not a second profit line.
        comps = [p for p in report.positions if p.compensation]
        self.assertEqual(len(comps), 1)

    def test_ground_truth_misses_are_recovered(self):
        extra = {
            f"avalanche:{REWARD_STG}": {
                "protocol": "Stargate", "role": "reward_distributor",
                "rewards_for": [STARGATE],
            },
            f"base:{REWARD_SILO}": {
                "protocol": "Silo", "role": "reward_distributor",
                "rewards_for": [SILO_SHARE],
            },
            f"base:{REWARD_AERO}": {
                "protocol": "Aerodrome", "role": "reward_distributor",
                "rewards_for": [NPM],
            },
            f"solana:{CUSDC}": {
                "protocol": "Solend (Save)", "vault": "cUSDC main pool",
                "asset_type": "USDC lending", "role": "vault_receipt", "counts_in_yield": True,
            },
            f"solana:{CUSDS}": {
                "protocol": "Solend (Save)", "vault": "cUSDS",
                "asset_type": "USDS lending", "role": "vault_receipt", "counts_in_yield": True,
            },
        }
        reg = ha.load_registry(extra=extra)
        rows = []

        def vault_roundtrip(chain, receipt, symbol, stable, cost, proceeds, start, end, tx):
            rows.append(L(
                chain=chain, tx_hash=tx + "d", ts=ts(start), token_addr=stable, symbol="USDC",
                direction="out", counterparty=receipt, amount=cost, usd=cost,
            ))
            rows.append(L(
                chain=chain, tx_hash=tx + "d", ts=ts(start), token_addr=receipt, symbol=symbol,
                direction="in", counterparty=receipt, amount=1, usd=None, is_stable=False,
            ))
            rows.append(L(
                chain=chain, tx_hash=tx + "w", ts=ts(end), token_addr=stable, symbol="USDC",
                direction="in", counterparty=receipt, amount=proceeds, usd=proceeds,
            ))
            rows.append(L(
                chain=chain, tx_hash=tx + "w", ts=ts(end), token_addr=receipt, symbol=symbol,
                direction="out", counterparty=receipt, amount=1, usd=None, is_stable=False,
            ))

        vault_roundtrip("base", ALIEN, "mooAlienBase", USDBC, 2999.25, 4421.09, "2023-08-24", "2024-09-30", "alien")
        vault_roundtrip("base", CLM_BASE, "rcowUniswapBaseUSDC-USDT", USDC, 4419.74, 4431.26, "2024-09-30", "2025-09-11", "clm")
        vault_roundtrip("optimism", CLM_OP, "rcowUniswapOpUSDC-sUSD", OP_USDC, 2121.23, 2137.92, "2024-09-11", "2025-03-03", "clmop")
        vault_roundtrip("avalanche", MOO_AVAX, "mooAaveUSDC", AVAX_USDC, 5046.97, 5049.97, "2023-08-02", "2023-08-06", "mooavax")
        vault_roundtrip("polygon", PEARL, "mooPearlUSDC-USDRv3", POLY_USDC, 1003.72, 681.38, "2023-08-05", "2023-11-06", "pearl")
        vault_roundtrip("avalanche", STARGATE, "S*USDC", AVAX_USDC, 2043.92, 2044.17, "2023-08-06", "2024-11-29", "stg")
        rows.append(L(
            chain="avalanche", tx_hash="stgreward", ts=ts("2024-11-29"), token_addr=STG_TOKEN,
            symbol="STG", direction="in", counterparty=REWARD_STG, amount=40, usd=89.84, is_stable=False,
        ))
        vault_roundtrip("base", SILO_SHARE, "mooSiloUSDC", USDC, 2366.09, 2471.29, "2024-12-16", "2025-09-12", "silo")
        rows.append(L(
            chain="base", tx_hash="siloreward", ts=ts("2025-09-12"), direction="in",
            counterparty=REWARD_SILO, amount=1.03, usd=1.03,
        ))
        vault_roundtrip("ethereum", OEV, "yvUSDC", ETH_USDC, 2289.07, 2300.07, "2025-09-14", "2025-10-24", "oev")
        # exmUSDC still held, compensation from Merkl.
        rows.append(L(tx_hash="exmd", ts=ts("2025-10-24"), direction="out", counterparty=EXM, amount=10000, usd=10000))
        rows.append(L(
            tx_hash="exmd", ts=ts("2025-10-24"), token_addr=EXM, symbol="exmUSDC",
            direction="in", counterparty=EXM, amount=9601.44, usd=None, is_stable=False,
        ))
        rows.append(L(
            tx_hash="exmcomp", ts=ts("2026-06-25"), direction="in", counterparty=ha.MERKL_DISTRIBUTOR,
            amount=5110.46, usd=5110.46,
        ))
        # A separate Merkl stable reward with no campaign must not be zeroed.
        rows.append(L(
            tx_hash="merkl10", ts=ts("2026-03-11"), direction="in", counterparty=ha.MERKL_DISTRIBUTOR,
            amount=10, usd=10,
        ))
        # Aerodrome CL NFT: stables move against the position manager, no fungible receipt.
        rows.append(L(tx_hash="aerod", ts=ts("2024-11-28"), direction="out", counterparty=NPM, amount=2980.69, usd=2980.69))
        rows.append(L(tx_hash="aerow", ts=ts("2025-09-11"), direction="in", counterparty=NPM, amount=2980.46, usd=2980.46))
        rows.append(L(
            tx_hash="aerorew", ts=ts("2025-09-11"), token_addr=AERO_TOKEN, symbol="AERO",
            direction="in", counterparty=REWARD_AERO, amount=12, usd=57.81, is_stable=False,
        ))
        # TON Storm USDT-SLP (open) and EVAA (closed).
        rows.append(L(
            chain="ton", wallet="UQ_test", tx_hash="stormd", ts=ts("2025-02-03"),
            token_addr=TON_USDT, symbol="USDT", direction="out", counterparty=STORM,
            amount=11630.48, usd=11630.48, is_stable=True,
        ))
        rows.append(L(
            chain="ton", wallet="UQ_test", tx_hash="stormw", ts=ts("2025-10-17"),
            token_addr=TON_USDT, symbol="USDT", direction="in", counterparty=STORM,
            amount=1958.61, usd=1958.61, is_stable=True,
        ))
        rows.append(L(
            chain="ton", wallet="UQ_test", tx_hash="evaad", ts=ts("2025-02-03"),
            token_addr=TON_USDT, symbol="USDT", direction="out", counterparty=EVAA,
            amount=2560.03, usd=2560.03, is_stable=True,
        ))
        rows.append(L(
            chain="ton", wallet="UQ_test", tx_hash="evaaw", ts=ts("2025-05-19"),
            token_addr=TON_USDT, symbol="USDT", direction="in", counterparty=EVAA,
            amount=2569.37, usd=2569.37, is_stable=True,
        ))
        # Solana Solend open + closed, Jupiter, fragSOL.
        sol_wallet = "WalletSolGroundTruth111111111111111111111"
        rows.append(L(
            chain="solana", wallet=sol_wallet, tx_hash="sold", ts=ts("2025-09-11"),
            token_addr=SOL_USDC, symbol="USDC", direction="out", counterparty=CUSDC,
            amount=26020.37, usd=26020.37, is_stable=True,
        ))
        rows.append(L(
            chain="solana", wallet=sol_wallet, tx_hash="sold", ts=ts("2025-09-11"),
            token_addr=CUSDC, symbol="cUSDC", direction="in", counterparty=CUSDC,
            amount=5, usd=None, is_stable=False,
        ))
        rows.append(L(
            chain="solana", wallet=sol_wallet, tx_hash="solw", ts=ts("2025-11-05"),
            token_addr=SOL_USDC, symbol="USDC", direction="in", counterparty=CUSDC,
            amount=10000, usd=10000, is_stable=True,
        ))
        rows.append(L(
            chain="solana", wallet=sol_wallet, tx_hash="usdsd", ts=ts("2025-02-14"),
            token_addr=SOL_USDS, symbol="USDS", direction="out", counterparty=CUSDS,
            amount=2165.38, usd=2165.38, is_stable=True,
        ))
        rows.append(L(
            chain="solana", wallet=sol_wallet, tx_hash="usdsd", ts=ts("2025-02-14"),
            token_addr=CUSDS, symbol="cUSDS", direction="in", counterparty=CUSDS,
            amount=1, usd=None, is_stable=False,
        ))
        rows.append(L(
            chain="solana", wallet=sol_wallet, tx_hash="usdsw", ts=ts("2025-09-11"),
            token_addr=SOL_USDS, symbol="USDS", direction="in", counterparty=CUSDS,
            amount=2223.62, usd=2223.62, is_stable=True,
        ))
        rows.append(L(
            chain="solana", wallet=sol_wallet, tx_hash="usdsw", ts=ts("2025-09-11"),
            token_addr=CUSDS, symbol="cUSDS", direction="out", counterparty=CUSDS,
            amount=1, usd=None, is_stable=False,
        ))
        rows.append(L(
            chain="solana", wallet=sol_wallet, tx_hash="jld", ts=ts("2025-11-03"),
            token_addr=SOL_USDS, symbol="USDS", direction="out", counterparty=JL,
            amount=1237.02, usd=1237.02, is_stable=True,
        ))
        rows.append(L(
            chain="solana", wallet=sol_wallet, tx_hash="jld", ts=ts("2025-11-03"),
            token_addr=JL, symbol="jlUSDS", direction="in", counterparty=JL,
            amount=1, usd=None, is_stable=False,
        ))
        rows.append(L(
            chain="solana", wallet=sol_wallet, tx_hash="fragd", ts=ts("2025-09-14"),
            token_addr="So11111111111111111111111111111111111111112", symbol="SOL",
            direction="out", counterparty=FRAG, amount=43.2156, usd=6106.28, is_stable=False,
        ))
        rows.append(L(
            chain="solana", wallet=sol_wallet, tx_hash="fragd", ts=ts("2025-09-14"),
            token_addr=FRAG, symbol="fragSOL", direction="in", counterparty=FRAG,
            amount=43.2, usd=None, is_stable=False,
        ))
        # USDR sent toward halted re.al. Not a redemption.
        rows.append(L(
            chain="polygon", tx_hash="usdrbridge", ts=ts("2025-09-11"),
            token_addr=USDR, symbol="USDR", direction="out", counterparty=LZ,
            amount=1634.83, usd=None, is_stable=False,
        ))

        vals = {
            ("base", EXM): ha.Valuation(0, "maxWithdraw 0", stuck=True),
            ("ton", STORM): ha.Valuation(9122.66, "storm rate"),
            ("solana", CUSDC): ha.Valuation(16888.87, "solend rate"),
            ("solana", JL): ha.Valuation(1306.66, "llama"),
            ("solana", FRAG): ha.Valuation(2739.50, "fragmetric rate"),
        }

        def valuator(wallet, chain, key):
            return vals.get((chain, key))

        payload = [{
            "chainId": 8453,
            "rewards": [{
                "token": {"address": USDC, "decimals": 6},
                "breakdowns": [{"reason": "resolv-compensation", "claimed": "5110460000"}],
            }],
        }]
        report = ha.audit(
            rows, reg, now_ts=ts("2026-12-09"), valuator=valuator,
            labels={W: "W1", "UQ_test": "T1", sol_wallet: "SOL.L1"},
            owned={W, "UQ_test", sol_wallet}, merkl_payload=payload,
        )

        def find(chain, protocol, needle):
            hits = [
                p for p in report.positions
                if p.chain == chain and p.protocol == protocol and needle in p.vault
            ]
            self.assertEqual(
                len(hits), 1,
                f"{chain} {protocol} {needle}: {[(p.protocol, p.vault, p.pnl) for p in report.positions]}",
            )
            return hits[0]

        alien = find("base", "Beefy", "AlienBase")
        self.assertAlmostEqual(alien.pnl, 1421.84, places=2)
        clm = find("base", "Beefy (CLM)", "CLM")
        self.assertAlmostEqual(clm.pnl, 11.52, places=2)
        self.assertAlmostEqual(find("optimism", "Beefy (CLM)", "CLM").pnl, 16.69, places=2)
        self.assertAlmostEqual(find("avalanche", "Beefy", "mooAaveUSDC").pnl, 3.00, places=2)
        pearl = find("polygon", "Beefy", "Pearl")
        self.assertAlmostEqual(pearl.pnl, -322.34, places=2)
        stg = find("avalanche", "Stargate", "S*USDC")
        self.assertAlmostEqual(stg.pnl, 90.09, places=2)
        self.assertAlmostEqual(stg.rewards, 89.84, places=2)
        silo = find("base", "Silo", "sUSDC")
        self.assertNotEqual(silo.protocol, "Beefy")
        self.assertAlmostEqual(silo.pnl, 106.23, places=2)
        oev = find("ethereum", "Morpho", "oevUSDC")
        self.assertNotIn("Yearn", oev.protocol)
        self.assertAlmostEqual(oev.pnl, 11.00, places=2)
        exm = find("base", "Morpho", "exmUSDC")
        self.assertAlmostEqual(exm.compensation, 5110.46, places=2)
        self.assertAlmostEqual(exm.pnl, -4889.54, places=2)
        self.assertEqual(exm.withdrawn, "open")
        aero = find("base", "Aerodrome Slipstream", "AERO-CL")
        self.assertAlmostEqual(aero.pnl, 57.58, places=2)
        storm = find("ton", "Storm Trade", "USDT-SLP")
        self.assertEqual(storm.withdrawn, "open")
        self.assertAlmostEqual(storm.pnl, -549.21, places=2)
        evaa = find("ton", "EVAA", "EVAA")
        self.assertAlmostEqual(evaa.pnl, 9.34, places=2)
        self.assertNotEqual(evaa.withdrawn, "open")
        sol = find("solana", "Solend (Save)", "cUSDC")
        self.assertEqual(sol.withdrawn, "open")
        self.assertAlmostEqual(sol.pnl, 868.50, places=2)
        usds = find("solana", "Solend (Save)", "cUSDS")
        self.assertAlmostEqual(usds.pnl, 58.24, places=2)
        jl = find("solana", "Jupiter Lend", "jlUSDS")
        self.assertAlmostEqual(jl.pnl, 69.64, places=2)
        frag = find("solana", "Fragmetric", "fragSOL")
        self.assertFalse(frag.counts_in_yield)
        self.assertIsNotNone(frag.pnl)
        merkl = [p for p in report.positions if p.rewards_only]
        self.assertTrue(any(p.pnl and abs(p.pnl - 10) < 0.01 for p in merkl))
        self.assertTrue(any("re.al" in g and "1634" in g for g in report.gaps))
        self.assertTrue(all(p.proceeds is None or abs((p.proceeds or 0) - 1634.83) > 1 for p in report.positions))
        self.assertAlmostEqual(report.residual or 0, 0, places=2)
        text = report.text
        for column in ha.TABLE_COLUMNS:
            self.assertIn(column, text.splitlines()[0])
        self.assertIn("W1", text)
        self.assertIn("Totals", text)
        self.assertIn("Data gaps", text)

    def test_hyperliquid_vault_deposits(self):
        updates = [
            {"time": ts("2025-10-25") * 1000, "delta": {"type": "vaultDeposit", "vault": HLP, "usdc": 2000}},
            {"time": ts("2025-10-25") * 1000 + 1000, "delta": {"type": "vaultDeposit", "vault": HLP, "usdc": 3000}},
        ]
        rows, vals = ha.parse_hyperliquid(updates, [{"vaultAddress": HLP, "equity": 5489.83}], W)
        reg = ha.load_registry()

        def valuator(wallet, chain, key):
            return vals.get((wallet, chain, key))

        report = ha.audit(rows, reg, now_ts=ts("2026-12-09"), valuator=valuator, labels={W: "W1"}, owned={W})
        hlp = next(p for p in report.positions if p.protocol == "Hyperliquid")
        self.assertEqual(hlp.withdrawn, "open")
        self.assertAlmostEqual(hlp.deposited, 5000, places=2)
        self.assertAlmostEqual(hlp.pnl, 489.83, places=2)

    def test_unregistered_symbol_is_not_called_beefy(self):
        reg = ha.load_registry()
        fake = "0x" + "ee" * 20
        rows = [
            L(tx_hash="z", direction="out", counterparty=fake, amount=50, usd=50),
            L(tx_hash="z", token_addr=fake, symbol="mooNotReally", direction="in",
              counterparty=fake, amount=1, usd=None, is_stable=False),
            L(tx_hash="y", direction="in", counterparty=fake, amount=51, usd=51),
            L(tx_hash="y", token_addr=fake, symbol="mooNotReally", direction="out",
              counterparty=fake, amount=1, usd=None, is_stable=False),
        ]
        positions, gaps = ha.build_positions(rows, reg, now_ts=ts("2026-01-01"), labels={W: "W1"})
        self.assertEqual(positions[0].protocol, "Unidentified")
        self.assertNotEqual(positions[0].protocol, "Beefy")
        self.assertAlmostEqual(positions[0].pnl, 1, places=2)
        self.assertTrue(any("not used to guess" in g for g in gaps))

    def test_reward_sold_after_claim_is_flagged(self):
        reg = ha.load_registry()
        rows = [
            L(tx_hash="claim", token_addr=AERO_TOKEN, symbol="AERO", direction="in",
              counterparty=ha.MERKL_DISTRIBUTOR, amount=12, usd=57.81, is_stable=False),
            L(tx_hash="sell", ts=ts("2024-02-01"), token_addr=AERO_TOKEN, symbol="AERO",
              direction="out", counterparty=EOA, amount=12, usd=None, is_stable=False,
              counterparty_is_contract=False),
            L(tx_hash="sell", ts=ts("2024-02-01"), direction="in", counterparty=EOA,
              amount=50, usd=50, counterparty_is_contract=False),
        ]
        report = ha.audit(rows, reg, now_ts=ts("2026-01-01"), labels={W: "W1"}, owned={W})
        self.assertTrue(any("later sent out" in g for g in report.gaps))
        reward = next(p for p in report.positions if p.rewards_only)
        self.assertAlmostEqual(reward.pnl, 57.81, places=2)

    def test_render_columns_and_csv(self):
        import tempfile
        reg = ha.load_registry()
        rows = [
            L(tx_hash="d", ts=ts("2024-01-01"), direction="out", counterparty=ALIEN, amount=10, usd=10),
            L(tx_hash="d", ts=ts("2024-01-01"), token_addr=ALIEN, symbol="moo", direction="in",
              counterparty=ALIEN, amount=1, usd=None, is_stable=False),
            L(tx_hash="w", ts=ts("2024-06-01"), direction="in", counterparty=ALIEN, amount=11, usd=11),
            L(tx_hash="w", ts=ts("2024-06-01"), token_addr=ALIEN, symbol="moo", direction="out",
              counterparty=ALIEN, amount=1, usd=None, is_stable=False),
        ]
        report = ha.audit(rows, reg, now_ts=ts("2026-01-01"), labels={W: "W1"}, owned={W})
        header = report.text.splitlines()[0]
        self.assertEqual(header, "| " + " | ".join(ha.TABLE_COLUMNS) + " |")
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "out.csv")
            ha.write_csv(report.positions, path)
            with open(path, newline="") as handle:
                header = next(csv.reader(handle))
            self.assertEqual(header, ha.TABLE_COLUMNS)


def _old_symbol_protocol(symbol: str) -> str:
    """The labeling rule the audit got wrong. Not used by history_audit."""
    s = symbol.lower()
    if s.startswith("yv") or "yearn" in s:
        return "Yearn"
    if s.startswith("moo"):
        return "Beefy"
    return "Other"


def rabby_item(tx, time_at, sends=None, receives=None, price=None):
    def legs(pairs, side):
        out = []
        for token, amount, other in pairs or []:
            leg = {"amount": amount, "token_id": token, "price": price}
            if side == "sends":
                leg["to_addr"] = other
            else:
                leg["from_addr"] = other
            out.append(leg)
        return out

    return {
        "id": tx, "chain": "base", "time_at": time_at, "is_scam": False,
        "sends": legs(sends, "sends"),
        "receives": legs(receives, "receives"),
        "tx": {"status": 1},
    }


def ton_event(eid, timestamp, master, symbol, sender, recip, amount):
    return {
        "event_id": eid,
        "timestamp": timestamp,
        "actions": [{
            "type": "JettonTransfer",
            "status": "ok",
            "JettonTransfer": {
                "amount": amount,
                "sender": {"address": sender},
                "recipient": {"address": recip},
                "jetton": {"address": master, "symbol": symbol, "decimals": 6},
            },
        }],
    }


def bal(owner, mint, amount):
    return {"owner": owner, "mint": mint, "uiTokenAmount": {"uiAmount": amount}}


if __name__ == "__main__":
    unittest.main()
