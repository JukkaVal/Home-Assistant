"""Utility functions for working with hourly electricity prices.

This module keeps the logic separate from the CLI so it can be imported
from other scripts or used in tests. Prices are expected in EUR/MWh
because Nord Pool spot prices are commonly published that way; helper
functions convert to the more familiar c/kWh when presenting values to
humans.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import csv


@dataclass(frozen=True)
class PricePoint:
    """Represents the spot price for a specific hour."""

    start: datetime
    eur_per_mwh: float

    @property
    def cents_per_kwh(self) -> float:
        """Return the price expressed in cents/kWh."""

        return (self.eur_per_mwh / 1000) * 100


class PriceTable:
    """Collection of hourly spot prices with convenience helpers."""

    def __init__(self, prices: Iterable[PricePoint]):
        self._prices = sorted(prices, key=lambda item: item.start)

    def price_at(self, moment: datetime) -> PricePoint:
        """Return the price that applies to the provided moment.

        The CSV data uses whole hours. To keep lookups straightforward we
        compare the moment down to the hour instead of the exact minute.
        """

        for price in self._prices:
            if price.start.year == moment.year and price.start.month == moment.month and price.start.day == moment.day and price.start.hour == moment.hour:
                return price
        raise LookupError(f"Price not found for {moment.isoformat(timespec='minutes')}")

    def cheapest_hours(self, count: int) -> List[PricePoint]:
        """Return the N cheapest hours sorted from cheapest to expensive."""

        if count <= 0:
            return []
        return sorted(self._prices, key=lambda item: item.eur_per_mwh)[:count]

    def total_cost_for_profile(self, consumption_profile: Dict[int, float]) -> Tuple[float, List[Tuple[PricePoint, float]]]:
        """Calculate total cost for a 24h consumption profile.

        Args:
            consumption_profile: Mapping of hour -> kWh consumption.

        Returns:
            Tuple of (total_cost_eur, breakdown).
            Breakdown entries contain the matched PricePoint and kWh used.
        """

        breakdown: List[Tuple[PricePoint, float]] = []
        total = 0.0
        for hour, kwh in sorted(consumption_profile.items()):
            matching = [price for price in self._prices if price.start.hour == hour]
            if not matching:
                raise LookupError(f"Price for hour {hour:02d}:00 missing from dataset")
            price = matching[0]
            cost = kwh * (price.eur_per_mwh / 1000)
            total += cost
            breakdown.append((price, kwh))
        return total, breakdown


def load_prices_from_csv(path: Path) -> PriceTable:
    """Load hourly spot prices from a CSV file.

    The file must contain ``datetime`` and ``eur_per_mwh`` columns. The
    datetime is parsed with ``fromisoformat`` to keep the format readable
    for humans editing the data.
    """

    records: List[PricePoint] = []
    with path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            records.append(
                PricePoint(
                    start=datetime.fromisoformat(row["datetime"]),
                    eur_per_mwh=float(row["eur_per_mwh"]),
                )
            )
    return PriceTable(records)


def parse_consumption_profile(raw: str) -> Dict[int, float]:
    """Parse hour=kWh pairs (e.g. ``"07=1.2,08=0.7"``) into a dict."""

    profile: Dict[int, float] = {}
    if not raw:
        return profile
    for entry in raw.split(","):
        hour_part, value_part = entry.split("=")
        hour = int(hour_part)
        if hour < 0 or hour > 23:
            raise ValueError(f"Hour must be between 0-23, got {hour}")
        profile[hour] = float(value_part)
    return profile
