"""
factory_boy factories for the electricity models.

Defaults are deterministic: readings are spaced 15 minutes apart from a fixed start, so unique
`occurred_at` constraints never collide. Tests that care about a value pass it explicitly.
"""

import datetime
import decimal

import factory

from sunbottle.data.electricity import models

READINGS_START = datetime.datetime(2023, 1, 1)


def _reading_time(n: int) -> datetime.datetime:
    return READINGS_START + datetime.timedelta(minutes=15 * n)


class GeneratorFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.Generator

    name = factory.Sequence(lambda n: f"Generator {n}")


class BatteryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.Battery

    name = factory.Sequence(lambda n: f"Battery {n}")
    capacity = decimal.Decimal("6.50")


class GenerationReadingFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.GenerationReading

    generator = factory.SubFactory(GeneratorFactory)
    kwh = decimal.Decimal("0.500")
    occurred_at = factory.Sequence(_reading_time)


class BatteryLevelReadingFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.BatteryLevelReading

    battery = factory.SubFactory(BatteryFactory)
    charge_percent = decimal.Decimal("50.000")
    occurred_at = factory.Sequence(_reading_time)


class ConsumptionReadingFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.ConsumptionReading

    kwh = decimal.Decimal("0.500")
    occurred_at = factory.Sequence(_reading_time)


class ElectricityPurchaseFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.ElectricityPurchase

    kwh = decimal.Decimal("0.500")
    occurred_at = factory.Sequence(_reading_time)


class ElectricitySaleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = models.ElectricitySale

    kwh = decimal.Decimal("0.500")
    occurred_at = factory.Sequence(_reading_time)
