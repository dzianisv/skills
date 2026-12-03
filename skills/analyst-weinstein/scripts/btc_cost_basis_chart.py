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

Плюс скрипт печатает MVRV — отношение цены к realized price:
около 1.0 — средний держатель в ноль; ниже 1 — зона дна прошлых
циклов; выше ~3.5 — перегрев. И STH-MVRV — то же для недавних
покупателей: ниже 1 — они в среднем в минусе.

Откуда брать свежие уровни
---------------------------
Бесплатного API у Glassnode нет, поэтому уровни задаются вручную
(флаги --realized, --sth, --lth) и ВСЕГДА печатаются с датой.
Значения по умолчанию — Glassnode на 1 декабря 2026 года, они
устаревают с каждым днём: обновляйте их перед запуском со свежих
источников — bitcoinhub.asia (раздел on-chain, данные BGeometrics),
CoinGlass (STH-MVRV), faro.io (данные Glassnode).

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
import sys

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


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--realized", type=float, default=DEFAULTS["realized"],
                   help="realized price (средняя себестоимость всех монет)")
    p.add_argument("--sth", type=float, default=DEFAULTS["sth"],
                   help="STH realized price (себестоимость недавних покупателей, <155 дней)")
    p.add_argument("--lth", type=float, default=DEFAULTS["lth"],
                   help="LTH realized price (себестоимость долгосрочных держателей, 155+ дней)")
    p.add_argument("--levels-date", default=DEFAULTS["levels_date"],
                   help="дата, на которую даны уровни (YYYY-MM-DD)")
    p.add_argument("--days", type=int, default=365,
                   help="сколько дней цены показать (по умолчанию 365)")
    p.add_argument("--out", default="btc_cost_basis.png",
                   help="куда сохранить график (PNG)")
    args = p.parse_args()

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
    mvrv = price / args.realized
    sth_mvrv = price / args.sth

    # --- Печать цифр в текст (для голоса текст надёжнее, чем озвучка чисел). ---
    print(f"BTC {money(price)} на {last_day} (дневное закрытие Yahoo Finance)")
    print(f"Уровни себестоимости на {args.levels_date} (Glassnode):")
    print(f"  источник: realized — bitcoinhub.asia (BGeometrics); STH/LTH — сводка Glassnode 1 дек 2026")
    print(f"  realized price (все монеты)      {money(args.realized)} — опора")
    print(f"  STH realized (покупатели <155 дн) {money(args.sth)} — сопротивление сверху")
    print(f"  LTH realized (держатели 155+ дн)  {money(args.lth)} — глубокая опора")
    print(f"  MVRV (цена / realized)            {mvrv:.2f} — 1.0 значит средний держатель в ноль")
    print(f"  STH-MVRV (цена / STH)             {sth_mvrv:.2f} — ниже 1: недавние покупатели в минусе")
    print(f"  30-недельная средняя              {money(ma30w)} (цена {((price / ma30w - 1) * 100):+.1f}% к ней)")
    print(f"  Расстояние до realized:           {((price / args.realized - 1) * 100):+.1f}%")
    print(f"  Расстояние до STH (стена сверху): {((price / args.sth - 1) * 100):+.1f}%")
    print(f"  Расстояние до LTH:                {((price / args.lth - 1) * 100):+.1f}%")

    # --- График: подписи стоят прямо на уровнях, легенды нет. ---
    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.plot(daily.index, daily.values, color="#222222", lw=1.4)

    # 30-недельная средняя — пунктиром, чтобы не спорить с уровнями себестоимости.
    ax.plot(weekly.index, weekly.rolling(30).mean().values,
            color="#666666", lw=1.2, ls="--")

    # Три ончейн-уровня: горизонтальные линии через весь график.
    ax.axhline(args.sth, color=COLORS["sth"], lw=1.6, ls="-")
    ax.axhline(args.realized, color=COLORS["realized"], lw=1.8, ls="-")
    ax.axhline(args.lth, color=COLORS["lth"], lw=1.6, ls="-")

    # Зона опоры между realized и LTH — светло-зелёная полоса.
    ax.axhspan(args.lth, args.realized, color=COLORS["realized"], alpha=0.08)
    ax.text(daily.index[int(len(daily) * 0.02)], (args.lth + args.realized) / 2,
            "зона опоры", color=COLORS["realized"], fontsize=10, va="center")

    # Подписи прямо на линиях, каждая цветом своей линии, с белой
    # подложкой, чтобы линия цены не перечеркивала текст. STH и MA
    # идут рядом (~$71,5k и ~$70,7k), поэтому их разводим по краям:
    # STH — слева над линией, MA — справа под линией.
    x_left = daily.index[int(len(daily) * 0.02)]
    label_box = dict(facecolor="white", edgecolor="none", alpha=0.75, pad=1.5)
    ax.text(x_left, args.sth, f"STH realized — сопротивление ({money(args.sth)})",
            color=COLORS["sth"], fontsize=10, va="bottom", bbox=label_box)
    ax.text(x_left, args.realized, f"Realized price — опора ({money(args.realized)})",
            color=COLORS["realized"], fontsize=10, va="bottom", bbox=label_box)
    ax.text(x_left, args.lth, f"LTH realized — глубокая опора ({money(args.lth)})",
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

    ax.set_title(f"BTC — цена и ончейн-уровни себестоимости\n"
                 f"уровни на {args.levels_date}, цена на {last_day}", fontsize=13)
    ax.set_ylabel("USD")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(args.out, dpi=150)
    print(f"График сохранён: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
