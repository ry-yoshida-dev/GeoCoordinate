from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import ClassVar

import numpy as np
from units import Angle, AngleUnit

from .altitude import Altitude
from .base import GeoCoordinateBase
from .coordinate_text import AxisDirection, CoordinateText, CoordinateTextComponent
from .hemisphere import LatitudeHemisphere, LongitudeHemisphere
from .sexagesimal import SexagesimalNotation


@dataclass(frozen=True, eq=False, repr=False)
class GeoCoordinate(GeoCoordinateBase):
    """
    A single geographic coordinate on the Earth.

    The latitude, longitude and optional altitude each hold exactly one
    element, so the coordinate broadcasts against a `GeoCoordinates` batch.

    Parameters
    ----------
    latitude : Angle
        The latitude, positive north of the equator, within [-90, 90] degrees.
    longitude : Angle
        The longitude, positive east of the prime meridian, within [-180, 180] degrees.
    altitude : Altitude | None
        The height relative to mean sea level, or None when unknown.
    """

    HEMISPHERE_LABELS: ClassVar[Mapping[str, AxisDirection]] = {
        "N": AxisDirection.NORTH,
        "S": AxisDirection.NORTH,
        "E": AxisDirection.EAST,
        "W": AxisDirection.EAST,
    }
    MAX_LATITUDE_DEGREES: ClassVar[float] = 90.0

    def _validate_length(self) -> None:
        if len(self) != 1:
            raise ValueError(f"GeoCoordinate must hold exactly one element, given: {len(self)}")

    @classmethod
    def from_degrees(
        cls,
        latitude: float,
        longitude: float,
        altitude: Altitude | None = None,
    ) -> GeoCoordinate:
        """
        Build a coordinate from a latitude and longitude in decimal degrees.

        Parameters
        ----------
        latitude : float
            The latitude in degrees.
        longitude : float
            The longitude in degrees.
        altitude : Altitude | None
            The height relative to mean sea level, or None when unknown.

        Returns
        -------
        GeoCoordinate
            The coordinate.
        """
        return cls(
            latitude=Angle(value=np.array([latitude]), unit=AngleUnit.DEGREE),
            longitude=Angle(value=np.array([longitude]), unit=AngleUnit.DEGREE),
            altitude=altitude,
        )

    @classmethod
    def from_sexagesimal(
        cls,
        latitude: str,
        longitude: str,
        altitude: Altitude | None = None,
    ) -> GeoCoordinate:
        """
        Build a coordinate from degrees, minutes, seconds and hemisphere letters.

        Parameters
        ----------
        latitude : str
            The latitude, such as `35°40'52.27"N`.
        longitude : str
            The longitude, such as `139°46'1.56"E`.
        altitude : Altitude | None
            The height relative to mean sea level, or None when unknown.

        Returns
        -------
        GeoCoordinate
            The coordinate, with angles in degrees.

        Raises
        ------
        ValueError
            If either text is not valid sexagesimal notation for its axis, or
            if the angles are out of range.
        """
        return cls(
            latitude=SexagesimalNotation.parse_latitudes([latitude]),
            longitude=SexagesimalNotation.parse_longitudes([longitude]),
            altitude=altitude,
        )

    @classmethod
    def from_text(cls, text: str, altitude: Altitude | None = None) -> GeoCoordinate:
        """
        Build a coordinate from a latitude and longitude written as free text.

        The text takes any form `CoordinateText.parse` reads, such as
        `35.6812, 139.7671`, `N35°40'52.32" E139°46'1.56"` or
        `北緯35度40分52秒 東経139度46分1秒`. Hemisphere letters tell latitude from
        longitude; without them the latitude comes first, as ISO 6709 writes it,
        unless the first number cannot be a latitude and the second can, as in
        `139.7671, 35.6812` of GeoJSON.

        Parameters
        ----------
        text : str
            The latitude and longitude.
        altitude : Altitude | None
            The height relative to mean sea level, or None when unknown.

        Returns
        -------
        GeoCoordinate
            The coordinate, with angles in degrees.

        Raises
        ------
        ValueError
            If the text is not two coordinates, carries a label other than a
            hemisphere letter or the same hemisphere axis twice, or the angles are
            out of range.
        """
        written: CoordinateText = CoordinateText.parse(text)
        is_longitude_first: bool = (
            abs(written.first.value) > cls.MAX_LATITUDE_DEGREES >= abs(written.second.value)
        )
        unlabeled_order: tuple[AxisDirection, AxisDirection] = (
            (AxisDirection.EAST, AxisDirection.NORTH)
            if is_longitude_first
            else (AxisDirection.NORTH, AxisDirection.EAST)
        )
        latitude: CoordinateTextComponent
        longitude: CoordinateTextComponent
        latitude, longitude = written.arrange_north_east(cls.HEMISPHERE_LABELS, unlabeled_order)
        return cls.from_degrees(
            latitude.apply_hemisphere(LatitudeHemisphere),
            longitude.apply_hemisphere(LongitudeHemisphere),
            altitude,
        )
