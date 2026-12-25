# cartesian

## Overview

Cartesian frames in meters: Earth-centred, Earth-fixed (ECEF) coordinates and coordinates tangent to the ellipsoid at an origin, east-north-up or north-east-down. Heights here are above the ellipsoid, as GNSS gives them; `Geoid` converts them to and from an `Altitude`.

## Components

| Component | Description |
|-----------|-------------|
| [earth_centered.py](./earth_centered.py) | `EarthCenteredCoordinates`, ECEF X, Y and Z and straight-line distances between them |
| [geocentric_conversion.py](./geocentric_conversion.py) | `GeocentricConversion`, geodetic positions to ECEF and back |
| [geodetic_position.py](./geodetic_position.py) | `GeodeticPosition`, coordinates with heights above the ellipsoid |
| [east_north_up.py](./east_north_up.py) | `EastNorthUp`, local coordinates with horizontal distance, slant range, azimuth and elevation angle |
| [local_tangent_plane.py](./local_tangent_plane.py) | `LocalTangentPlane`, exact rigid map between geodetic or ECEF coordinates and a frame tangent at an origin |
| [tangent_axes.py](./tangent_axes.py) | `TangentAxes`, east-north-up or north-east-down axes of a tangent frame |
| [origin_placement.py](./origin_placement.py) | `OriginPlacement`, the centroid or median of places as the origin of a tangent frame |
| [east_north_up_basis.py](./east_north_up_basis.py) | `EastNorthUpBasis`, east, north and up directions at many places |

## Examples

```python
import numpy as np

from geo_coordinate import GeoCoordinate, LocalTangentPlane

station = GeoCoordinate.from_degrees(35.6812, 139.7671)
plane = LocalTangentPlane(station, origin_ellipsoidal_height=40.0)

drone = plane.to_east_north_up(GeoCoordinate.from_degrees(35.6830, 139.7690), np.array([160.0]))
print(drone.east, drone.north, drone.up)  # [171.99...] [199.72...] [119.99...]
print(drone.azimuth.degree, drone.elevation_angle.degree)  # [40.73...] [24.47...]
```

A north-east-down frame centred among surveyed points on the Tokyo Datum, and the exact rotations from the east, north and up of each point into it:

```python
from geo_coordinate import (
    GeodeticCrs,
    GeodeticPosition,
    GeoCoordinates,
    OriginPlacement,
    TangentAxes,
)

points = GeodeticPosition(
    coordinates=GeoCoordinates.from_degrees(
        latitude=np.array([35.68, 35.69, 35.70]), longitude=np.array([139.76, 139.78, 139.77])
    ),
    ellipsoidal_height=np.array([10.0, 12.0, 15.0]),
)
frame = LocalTangentPlane.around(
    points, OriginPlacement.MEDIAN, TangentAxes.NORTH_EAST_DOWN, geodetic_crs=GeodeticCrs.TOKYO
)
local = frame.to_local(points)  # (3, 3) north, east and down in meters
rotations = frame.east_north_up_rotations(points.coordinates)  # (3, 3, 3)
```
