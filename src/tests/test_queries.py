import datetime
import decimal

import pytest

from sunbottle.domain.electricity import queries

from . import factories

D = decimal.Decimal
FIRST_PERIOD_START = datetime.date(2022, 10, 15)  # settings.FIRST_BILLING_PERIOD_START default


def test_billing_periods_are_contiguous_months():
    periods = list(queries.get_billing_period_ranges())

    assert periods[0] == (datetime.date(2022, 10, 15), datetime.date(2022, 11, 14))
    assert periods[1] == (datetime.date(2022, 11, 15), datetime.date(2022, 12, 14))
    for (_, previous_end), (next_start, _) in zip(periods, periods[1:]):
        assert previous_end + datetime.timedelta(days=1) == next_start
    assert periods[-1][0] < datetime.date.today()


@pytest.mark.parametrize(
    "lookup, date, expected",
    [
        # Exact date match
        (queries.get_fuel_adjustment_charge, datetime.date(2022, 11, 15), D("11.92")),
        (queries.get_renewable_charge, datetime.date(2023, 5, 15), D("1.40")),
        # Falls back to the latest earlier charge
        (queries.get_fuel_adjustment_charge, datetime.date(2030, 1, 15), D("6.54")),
        (queries.get_renewable_charge, datetime.date(2030, 1, 15), D("1.40")),
    ],
)
def test_charge_lookup(lookup, date, expected):
    assert lookup(date) == expected


def test_base_cost_within_first_tier():
    assert queries.get_base_cost(FIRST_PERIOD_START, D("100")) == D("1968.00")


def test_total_cost_adds_fuel_and_renewable_charges():
    # 100 kWh * (19.68 base + 9.72 fuel adjustment + 3.45 renewable)
    assert queries.get_total_cost(FIRST_PERIOD_START, D("100")) == D("3285.00")


@pytest.mark.django_db
class TestBillingPeriodStats:
    def test_empty_database_has_zero_savings(self):
        periods = queries.get_billing_period_stats()

        assert len(periods) == len(list(queries.get_billing_period_ranges()))
        assert all(period.total_savings == 0 for period in periods)

    def test_aggregates_readings_into_first_period(self, roof):
        day = datetime.datetime(2022, 10, 20)
        factories.GenerationReadingFactory(generator=roof, occurred_at=day.replace(hour=11), kwh=D("3.000"))
        factories.GenerationReadingFactory(generator=roof, occurred_at=day.replace(hour=12), kwh=D("2.000"))
        factories.ConsumptionReadingFactory(occurred_at=day.replace(hour=12), kwh=D("10.000"))
        factories.ElectricityPurchaseFactory(occurred_at=day.replace(hour=12), kwh=D("4.000"))
        factories.ElectricitySaleFactory(occurred_at=day.replace(hour=12), kwh=D("2.000"))
        # Outside the first period: must not be counted in it.
        factories.GenerationReadingFactory(
            generator=roof, occurred_at=datetime.datetime(2022, 11, 15, 12), kwh=D("7.000")
        )

        first, second = queries.get_billing_period_stats()[:2]

        assert first.start_at == datetime.datetime(2022, 10, 15)
        assert first.end_at == datetime.datetime(2022, 11, 14, 23, 59, 59)
        assert first.total_generation == D("5")
        assert first.total_consumption == D("10")
        assert first.total_sold == D("2")
        # 10 kWh * 32.85 = 328.5 ; 4 kWh * 32.85 = 131.4 ; 2 kWh * FIT 17 = 34 (rounded to whole yen, ROUND_05UP)
        assert first.total_cost == D("328")
        assert first.actual_cost == D("131")
        assert first.sold_price == D("34")
        assert first.generation_savings == D("197")
        assert first.total_savings == D("231")
        assert first.daily_data[day] == {"generation": D("5"), "consumption": D("10"), "bought": D("4"), "sold": D("2")}
        assert len(first.daily_data) == 31
        assert second.total_generation == D("7")
