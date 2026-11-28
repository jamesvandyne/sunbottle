import datetime
import decimal

import pytest

from . import factories


@pytest.fixture
def roof(db):
    return factories.GeneratorFactory(name="Roof")


@pytest.fixture
def garage(db):
    return factories.BatteryFactory(name="Garage", capacity=decimal.Decimal("6.50"))


@pytest.fixture
def today_at():
    """
    Build a naive datetime for today at the given time (the project runs with USE_TZ=False).
    """

    def _today_at(hour: int, minute: int = 0) -> datetime.datetime:
        return datetime.datetime.combine(datetime.date.today(), datetime.time(hour, minute))

    return _today_at
