# Create your models here.
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Allows us to extend the default user model to add application specific
    behaviour.

    See the following guide where it's easier to abstract user at the start
    of the project:

    https://docs.djangoproject.com/en/6.0/topics/auth/customizing/#using-a-custom-user-model-when-starting-a-project
    """

    pass


class BoxGroup():
    """
    Represents a collection of boxes.

    NOT a model used in the database.
    """

    boxes: list[Box]

class DimensionMeasurementGroup():
    """
    Represents a collection of dimension measurements.

    NOT a model used in the database.
    """

    # TODO: confusing name
    dimensions: list[DimensionMeasurementGroup]

class WeightMeasurementGroup():
    """
    Represents a collection of weight measurements.

    NOT a model used in the database.
    """

    weights: list[WeightMeasurement]

class Box(models.Model):
    """
    Represents a cardboard box to be sorted.
    """

    # The product's display name
    product_name = models.CharField(max_length=128)
    company = models.CharField(max_length=128)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.product_name}, {self.company}"

class DimensionsMeasurement(models.Model):
    """
    Represents a single measurement taking of a box's dimensions.
    """

    box = models.ForeignKey(
        Box, on_delete=models.CASCADE, related_name="dimensions_measurement"
    )

    width_m = models.FloatField()
    height_m = models.FloatField()
    length_m = models.FloatField()

    def __str__(self) -> str:
        return f"{self.box} measured at {self.width_m:.4f}x{self.height_m:.4f}x{self.length_m:.4f} meters"

class WeightMeasurement(models.Model):
    """
    Represents a single measurement taking of a box's weight.
    """

    box = models.ForeignKey(
        Box, on_delete=models.CASCADE, related_name="weight_measurement"
    )

    mass_kg = models.FloatField()

    def __str__(self) -> str:
        return f"{self.box} measured at {self.mass_kg:.4f} kilograms"
