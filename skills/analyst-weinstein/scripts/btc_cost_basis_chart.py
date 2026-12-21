#!/usr/bin/env python3
"""BTC: график цены с ончейн-уровнями себестоимости.

Что это такое, простыми словами
-------------------------------
Блокчейн помнит, по какой цене каждая монета в последний раз переходила
с кошелька на кошелёк. Если усреднить эти цены по всем монетам, получится
realized price — средняя себестоимость всех монет сети. Это не биржевая
цена, а ончейн-оценка: что в среднем заплатили держатели.

Три уровня, которые рисует скрипт:

- realized price (зелёная линия) — средняя себестоимость ВСЕХ монет.
  Работает как опора: пока цена выше неё при недельном закрытии,
  средний держатель в плюсе. Ниже — средний держатель в минусе.
- STH realized price (красная линия) — средняя себестоимость монет,
  которые двигались меньше 155 дней назад (недавние покупатели).
  Работает как сопротивление сверху: рост к этому уровню встречает
  продавцов, которые хотят выйти в ноль.
- LTH realized price (оранжевая линия) — средняя себестоимость монет,
  которые не двигались 155+ дней (долгосрочные держатели).
  Более глубокая опора под realized price.

URPD — распределение предложения по цене (правая панель графика)
----------------------------------------------------------------
Три линии выше — это СРЕДНИЕ значения. URPD (UTXO Realized Price
Distribution) показывает ВСЁ распределение: сколько монет в последний
раз двигалось по каждой цене. Каждый столбик — корзина цен шириной
$1,000, длина — сколько BTC в последний раз перешло из рук в руки
именно по ценам из этой корзины.

Как читать: высокий столбик = много монет куплено по этой цене.
Когда цена возвращается к такому кластеру, его владельцы оказываются
в нуле и часто продают — кластер работает сопротивлением сверху и
опорой снизу. Низкие столбики между кластерами — «воздух»: там мало
монет, и цена проходит такие зоны быстро. URPD не предсказывает,
удержит ли уровень, — он показывает, где деньги, а поведение
зависит от того, будут ли их продавать в безубыток.

Источник: Bitview, GET https://bitview.space/api/urpd/all, ключ не
нужен (проверено 3 декабря 2026: дата 2026-12-03, предложение
~20,12 млн BTC, 33 304 сырые ценовые точки). Скрипт агрегирует их
в корзины по $1,000 и печатает топ-5 кластеров в текст. Если Bitview
недоступен, график рисуется без правой панели — уровни не пропадают.

Плюс скрипт печатает MVRV — отношение цены к realized price:
около 1.0 — средний держатель в ноль; ниже 1 — зона дна прошлых
циклов; выше ~3.5 — перегрев. И STH-MVRV — то же для недавних
покупателей: ниже 1 — они в среднем в минусе.

Как находить уровни — определённая процедура (проверена 3 декабря 2026)
-----------------------------------------------------------------------
Один запуск — один источник; источник и дата печатаются вместе с уровнями.
1. ОСНОВНОЙ ПУТЬ — BGeometrics REST API, ключ не нужен:
   GET https://api.bgeometrics.com/v1/realized-price/last
   GET https://api.bgeometrics.com/v1/sth-realized-price/last
   GET https://api.bgeometrics.com/v1/lth-realized-price/last
   GET https://api.bgeometrics.com/v1/mvrv/last
   Ответ: {"d": "2026-11-26", "realizedPrice": 52992.81, "delayed": true, ...}.
   Бесплатный тариф: 10 запросов/час, 15/день; значения с задержкой
   7 дней ("delayed": true) — дата уровня это поле "d", а не сегодня.
   Уровень недельной давности годится для недельных звонков
   (realized price движется ~$100 в неделю), но дата печатается
   всегда. Платный ключ убирает задержку. Флаг скрипта: --fetch-levels.
2. ПЕРЕКРЁСТНАЯ ПРОВЕРКА / ЗАПАСНОЙ ПУТЬ для realized price —
   CoinMetrics community API, ключ не нужен:
   GET https://community-api.coinmetrics.io/v4/timeseries/asset-metrics
       ?assets=btc&metrics=CapMVRVCur,PriceUSD&frequency=1d
       &start_time=<дата>&end_time=<дата>  (10 запросов/6 сек, лаг 1 день)
   realized price = PriceUSD / CapMVRVCur. Проверено 1 декабря 2026:
   $52,846 против $52,827 у BGeometrics (разница $19). STH/LTH
   здесь нет — только realized price. Если realized price
   у BGeometrics и CoinMetrics расходятся больше чем на 2% —
   стоп, не усреднять, сказать об этом.
3. ВРУЧНУЮ, ТОЛЬКО ЕСЛИ ОБА API НЕДОСТУПНЫ — датированные значения
   Glassnode из перепечаток с указанием источника и даты
   (bitcoinhub.asia, faro.io, страница STH-MVRV на CoinGlass).
   DefiLlama НЕ несёт метрики себестоимости (только комиссии/TVL/
   стейблы) — для этих уровней он не источник. OnChainLab показывает
   все три уровня, но данные там не обновлялись с 16 октября 2026 —
   для живых уровней не использовать.

Откуда взяты значения по умолчанию (проверено 3 декабря 2026):
- realized $52,827 — bitcoinhub.asia (BGeometrics / bitcoin-data.com),
  на 1 декабря 2026. Перекрёстно: Glassnode ~$52,900 на 1 декабря
  (сводка Glassnode) и ~$53,200 в конце ноября.
- STH $71,500 — Glassnode, сводка на 1 декабря 2026
  (недавние покупатели, <155 дней). 22 ноября было $72,728.
- LTH $48,200 — Glassnode, сводка на 1 декабря 2026
  (держатели 155+ дней). 22 ноября было $48,398.
- Цена и 30-недельная средняя НЕ задаются вручную: цена — живое
  дневное закрытие BTC-USD с Yahoo Finance (yfinance), средняя
  считается скриптом из недельных закрытий тем же методом, что
  и в stage_check.py (расхождение с ним ~$16 — другой ресэмплинг).

Как запустить
-------------
    python3 btc_cost_basis_chart.py
    python3 btc_cost_basis_chart.py --out btc.png --days 365
    python3 btc_cost_basis_chart.py --realized 53000 --sth 71500 --lth 48200 --levels-date 2026-12-05

Цена берётся живая (yfinance, BTC-USD, дневные закрытия).
График сохраняется в PNG, все цифры печатаются и в текст —
для голосовых звонков цифры голосом искажаются, текст надёжнее.

Правило пробоя (из скилла analyst-weinstein): уровень считается
пробитым только по НЕДЕЛЬНОМУ закрытию ниже него. Прокол внутри
дня, после которого цена вернулась выше, — это тест уровня, а не
пробой. Пример: 3 декабря 2026 BTC проколол $52k внутри дня
(минимум $50,730 на Coinbase) и в тот же день вернулся выше $52k.
"""

import argparse
import datetime as dt
import json
import sys
import urllib.request

import matplotlib
matplotlib.use("Agg")  # без окна: скрипт работает и на сервере
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import yfinance as yf

# Уровни по умолчанию: Glassnode на 1 декабря 2026 года.
# ВНИМАНИЕ: это датированный снимок, а не живые данные. Перед запуском
# сверяйтесь со свежими источниками (см. docstring выше) и передавайте
# актуальные значения флагами --realized / --sth / --lth.
# Источник каждого значения — в docstring, раздел "Откуда взяты
# значения по умолчанию": realized — bitcoinhub.asia (BGeometrics),
# STH/LTH — сводка Glassnode на 1 декабря 2026.
DEFAULTS = {
    "realized": 52_827,   # средняя себестоимость всех монет (bitcoinhub.asia, 2026-12-01)
    "sth": 71_500,        # средняя себестоимость монет, двигавшихся < 155 дней (Glassnode, 2026-12-01)
    "lth": 48_200,        # средняя себестоимость монет, не двигавшихся 155+ дней (Glassnode, 2026-12-01)
    "levels_date": "2026-12-01",
}

# Цвета линий: зелёный — опора, красный — сопротивление, оранжевый — глубокая опора.
COLORS = {"realized": "#1a9850", "sth": "#d73027", "lth": "#f46d43"}


def money(x: float) -> str:
    """$52,827 — цена с разделителями тысяч, без копеек."""
    return f"${x:,.0f}"


def _get_json(url: str, timeout: int = 30):
    """Один GET, возвращает dict или None при любой ошибке."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "muse/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001 — любой сбой сети = fallback, не падение
        print(f"  не удалось получить {url}: {e}", file=sys.stderr)
        return None


def fetch_fear_greed():
    """Fear & Greed Index (alternative.me, без ключа).

    Возвращает (value, classification, date) или None при сбое.
    Печатается ПЕРВОЙ строкой вывода — перед ценой: настроение рынка
    это контекст для всего остального. Шкала: <25 Extreme Fear,
    25–44 Fear, 45–55 Neutral, 56–74 Greed, >75 Extreme Greed.
    """
    d = _get_json("https://api.alternative.me/fng/?limit=1&format=json")
    rows = (d or {}).get("data", [])
    if not rows:
        return None
    row = rows[0]
    try:
        date = dt.datetime.fromtimestamp(int(row["timestamp"]), dt.timezone.utc).date()
    except (KeyError, ValueError, TypeError):
        date = "дата неизвестна"
    return int(row["value"]), str(row["value_classification"]), str(date)


def fetch_urpd(bucket=1000):
    """URPD — предложение по цене последней сделки (Bitview, без ключа).

    GET https://bitview.space/api/urpd/all — ~33 тыс. сырых ценовых
    точек (цена, по которой каждая группа монет двигалась в последний
    раз); агрегируем в корзины по $1,000, суммируя предложение.
    Возвращает (dict bucket_low -> supply BTC, date, close, total_supply)
    или None при сбое. Проверено 3 декабря 2026.
    """
    d = _get_json("https://bitview.space/api/urpd/all")
    if not d or "buckets" not in d:
        return None
    bk = d["buckets"]
    prices, supply = bk.get("price", []), bk.get("supply", [])
    if not prices or len(prices) != len(supply):
        return None
    prof = {}
    for p, s in zip(prices, supply):
        b = int(float(p) // bucket) * bucket
        prof[b] = prof.get(b, 0.0) + float(s)
    total = float(d.get("supply", 0.0)) or sum(prof.values())
    if not prof or total <= 0:
        return None
    return prof, str(d.get("date", "")), float(d.get("close", 0.0)), total


def fetch_levels():
    """Уровни себестоимости по определённой процедуре (см. docstring).

    Возвращает (levels, vendor, levels_date):
    levels — dict с ключами realized/sth/lth (может быть неполным);
    vendor — строка источника для печати; levels_date — дата уровней.
    Порядок: BGeometrics API -> CoinMetrics (только realized) ->
    пусто (тогда main берёт флаги/умолчания и честно пишет об этом).
    """
    # 1. BGeometrics: все три уровня + MVRV, одним источником.
    slugs = {"realized": ("realized-price", "realizedPrice"),
             "sth": ("sth-realized-price", "sthRealizedPrice"),
             "lth": ("lth-realized-price", "lthRealizedPrice")}
    levels, dates = {}, set()
    for key, (slug, field) in slugs.items():
        d = _get_json(f"https://api.bgeometrics.com/v1/{slug}/last")
        if d and field in d:
            levels[key] = float(d[field])
            dates.add(str(d.get("d", "")))
    mvrv = _get_json("https://api.bgeometrics.com/v1/mvrv/last") or _get_json(
        "https://bitcoin-data.com/v1/mvrv/last")
    if mvrv and mvrv.get("d"):
        try:
            asof = dt.date.fromisoformat(str(mvrv["d"])[:10])
            age = (dt.date.today() - asof).days
            delayed = bool(mvrv.get("delayed"))
            print(f"MVRV {mvrv.get('mvrv')} as of {mvrv['d']}"
                  f"{' (delayed free tier)' if delayed else ''}")
            if age > 2:
                print(f"STALE MVRV: bitcoin-data/BGeometrics as-of "
                      f"{mvrv['d']} is {age} days old. Prefer CoinMetrics "
                      "CapMVRVCur for a live MVRV read.")
        except ValueError:
            print(f"STALE MVRV: unparseable date {mvrv.get('d')!r}")
    if len(levels) == 3:
        date = dates.pop() if len(dates) == 1 else " / ".join(sorted(dates))
        try:
            asof = dt.date.fromisoformat(str(date)[:10])
            age = (dt.date.today() - asof).days
            if age > 2:
                print(f"STALE MVRV: BGeometrics/bitcoin-data as-of {date} "
                      f"is {age} days old (free tier is delayed). "
                      "Prefer CoinMetrics CapMVRVCur for a live MVRV read.")
        except ValueError:
            print(f"STALE MVRV: BGeometrics date {date!r} is unparseable")
        return levels, "BGeometrics API, free tier (данные с задержкой 7 дней)", date

    # 2. CoinMetrics community: только realized price, как PriceUSD / MVRV.
    end = dt.date.today()
    start = end - dt.timedelta(days=4)
    url = ("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
           f"?assets=btc&metrics=CapMVRVCur,PriceUSD&frequency=1d"
           f"&start_time={start}&end_time={end}")
    d = _get_json(url)
    rows = (d or {}).get("data", [])
    if rows:
        last = rows[-1]
        realized = float(last["PriceUSD"]) / float(last["CapMVRVCur"])
        levels.setdefault("realized", realized)
        date = str(last["time"])[:10]
        return levels, "CoinMetrics community (realized выведен как цена / MVRV)", date

    # 3. Оба API недоступны — main возьмёт флаги/умолчания.
    return {}, "", ""


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--realized", type=float, default=None,
                   help="realized price (средняя себестоимость всех монет)")
    p.add_argument("--sth", type=float, default=None,
                   help="STH realized price (себестоимость недавних покупателей, <155 дней)")
    p.add_argument("--lth", type=float, default=None,
                   help="LTH realized price (себестоимость долгосрочных держателей, 155+ дней)")
    p.add_argument("--levels-date", default=None,
                   help="дата, на которую даны уровни (YYYY-MM-DD)")
    p.add_argument("--fetch-levels", action="store_true",
                   help="взять уровни из API по определённой процедуре "
                        "(BGeometrics, запас — CoinMetrics); ручные флаги "
                        "имеют приоритет над fetched")
    p.add_argument("--days", type=int, default=365,
                   help="сколько дней цены показать (по умолчанию 365)")
    p.add_argument("--out", default="btc_cost_basis.png",
                   help="куда сохранить график (PNG)")
    args = p.parse_args()

    # --- Уровни: ручной флаг > fetched из API > умолчания 1 дек 2026. ---
    fetched, vendor, fetched_date = {}, "", ""
    if args.fetch_levels:
        fetched, vendor, fetched_date = fetch_levels()
    realized = args.realized if args.realized is not None else fetched.get("realized", DEFAULTS["realized"])
    sth = args.sth if args.sth is not None else fetched.get("sth", DEFAULTS["sth"])
    lth = args.lth if args.lth is not None else fetched.get("lth", DEFAULTS["lth"])
    levels_date = args.levels_date or fetched_date or DEFAULTS["levels_date"]
    if not vendor:
        vendor = "вручную: значения по умолчанию Glassnode 1 дек 2026"
    manual = [k for k, v in (("realized", args.realized), ("sth", args.sth), ("lth", args.lth)) if v is not None]
    if manual and fetched:
        vendor += f" (ручной флаг переопределил: {', '.join(manual)})"

    # --- Живая цена: дневные закрытия BTC-USD с Yahoo Finance. ---
    daily = yf.download("BTC-USD", period=f"{args.days}d", interval="1d",
                        progress=False, auto_adjust=True)["Close"]["BTC-USD"].dropna()
    if daily.empty:
        print("Не удалось скачать цену BTC-USD с Yahoo Finance.", file=sys.stderr)
        return 1
    price = float(daily.iloc[-1])
    last_day = daily.index[-1].date()

    # 30-недельная средняя из недельных закрытий — та же, что в stage_check.py.
    weekly = daily.resample("W-FRI").last()
    ma30w = float(weekly.rolling(30).mean().iloc[-1])

    # MVRV считается из живой цены и заданных уровней — всегда актуальный.
    mvrv = price / realized
    sth_mvrv = price / sth

    # --- Печать цифр в текст (для голоса текст надёжнее, чем озвучка чисел). ---
    # Fear & Greed — ПЕРВОЙ строкой: настроение рынка это контекст для всего.
    fg = fetch_fear_greed()
    if fg:
        print(f"Fear & Greed: {fg[0]} — {fg[1]} ({fg[2]}, alternative.me)")
    else:
        print("Fear & Greed: н/д (alternative.me недоступен)")
    print(f"BTC {money(price)} на {last_day} (дневное закрытие Yahoo Finance)")
    print(f"Уровни себестоимости на {levels_date} — источник: {vendor}")
    print(f"  realized price (все монеты)      {money(realized)} — опора")
    print(f"  STH realized (покупатели <155 дн) {money(sth)} — сопротивление сверху")
    print(f"  LTH realized (держатели 155+ дн)  {money(lth)} — глубокая опора")
    print(f"  MVRV (цена / realized)            {mvrv:.2f} — 1.0 значит средний держатель в ноль")
    print(f"  STH-MVRV (цена / STH)             {sth_mvrv:.2f} — ниже 1: недавние покупатели в минусе")
    print(f"  30-недельная средняя              {money(ma30w)} (цена {((price / ma30w - 1) * 100):+.1f}% к ней)")
    print(f"  Расстояние до realized:           {((price / realized - 1) * 100):+.1f}%")
    print(f"  Расстояние до STH (стена сверху): {((price / sth - 1) * 100):+.1f}%")
    print(f"  Расстояние до LTH:                {((price / lth - 1) * 100):+.1f}%")

    # URPD — распределение предложения; берётся всегда, не только с --fetch-levels.
    urpd = fetch_urpd()
    if urpd:
        prof, urpd_date, urpd_close, total_supply = urpd
        ranked = sorted(prof.items(), key=lambda kv: -kv[1])
        print(f"URPD (Bitview, {urpd_date}): предложение по цене последней сделки, всего {total_supply:,.0f} BTC")
        for b, v in ranked[:5]:
            print(f"  {money(b)}-{money(b + 1000)}: {v:,.0f} BTC ({100 * v / total_supply:.1f}% предложения)")
    else:
        print("URPD: н/д (Bitview недоступен)")

    # --- График: подписи стоят прямо на уровнях, легенды нет. ---
    # С URPD — две панели с общей осью цены: слева цена, справа распределение.
    # Без URPD — одна панель, как раньше.
    if urpd:
        fig, (ax, ax_u) = plt.subplots(1, 2, figsize=(14, 6.5), sharey=True,
                                       gridspec_kw={"width_ratios": [3, 1], "wspace": 0.05})
    else:
        fig, ax = plt.subplots(figsize=(12, 6.5))
        ax_u = None
    ax.plot(daily.index, daily.values, color="#222222", lw=1.4)

    # 30-недельная средняя — пунктиром, чтобы не спорить с уровнями себестоимости.
    ax.plot(weekly.index, weekly.rolling(30).mean().values,
            color="#666666", lw=1.2, ls="--")

    # Три ончейн-уровня: горизонтальные линии через весь график.
    ax.axhline(sth, color=COLORS["sth"], lw=1.6, ls="-")
    ax.axhline(realized, color=COLORS["realized"], lw=1.8, ls="-")
    ax.axhline(lth, color=COLORS["lth"], lw=1.6, ls="-")

    # Зона опоры между realized и LTH — светло-зелёная полоса.
    ax.axhspan(lth, realized, color=COLORS["realized"], alpha=0.08)
    ax.text(daily.index[int(len(daily) * 0.02)], (lth + realized) / 2,
            "зона опоры", color=COLORS["realized"], fontsize=10, va="center")

    # Подписи прямо на линиях, каждая цветом своей линии, с белой
    # подложкой, чтобы линия цены не перечеркивала текст. STH и MA
    # идут рядом (~$71,5k и ~$70,7k), поэтому их разводим по краям:
    # STH — слева над линией, MA — справа под линией.
    x_left = daily.index[int(len(daily) * 0.02)]
    label_box = dict(facecolor="white", edgecolor="none", alpha=0.75, pad=1.5)
    ax.text(x_left, sth, f"STH realized — сопротивление ({money(sth)})",
            color=COLORS["sth"], fontsize=10, va="bottom", bbox=label_box)
    ax.text(x_left, realized, f"Realized price — опора ({money(realized)})",
            color=COLORS["realized"], fontsize=10, va="bottom", bbox=label_box)
    ax.text(x_left, lth, f"LTH realized — глубокая опора ({money(lth)})",
            color=COLORS["lth"], fontsize=10, va="top", bbox=label_box)
    ax.annotate(f"30-недельная средняя ({money(ma30w)})", (weekly.index[-1], ma30w),
                xytext=(-8, -16), textcoords="offset points", fontsize=10,
                color="#666666", ha="right", va="top", bbox=label_box)

    # Точка текущей цены — чтобы было видно, где мы относительно уровней.
    ax.scatter([daily.index[-1]], [price], color="#222222", s=40, zorder=5)
    # Подпись СЛЕВА от точки: справа она обрезается краем графика.
    ax.annotate(f"сейчас {money(price)}", (daily.index[-1], price),
                xytext=(-10, 12), textcoords="offset points", fontsize=11,
                fontweight="bold", ha="right")
    # Подпись линии цены — под точкой, чтобы не спорить с подписью realized.
    ax.annotate("BTC, дневные закрытия", (daily.index[-1], price),
                xytext=(-10, -22), textcoords="offset points", fontsize=10,
                color="#222222", ha="right", va="top", bbox=label_box)

    # --- Правая панель: URPD — столбики предложения по цене. ---
    # Общая ось цены: видно, где цена относительно кластеров монет.
    if ax_u is not None and urpd:
        prof, urpd_date, urpd_close, total_supply = urpd
        ymin, ymax = ax.get_ylim()
        bars = sorted((b, v) for b, v in prof.items() if ymin <= b < ymax)
        if bars:
            ax_u.barh([b + 500 for b, v in bars], [v for b, v in bars],
                      height=900, color="#5b8def")
            top_b, top_v = max(bars, key=lambda kv: kv[1])
            ax_u.barh([top_b + 500], [top_v], height=900, color="#e06565")
            # Место под подпись: расширяем ось, чтобы текст не обрезался краем.
            ax_u.set_xlim(0, max(v for _, v in bars) * 1.45)
            ax_u.annotate(f"{money(top_b)}: {top_v:,.0f} BTC\n({100 * top_v / total_supply:.1f}%)",
                          (top_v, top_b + 500), xytext=(8, 0),
                          textcoords="offset points", fontsize=9, va="center")
        ax_u.set_xlabel("URPD: предложение, BTC")
        ax_u.set_title(f"URPD на {urpd_date}", fontsize=11)
        ax_u.tick_params(axis="y", labelleft=False)
        ax_u.grid(True, axis="x", alpha=0.3)

    ax.set_title(f"BTC — цена и ончейн-уровни себестоимости\n"
                 f"уровни на {levels_date}, цена на {last_day}", fontsize=13)
    ax.set_ylabel("USD")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(args.out, dpi=150)
    print(f"График сохранён: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
