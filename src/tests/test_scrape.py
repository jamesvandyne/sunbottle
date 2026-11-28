"""
Exercise the scrape → record path with fake retrievers, so no browser or Sharp login is needed.
"""

import datetime
import decimal
from unittest import mock

import pytest
from django.core import management

from sunbottle.application.scrape import _electricity
from sunbottle.data.electricity import models
from sunbottle.domain.electricity import buysell, consumption, generation, storage

pytestmark = pytest.mark.django_db

D = decimal.Decimal
READING_AT = datetime.datetime(2023, 6, 1, 12, 0)


class FakeGenerationRetriever(generation.GenerationRetriever):
    def retrieve(self, browser=None, date=None):
        return [generation.GenerationReading(occurred_at=READING_AT, kwh=D("1.234"))]


class FakeStorageRetriever(storage.StorageRetriever):
    def retrieve(self, browser=None, date=None):
        return [storage.StorageReading(occurred_at=READING_AT, charge=D("80.000"))]


class FakeBuySellRetriever(buysell.BuySellRetriever):
    def retrieve(self, browser=None, date=None):
        return [
            buysell.BuyReading(occurred_at=READING_AT, kwh=D("0.100")),
            buysell.SellReading(occurred_at=READING_AT, kwh=D("0.900")),
        ]


class FakeConsumptionRetriever(consumption.ConsumptionRetriever):
    def retrieve(self, browser=None, date=None):
        return [consumption.ConsumptionReading(occurred_at=READING_AT, kwh=D("0.400"))]


@pytest.fixture(autouse=True)
def fake_retrievers(settings):
    settings.GENERATION_RETRIEVER_CLASS = f"{__name__}.FakeGenerationRetriever"
    settings.STORAGE_RETRIEVER_CLASS = f"{__name__}.FakeStorageRetriever"
    settings.BUYSELL_RETRIEVER_CLASS = f"{__name__}.FakeBuySellRetriever"
    settings.CONSUMPTION_RETRIEVER_CLASS = f"{__name__}.FakeConsumptionRetriever"


@pytest.fixture(autouse=True)
def browser(monkeypatch):
    fake_browser = mock.MagicMock(name="browser")
    monkeypatch.setattr(_electricity, "_get_browser", lambda: fake_browser)
    return fake_browser


@pytest.fixture(autouse=True)
def devices(roof, garage):
    """scrape_everything only records readings for registered generators and batteries."""


def test_scrape_everything_records_all_reading_types(roof, browser):
    management.call_command("scrape_everything")

    reading = models.GenerationReading.objects.get()
    assert reading.kwh == D("1.234")
    assert reading.generator == roof
    assert models.BatteryLevelReading.objects.get().charge_percent == D("80.000")
    assert models.ElectricityPurchase.objects.get().kwh == D("0.100")
    assert models.ElectricitySale.objects.get().kwh == D("0.900")
    assert models.ConsumptionReading.objects.get().kwh == D("0.400")
    browser.quit.assert_called_once()


@pytest.mark.parametrize(
    "model",
    [
        models.GenerationReading,
        models.BatteryLevelReading,
        models.ElectricityPurchase,
        models.ElectricitySale,
        models.ConsumptionReading,
    ],
)
def test_scrape_everything_is_idempotent(model):
    management.call_command("scrape_everything")
    management.call_command("scrape_everything", "2023-06-01")

    assert model.objects.count() == 1


def test_scrape_consumption_range_records_each_day(capsys):
    management.call_command("scrape_consumption_range", "2023-06-01", "2023-06-04")

    assert capsys.readouterr().out.splitlines() == ["Scraping 2023-06-01", "Scraping 2023-06-02", "Scraping 2023-06-03"]
    # Fake returns the same timestamp every day, so update_or_create keeps one row.
    assert models.ConsumptionReading.objects.count() == 1
