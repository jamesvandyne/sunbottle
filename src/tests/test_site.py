import datetime
import decimal

import pytest
from django.urls import reverse

from . import factories

pytestmark = pytest.mark.django_db

D = decimal.Decimal


def _template_names(response) -> list[str]:
    return [template.name for template in response.templates]


class TestIndexPage:
    def test_renders_with_empty_database(self, client):
        response = client.get(reverse("home"))

        assert response.status_code == 200
        assert "site/index.html" in _template_names(response)
        assert response.context["generation"]["today"] == 0
        assert response.context["batteries"] == []

    def test_shows_todays_and_yesterdays_totals(self, client, roof, garage, today_at):
        yesterday = today_at(10) - datetime.timedelta(days=1)
        factories.GenerationReadingFactory(generator=roof, occurred_at=today_at(0, 15), kwh=D("1.250"))
        factories.GenerationReadingFactory(generator=roof, occurred_at=today_at(0, 30), kwh=D("0.750"))
        factories.GenerationReadingFactory(generator=roof, occurred_at=yesterday, kwh=D("3.000"))
        factories.ConsumptionReadingFactory(occurred_at=today_at(0, 15), kwh=D("0.500"))
        factories.ElectricityPurchaseFactory(occurred_at=today_at(0, 15), kwh=D("0.200"))
        factories.ElectricitySaleFactory(occurred_at=today_at(0, 15), kwh=D("1.000"))
        factories.BatteryLevelReadingFactory(
            battery=garage,
            occurred_at=datetime.datetime.now() - datetime.timedelta(hours=2),
            charge_percent=D("55.000"),
        )

        response = client.get(reverse("home"))

        assert response.status_code == 200
        context = response.context
        assert context["generation"]["today"] == D("2")
        assert context["generation"]["yesterday"] == D("3")
        assert context["consumption"]["today"] == D("0.5")
        assert context["buying"] == D("0.2")
        assert context["selling"]["kwh"] == D("1")
        assert context["all_time_kwh"] == D("5")
        assert context["batteries"] == [{"capacity": D("6.50"), "current_charge": D("55")}]


class TestSavingsPage:
    def test_renders_with_empty_database(self, client):
        response = client.get(reverse("savings"))

        assert response.status_code == 200
        assert "site/savings.html" in _template_names(response)
        assert response.context["lifetime_savings"] == 0

    def test_renders_with_readings(self, client, roof):
        occurred_at = datetime.datetime(2022, 10, 20, 12)
        factories.GenerationReadingFactory(generator=roof, occurred_at=occurred_at, kwh=D("5.000"))
        factories.ConsumptionReadingFactory(occurred_at=occurred_at, kwh=D("4.000"))
        factories.ElectricityPurchaseFactory(occurred_at=occurred_at, kwh=D("1.000"))
        factories.ElectricitySaleFactory(occurred_at=occurred_at, kwh=D("2.000"))

        response = client.get(reverse("savings"))

        assert response.status_code == 200
        assert response.context["lifetime_savings"] > 0


def test_admin_login_page_renders(client):
    assert client.get(reverse("admin:login")).status_code == 200
