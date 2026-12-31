from dataclasses import replace
from datetime import date

import pytest

from flight_deals.fares import Fare
from flight_deals.settings import load_config
from flight_deals.storage import FareStore

TODAY = date(2026, 12, 30)
LONDON = Fare(
    seen_on=TODAY, region="Europe", airport="LGW", city="London", country="United Kingdom",
    departs=date(2027, 3, 3), returns=date(2027, 3, 10),
    price=900.0, stops=0, airline="Example Air",
)


@pytest.fixture
def config():
    return load_config()


@pytest.fixture
def store(tmp_path):
    return FareStore(tmp_path / "data")


@pytest.fixture
def today():
    return TODAY


@pytest.fixture
def make_fare():
    return lambda **changes: replace(LONDON, **changes)
