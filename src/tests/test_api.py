import datetime
import decimal

import pytest
from django.urls import reverse

from . import factories

pytestmark = pytest.mark.django_db

D = decimal.Decimal


class TestGenerationLineChart:
    def test_labels_mark_each_hour(self, client):
        body = client.get(reverse("generation_line_chart")).json()

        assert "error" not in body
        assert len(body["labels"]) == 96
        assert body["labels"][:5] == ["0", "", "", "", "1"]

    @pytest.mark.parametrize(
        "key, label",
        [("yesterday", "Yesterday"), ("today", "Today"), ("last_year_today", "One Year Ago Today")],
    )
    def test_series_are_empty_with_empty_database(self, client, key, label):
        body = client.get(reverse("generation_line_chart")).json()

        assert body[key] == {"label": label, "data": []}

    def test_returns_readings_in_order(self, client, roof):
        yesterday = datetime.datetime.combine(datetime.date.today() - datetime.timedelta(days=1), datetime.time())
        factories.GenerationReadingFactory(
            generator=roof, occurred_at=yesterday.replace(hour=12, minute=15), kwh=D("0.300")
        )
        factories.GenerationReadingFactory(generator=roof, occurred_at=yesterday.replace(hour=12), kwh=D("0.250"))

        response = client.get(reverse("generation_line_chart"))

        assert response.status_code == 200
        assert response.json()["yesterday"]["data"] == ["0.250", "0.300"]


def test_generation_summary_returns_totals(client, roof, today_at):
    factories.GenerationReadingFactory(generator=roof, occurred_at=today_at(0, 15), kwh=D("1.500"))
    factories.GenerationReadingFactory(
        generator=roof, occurred_at=today_at(0, 15) - datetime.timedelta(days=3), kwh=D("2.000")
    )

    response = client.get(reverse("generation_summary"))

    assert response.status_code == 200
    assert response.json() == {"total_generation": "3.500", "today_generation": "1.500"}
