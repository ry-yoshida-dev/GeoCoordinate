# coordinate_text

## Overview

The two coordinates of a place written as free text, as people type them or copy them from maps and documents: decimal or sexagesimal, with hemisphere letters or axis labels, in Japanese or full-width characters, with thousands separators. `GeoCoordinate.from_text` and `PlaneCoordinates.from_text` read them as a latitude and longitude, or as a point on a projected CRS.

## Components

| Component | Description |
|-----------|-------------|
| [text.py](./text.py) | `CoordinateText`, normalization and parsing of a text into two coordinates, and the north and east axes they measure |
| [component.py](./component.py) | `CoordinateTextComponent`, one coordinate as written, with its label and whether it is an angle |
| [axis_direction.py](./axis_direction.py) | `AxisDirection`, the north and east directions coordinates grow in |

## Examples

```python
from geo_coordinate import GeoCoordinate, JapanPlaneRectangularZone, PlaneCoordinates

GeoCoordinate.from_text("北緯35度40分52.32秒 東経139度46分1.56秒")
GeoCoordinate.from_text("139.7671, 35.6812")  # longitude first, as GeoJSON writes it

point = PlaneCoordinates.from_text("X=-35,367.23 Y=-5,995.18", JapanPlaneRectangularZone(9))
print(point.survey_x, point.survey_y)  # [-35367.23] [-5995.18]
```
