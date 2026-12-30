"""The fare and deal records that the rest of the project works with."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, kw_only=True)
class Fare:
    seen_on: date
    airport: str
    city: str
    country: str
    departs: date
    returns: date | None
    price: float
    stops: int | None
    airline: str

    @property
    def market(self):
        """Fares are only comparable for the same destination and travel month."""
        return self.airport, self.departs.year, self.departs.month


@dataclass(frozen=True, kw_only=True)
class Deal(Fare):
    reason: str


def cheapest_by(key, fares):
    """Map each key to its cheapest fare."""
    cheapest = {}
    for fare in fares:
        group = key(fare)
        if group not in cheapest or fare.price < cheapest[group].price:
            cheapest[group] = fare
    return cheapest
