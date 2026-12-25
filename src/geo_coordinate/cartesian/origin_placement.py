from __future__ import annotations

from enum import Enum

import numpy as np
from numpy.typing import NDArray

from ..coordinates import GeoCoordinates
from .earth_centered import EarthCenteredCoordinates
from .geocentric_conversion import GeocentricConversion
from .geodetic_position import GeodeticPosition


class OriginPlacement(Enum):
    """
    Where a tangent frame built around a set of places puts its origin.

    Either way the origin is a latitude, longitude and ellipsoidal height among the
    places, so the frame is tangent to the ellipsoid right under them.

    Attributes
    ----------
    CENTROID
        The mean of the places in Earth-centred coordinates, which keeps local
        coordinates as small as possible on average.
    MEDIAN
        The median latitude, longitude and height of the places, which a minority of
        gross errors, such as wrong GPS fixes, cannot pull away. Longitudes are taken
        around their circular mean, so places across the antimeridian are no
        exception.
    """

    CENTROID = "centroid"
    MEDIAN = "median"

    def locate(
        self, position: GeodeticPosition, conversion: GeocentricConversion
    ) -> GeodeticPosition:
        """
        Return the origin of a set of places.

        Parameters
        ----------
        position : GeodeticPosition
            At least one place, with its height above the ellipsoid.
        conversion : GeocentricConversion
            The conversion on the ellipsoid of the places.

        Returns
        -------
        GeodeticPosition
            The origin, a single position.

        Raises
        ------
        ValueError
            If `position` is empty.
        """
        if len(position) == 0:
            raise ValueError("position must hold at least one place")
        match self:
            case OriginPlacement.CENTROID:
                points: NDArray[np.float64] = conversion.position_to_earth_centered(position).points
                return conversion.to_geodetic(
                    EarthCenteredCoordinates.from_points(np.mean(points, axis=0)[np.newaxis])
                )
            case OriginPlacement.MEDIAN:
                longitudes: NDArray[np.float64] = np.radians(position.coordinates.longitude.degree)
                reference: float = float(
                    np.arctan2(np.sum(np.sin(longitudes)), np.sum(np.cos(longitudes)))
                )
                offsets: NDArray[np.float64] = (longitudes - reference + np.pi) % (
                    2.0 * np.pi
                ) - np.pi
                longitude: float = (
                    float(np.degrees(reference + np.median(offsets))) + 180.0
                ) % 360.0 - 180.0
                return GeodeticPosition(
                    coordinates=GeoCoordinates.from_degrees(
                        latitude=np.array([np.median(position.coordinates.latitude.degree)]),
                        longitude=np.array([longitude]),
                    ),
                    ellipsoidal_height=np.array([np.median(position.ellipsoidal_height)]),
                )
