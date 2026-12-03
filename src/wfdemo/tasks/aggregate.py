import logfire
from render_sdk import Workflows

from wfdemo.models import Box, BoxGroup, DimensionMeasurementGroup, DimensionsMeasurement, WeightMeasurementGroup

app = Workflows()

# -----------------
# Helper Functions 
# -----------------

@app.task
async def calculate_box_volume_m3(dimensions: DimensionsMeasurement) -> float:
    """Task to calculate the volume of a box given its dimensions."""
    with logfire.span("calculate_box_volume_m3"):
        logfire.info("Calculating box volume", width_m=dimensions.width_m, height_m=dimensions.height_m, length_m=dimensions.length_m)
        result = dimensions.width_m * dimensions.height_m * dimensions.length_m
        logfire.info("Volume calculated", result=result)
        return result

@app.task
async def calculate_group_volume_m3(group_dimensions: DimensionMeasurementGroup) -> float:
    """Task to calculate a group's total volume."""
    with logfire.span("calculate_group_volume_m3"):
        logfire.info("Calculating group volume", dimensions=group_dimensions)

        group_volumes = [calculate_box_volume_m3(dimensions) for dimensions in group_dimensions.dimensions]

        total_volume = sum(volume for volume in group_volumes)
        
        logfire.info("Group volume calculated", result=total_volume)
        return total_volume

@app.task
async def calculate_box_surface_area_m2(dimensions: DimensionsMeasurement) -> float:
    """Calculates the surface area of a box given its dimensions."""
    with logfire.span("calculate_box_surface_area_m2"):
        logfire.info("Calculating box surface area", width_m=dimensions.width_m, height_m=dimensions.height_m, length_m=dimensions.length_m)
        result = (dimensions.width_m * dimensions.height_m + dimensions.width_m * dimensions.length_m + dimensions.height_m * dimensions.length_m) * 2
        logfire.info("Volume calculated", result=result)
        return result

@app.task 
async def calculate_group_mass_kg(group_weights: WeightMeasurementGroup) -> float:
    """Task to calculate a group's total weight."""
    with logfire.span("calculate_group_mass_kg"):
        logfire.info("Calculating group mass", weights=group_weights.weights)
        total_mass_kg = sum(measurement.mass_kg for measurement in group_weights.weights)
        logfire.info("Group mass calculated", result=total_mass_kg)
        return total_mass_kg

# -----------------
# Tasks
# -----------------

    boxes = populate_box_datas
    group_boxes(boxes)

@app.task
async def group_boxes(boxes: list[Box]) -> tuple[list[BoxGroup], list[Box]]:
    """Groups the given boxes as best it can, into a list of groups, and a list of outliers."""
    groups: list[BoxGroup] = []
    outliers: list[Box] = []