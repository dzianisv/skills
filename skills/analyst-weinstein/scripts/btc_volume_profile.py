#!/usr/bin/env python3
"""Volume profile BTC/USDT: на каких ценах прошёл самый большой объём.

Источник: Binance spot, 1h свечи, последние 12 месяцев (data-api.binance.vision,
публичный API, без ключа). Объём каждой свечи равномерно распределяется по её
диапазону [low, high] и суммируется в корзины по $1,000 — это аппроксимация:
биржа не отдаёт внутрисвечной профиль бесплатно, но узлы профиля (POC и
крупные кластеры) при таком методе совпадают с настоящими с точностью до
корзины. Точный профиль — только по тикам/сделкам (платные данные).

Вывод: топ ценовых уровней по объёму + график-профиль (PNG).
"""
import json
import urllib.request
from datetime import datetime, timedelta, timezone

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SYMBOL = "BTCUSDT"
BUCKET = 1000  # $1,000 per bucket
DAYS = 365


def fetch_klines(interval, start_ms, end_ms):
    out = []
    start = start_ms
    while start < end_ms:
        url = (
            "https://data-api.binance.vision/api/v3/klines"
            f"?symbol={SYMBOL}&interval={interval}&limit=1000&startTime={start}&endTime={end_ms}"
        )
        with urllib.request.urlopen(url, timeout=30) as r:
            rows = json.load(r)
        if not rows:
            break
        out.extend(rows)
        start = rows[-1][6] + 1  # close time + 1ms
        if len(rows) < 1000:
            break
    return out


def main():
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=DAYS)
    klines = fetch_klines("1h", int(start.timestamp() * 1000), int(end.timestamp() * 1000))
    print(f"Свечей 1h: {len(klines)}, период {start.date()} — {end.date()}, Binance spot BTC/USDT")

    prof = {}  # bucket_low -> volume BTC
    prof_buy = {}  # taker-buy volume (агрессивные покупки)
    prof_sell = {}  # taker-sell volume (агрессивные продажи)
    day_vol = {}  # date -> (volume BTC, low, high)
    for k in klines:
        o, h, l, c, v = float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[5])
        vb = float(k[9])  # taker buy base volume
        vs = v - vb
        day = datetime.fromtimestamp(k[0] / 1000, timezone.utc).date()
        dv = day_vol.setdefault(day, [0.0, 1e18, 0.0])
        dv[0] += v
        dv[1] = min(dv[1], l)
        dv[2] = max(dv[2], h)
        lo_b = int(l // BUCKET) * BUCKET
        hi_b = int(h // BUCKET) * BUCKET
        n = max(1, (hi_b - lo_b) // BUCKET + 1)
        for b in range(lo_b, hi_b + 1, BUCKET):
            prof[b] = prof.get(b, 0.0) + v / n
            prof_buy[b] = prof_buy.get(b, 0.0) + vb / n
            prof_sell[b] = prof_sell.get(b, 0.0) + vs / n

    total = sum(prof.values())
    ranked = sorted(prof.items(), key=lambda kv: -kv[1])
    poc_price, poc_vol = ranked[0]
    print(f"\nВсего объёма за 12 мес: {total:,.0f} BTC")
    print(f"POC (самый торгуемый уровень): ${poc_price:,}-${poc_price + BUCKET:,} — {poc_vol:,.0f} BTC ({100 * poc_vol / total:.1f}%)")
    print("\nТоп-10 уровней по объёму (корзина $1,000):")
    for b, v in ranked[:10]:
        print(f"  ${b:,}-${b + BUCKET:,}: {v:,.0f} BTC ({100 * v / total:.1f}%)")

    print("\nГде больше всего ПОКУПАЛИ (taker-buy объём):")
    for b, v in sorted(prof_buy.items(), key=lambda kv: -kv[1])[:5]:
        print(f"  ${b:,}-${b + BUCKET:,}: {v:,.0f} BTC покупок")
    print("Где больше всего ПРОДАВАЛИ (taker-sell объём):")
    for b, v in sorted(prof_sell.items(), key=lambda kv: -kv[1])[:5]:
        print(f"  ${b:,}-${b + BUCKET:,}: {v:,.0f} BTC продаж")

    print("\nТоп-10 дней по объёму (спот Binance):")
    for d, (v, lo, hi) in sorted(day_vol.items(), key=lambda kv: -kv[1][0])[:10]:
        print(f"  {d}: {v:,.0f} BTC, диапазон ${lo:,.0f}-${hi:,.0f}")

    # --- График: горизонтальный профиль ---
    prices = sorted(prof)
    vols = [prof[p] for p in prices]
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.barh([p + BUCKET / 2 for p in prices], vols, height=BUCKET * 0.9, color="#5b8def")
    poc_i = prices.index(poc_price)
    ax.barh([poc_price + BUCKET / 2], [poc_vol], height=BUCKET * 0.9, color="#e06565")
    last_close = float(klines[-1][4])
    ax.axhline(last_close, color="#222222", lw=1.2, ls="--")
    ax.text(max(vols) * 1.01, last_close, f"BTC сейчас ${last_close:,.0f}", va="center", fontsize=10)
    # Ончейн-уровни (BGeometrics, 26 ноя 2026) — для сопоставления профиля с себестоимостью.
    for lvl, name, col in [(52993, "realized $52,993", "#2e7d32"),
                           (72105, "STH $72,105", "#c62828"),
                           (48152, "LTH $48,152", "#6a1b9a")]:
        ax.axhline(lvl, color=col, lw=1.0, ls=":")
        ax.text(max(vols) * 1.01, lvl, name, va="center", fontsize=9, color=col)
    ax.set_xlabel("Объём, BTC (1h свечи, 12 мес, Binance spot)")
    ax.set_ylabel("Цена, $")
    ax.set_title("BTC/USDT — volume profile, последние 12 мес (красное = POC)")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig("/home/hatch/workspace/your_files/btc-volume-profile.png", dpi=130)
    print("\nГрафик: ~/workspace/your_files/btc-volume-profile.png")


if __name__ == "__main__":
    main()
