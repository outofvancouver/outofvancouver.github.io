"""The fare and deal records that the rest of the project works with."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, kw_only=True)
class Fare:
    seen_on: date
    region: str
    airport: str
    city: str
    country: str
    departs: date
    returns: date | None
    price: float
    stops: int | None
    airline: str

    @property
    def is_nonstop(self):
        return self.stops == 0

    @property
    def place(self):
        """Identifies a city across its airports, such as London's LHR and LGW."""
        return self.city, self.country


@dataclass(frozen=True, kw_only=True)
class Deal(Fare):
    usual_price: float | None  # None until there is enough price history
    price_limit: float | None  # the region's limit, used until then

    @property
    def price_ratio(self):
        """Price relative to what it's judged against. Lower is a better deal."""
        return self.price / (self.usual_price or self.price_limit)


def cheapest_by(key, fares):
    """Map each key to its cheapest fare."""
    cheapest = {}
    for fare in fares:
        group = key(fare)
        if group not in cheapest or fare.price < cheapest[group].price:
            cheapest[group] = fare
    return cheapest
