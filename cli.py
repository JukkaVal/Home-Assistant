"""Komentorivityökalu sähkön tuntihintojen tarkasteluun.

Esimerkkikäyttöjä:

1) Tulosta tämän hetken hinta oletusdatan pohjalta:
   python cli.py current

2) Laske yksinkertainen kulutusprofiili (kWh per tunti) ja kokonaishinta:
   python cli.py plan --consumption "07=1.5,08=0.7,18=2.3"

3) Etsi päivän kolme halvinta tuntia:
   python cli.py cheapest --count 3
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from electricity_meter import (
    PricePoint,
    load_prices_from_csv,
    parse_consumption_profile,
)

DATA_PATH = Path("data/spot_prices.csv")


def _format_price(point: PricePoint) -> str:
    cents = point.cents_per_kwh
    return f"{point.start:%Y-%m-%d %H:%M} — {cents:.2f} c/kWh ({point.eur_per_mwh:.2f} €/MWh)"


def _format_breakdown_entry(point: PricePoint, kwh: float) -> str:
    cost = kwh * (point.eur_per_mwh / 1000)
    return f"klo {point.start:%H}:00: {kwh:.2f} kWh x {point.cents_per_kwh:.2f} c/kWh = {cost:.2f} €"


def handle_current(args: argparse.Namespace) -> None:
    table = load_prices_from_csv(args.prices)
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    price = table.price_at(now)
    print("Nykyinen tuntihinta:")
    print(_format_price(price))


def handle_cheapest(args: argparse.Namespace) -> None:
    table = load_prices_from_csv(args.prices)
    cheapest = table.cheapest_hours(args.count)
    if not cheapest:
        print("Määrän tulee olla suurempi kuin nolla.")
        return
    print(f"Päivän {len(cheapest)} halvinta tuntia:")
    for point in cheapest:
        print(" - " + _format_price(point))


def handle_plan(args: argparse.Namespace) -> None:
    table = load_prices_from_csv(args.prices)
    profile = parse_consumption_profile(args.consumption)
    total, breakdown = table.total_cost_for_profile(profile)
    print("Kulutusprofiilin kustannukset:")
    for point, kwh in breakdown:
        print(" - " + _format_breakdown_entry(point, kwh))
    print(f"Yhteensä: {total:.2f} €")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sähkönhinta mittari")
    parser.add_argument(
        "--prices",
        type=Path,
        default=DATA_PATH,
        help="Polku CSV-tiedostoon, jossa on tuntihinnat (oletus data/spot_prices.csv)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    current_parser = subparsers.add_parser("current", help="Näytä tämän hetken hinta")
    current_parser.set_defaults(func=handle_current)

    cheapest_parser = subparsers.add_parser("cheapest", help="Näytä halvimmat tunnit")
    cheapest_parser.add_argument("--count", type=int, default=3, help="Montako tuntia palautetaan")
    cheapest_parser.set_defaults(func=handle_cheapest)

    plan_parser = subparsers.add_parser("plan", help="Laske kustannus kulutusprofiilille")
    plan_parser.add_argument(
        "--consumption",
        required=True,
        help="Tuntikohtaiset kWh-arvot muodossa HH=kWh,HH=kWh",
    )
    plan_parser.set_defaults(func=handle_plan)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
