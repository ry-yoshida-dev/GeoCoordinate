from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray

from ..base import GeoCoordinateBase
from ..coordinate import GeoCoordinate
from ..reference_system import Ellipsoid, GeodeticCrs
from .earth_centered import EarthCenteredCoordinates
from .east_north_up import EastNorthUp
from .east_north_up_basis import EastNorthUpBasis
from .geocentric_conversion import GeocentricConversion
from .geodetic_position import GeodeticPosition
from .origin_placement import OriginPlacement
from .tangent_axes import TangentAxes


class LocalTangentPlane:
    """
    Cartesian frame in meters tangent to the ellipsoid at an origin.

    Places are expressed relative to the origin in meters, east, north and up along the
    normal of the ellipsoid, as a drone, a robot or an AR scene expects, or north, east and
    down in the axes of navigation. Local coordinates are Earth-centred coordinates moved
    to the origin and rotated into its axes, so the map is rigid and exact at any distance:
    lengths, angles and similarity transforms computed in it are those of Earth-centred
    space, and only the meaning of the axes as east, north and up fades away from the
    origin, which `east_north_up_rotations` accounts for.

    Parameters
    ----------
    origin : GeoCoordinate
        The latitude and longitude of the origin. Its altitude is not used.
    origin_ellipsoidal_height : float
        The height of the origin above the ellipsoid, in meters.
    ellipsoid : Ellipsoid | None
        The ellipsoid the latitudes and heights are measured on. None takes the ellipsoid of
        `geodetic_crs`, or GRS80 without one.
    axes : TangentAxes
        The order and direction of the local axes, east-north-up by default.
    geodetic_crs : GeodeticCrs | None
        The datum of the positions the plane converts, when known. Earth-centred coordinates
        of different datums on one ellipsoid, such as JGD2000 and JGD2011, differ by meters,
        so code that mixes positions with a plane can check that they share it.

    Raises
    ------
    ValueError
        If `origin_ellipsoidal_height` is not finite, or `ellipsoid` is not the ellipsoid of
        `geodetic_crs`.
    """

    def __init__(
        self,
        origin: GeoCoordinate,
        origin_ellipsoidal_height: float = 0.0,
        ellipsoid: Ellipsoid | None = None,
        axes: TangentAxes = TangentAxes.EAST_NORTH_UP,
        geodetic_crs: GeodeticCrs | None = None,
    ) -> None:
        if not math.isfinite(origin_ellipsoidal_height):
            raise ValueError(
                f"origin_ellipsoidal_height must be finite: {origin_ellipsoidal_height}"
            )
        resolved: Ellipsoid = self._resolved_ellipsoid(ellipsoid, geodetic_crs)
        self._origin: GeoCoordinate = origin
        self._origin_ellipsoidal_height: float = origin_ellipsoidal_height
        self._ellipsoid: Ellipsoid = resolved
        self._axes: TangentAxes = axes
        self._geodetic_crs: GeodeticCrs | None = geodetic_crs
        self._conversion: GeocentricConversion = GeocentricConversion(resolved)
        self._east_north_up: NDArray[np.float64] = EastNorthUpBasis.at(origin).matrices[0].T
        self._rotation: NDArray[np.float64] = axes.from_east_north_up @ self._east_north_up
        self._origin_earth_centered: NDArray[np.float64] = self._conversion.to_earth_centered(
            origin, np.array([origin_ellipsoidal_height])
        ).points[0]

    @staticmethod
    def _resolved_ellipsoid(
        ellipsoid: Ellipsoid | None, geodetic_crs: GeodeticCrs | None
    ) -> Ellipsoid:
        """Return the ellipsoid of the places, checking it against their datum."""
        if (
            ellipsoid is not None
            and geodetic_crs is not None
            and geodetic_crs.ellipsoid != ellipsoid
        ):
            raise ValueError(
                f"{geodetic_crs.label} is on {geodetic_crs.ellipsoid.name}, not on {ellipsoid.name}"
            )
        if ellipsoid is not None:
            return ellipsoid
        return Ellipsoid.GRS80 if geodetic_crs is None else geodetic_crs.ellipsoid

    @classmethod
    def around(
        cls,
        position: GeodeticPosition,
        placement: OriginPlacement = OriginPlacement.CENTROID,
        axes: TangentAxes = TangentAxes.EAST_NORTH_UP,
        ellipsoid: Ellipsoid | None = None,
        geodetic_crs: GeodeticCrs | None = None,
    ) -> LocalTangentPlane:
        """
        Build a plane whose origin lies among places.

        Parameters
        ----------
        position : GeodeticPosition
            At least one place, with its height above the ellipsoid.
        placement : OriginPlacement
            How the origin is chosen from the places, their centroid by default.
        axes : TangentAxes
            The order and direction of the local axes, east-north-up by default.
        ellipsoid : Ellipsoid | None
            The ellipsoid of the places. None takes the ellipsoid of `geodetic_crs`, or
            GRS80 without one.
        geodetic_crs : GeodeticCrs | None
            The datum of the places, when known.

        Returns
        -------
        LocalTangentPlane
            The plane.

        Raises
        ------
        ValueError
            If `position` is empty, or `ellipsoid` is not the ellipsoid of `geodetic_crs`.
        """
        origin: GeodeticPosition = placement.locate(
            position, GeocentricConversion(cls._resolved_ellipsoid(ellipsoid, geodetic_crs))
        )
        return cls(
            GeoCoordinate.from_degrees(
                float(origin.coordinates.latitude.degree[0]),
                float(origin.coordinates.longitude.degree[0]),
            ),
            origin_ellipsoidal_height=float(origin.ellipsoidal_height[0]),
            ellipsoid=ellipsoid,
            axes=axes,
            geodetic_crs=geodetic_crs,
        )

    @property
    def origin(self) -> GeoCoordinate:
        """
        Return the latitude and longitude of the origin.

        Returns
        -------
        GeoCoordinate
            The origin given at construction.
        """
        return self._origin

    @property
    def origin_ellipsoidal_height(self) -> float:
        """
        Return the height of the origin above the ellipsoid.

        Returns
        -------
        float
            The height in meters.
        """
        return self._origin_ellipsoidal_height

    @property
    def ellipsoid(self) -> Ellipsoid:
        """
        Return the ellipsoid of the frame.

        Returns
        -------
        Ellipsoid
            The ellipsoid given at construction, or that of `geodetic_crs`.
        """
        return self._ellipsoid

    @property
    def axes(self) -> TangentAxes:
        """
        Return the order and direction of the local axes.

        Returns
        -------
        TangentAxes
            The axes given at construction.
        """
        return self._axes

    @property
    def geodetic_crs(self) -> GeodeticCrs | None:
        """
        Return the datum of the positions the plane converts.

        Returns
        -------
        GeodeticCrs | None
            The datum given at construction, or None when only the ellipsoid is known.
        """
        return self._geodetic_crs

    @property
    def origin_earth_centered(self) -> NDArray[np.float64]:
        """
        Return the Earth-centred coordinates of the origin.

        Returns
        -------
        NDArray[np.float64]
            X, Y and Z in meters, of shape (3,).
        """
        return self._origin_earth_centered.copy()

    @property
    def rotation(self) -> NDArray[np.float64]:
        """
        Return the rotation from Earth-centred axes to the local axes.

        Returns
        -------
        NDArray[np.float64]
            The rotation `R` with `local = R @ (X - origin)`, of shape (3, 3).
        """
        return self._rotation.copy()

    def to_east_north_up(
        self, coordinates: GeoCoordinateBase, ellipsoidal_height: NDArray[np.float64]
    ) -> EastNorthUp:
        """
        Express places relative to the origin, east, north and up whatever the axes.

        Parameters
        ----------
        coordinates : GeoCoordinateBase
            The latitudes and longitudes. Their altitudes, above mean sea level, are
            not used.
        ellipsoidal_height : NDArray[np.float64]
            The heights above the ellipsoid in meters, of shape (N,).

        Returns
        -------
        EastNorthUp
            The east, north and up of each place in meters.

        Raises
        ------
        ValueError
            If `ellipsoidal_height` differs in shape from the coordinates.
        """
        points: NDArray[np.float64] = self._conversion.to_earth_centered(
            coordinates, ellipsoidal_height
        ).points
        return EastNorthUp.from_points(
            (points - self._origin_earth_centered) @ self._east_north_up.T
        )

    def to_geodetic(self, points: EastNorthUp) -> GeodeticPosition:
        """
        Turn points relative to the origin back into latitudes, longitudes and heights.

        Parameters
        ----------
        points : EastNorthUp
            The east, north and up in meters, whatever the axes.

        Returns
        -------
        GeodeticPosition
            The latitudes and longitudes in degrees and the heights above the ellipsoid
            in meters.
        """
        return self._conversion.to_geodetic(
            EarthCenteredCoordinates.from_points(
                points.points @ self._east_north_up + self._origin_earth_centered
            )
        )

    def to_local(self, position: GeodeticPosition) -> NDArray[np.float64]:
        """
        Convert geodetic positions to local coordinates in the axes of the plane.

        Parameters
        ----------
        position : GeodeticPosition
            The latitudes, longitudes and heights above the ellipsoid.

        Returns
        -------
        NDArray[np.float64]
            The local coordinates in meters, of shape (N, 3).
        """
        return self.earth_centered_to_local(self._conversion.position_to_earth_centered(position))

    def from_local(self, points: NDArray[np.float64]) -> GeodeticPosition:
        """
        Convert local coordinates in the axes of the plane to geodetic positions.

        The map into Earth-centred coordinates is exact; the geodetic inverse of PROJ
        that follows is good to about 1e-7 m, so a round trip through `to_local` returns
        places to that precision rather than to the 1e-11 m of the forward map.

        Parameters
        ----------
        points : NDArray[np.float64]
            The local coordinates in meters, of shape (N, 3).

        Returns
        -------
        GeodeticPosition
            The latitudes and longitudes in degrees and the heights above the ellipsoid
            in meters.

        Raises
        ------
        ValueError
            If `points` is not a finite array of shape (N, 3).
        """
        return self._conversion.to_geodetic(self.local_to_earth_centered(points))

    def earth_centered_to_local(self, points: EarthCenteredCoordinates) -> NDArray[np.float64]:
        """
        Convert Earth-centred coordinates to local coordinates in the axes of the plane.

        Parameters
        ----------
        points : EarthCenteredCoordinates
            The X, Y and Z in meters.

        Returns
        -------
        NDArray[np.float64]
            The local coordinates in meters, of shape (N, 3).
        """
        return (points.points - self._origin_earth_centered) @ self._rotation.T

    def local_to_earth_centered(self, points: NDArray[np.float64]) -> EarthCenteredCoordinates:
        """
        Convert local coordinates in the axes of the plane to Earth-centred coordinates.

        Parameters
        ----------
        points : NDArray[np.float64]
            The local coordinates in meters, of shape (N, 3).

        Returns
        -------
        EarthCenteredCoordinates
            The X, Y and Z in meters.

        Raises
        ------
        ValueError
            If `points` is not a finite array of shape (N, 3).
        """
        if points.ndim != 2 or points.shape[1] != 3:
            raise ValueError(f"points must be of shape (N, 3): {points.shape}")
        return EarthCenteredCoordinates.from_points(
            points @ self._rotation + self._origin_earth_centered
        )

    def east_north_up_rotations(self, coordinates: GeoCoordinateBase) -> NDArray[np.float64]:
        """
        Return the rotations from the east-north-up axes of places to the local axes.

        Away from the origin the local axes tilt against the east, north and up of each
        place; these rotations carry vectors expressed at a place, such as the accuracy of
        a GNSS fix or the error of a surveyed point, exactly into the local axes, and their
        transposes carry local vectors back.

        Parameters
        ----------
        coordinates : GeoCoordinateBase
            The geodetic latitudes and longitudes of the places.

        Returns
        -------
        NDArray[np.float64]
            The rotations, of shape (N, 3, 3).
        """
        return self._rotation @ EastNorthUpBasis.at(coordinates).matrices
