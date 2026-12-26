from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from ..base import GeoCoordinateBase


@dataclass(frozen=True, eq=False)
class EastNorthUpBasis:
    """
    East, north and up directions at many places, as Earth-centred unit vectors.

    Each matrix holds the east, north and up directions of one place as its columns, so it
    maps vectors from that place's east-north-up axes to Earth-centred axes and its
    transpose maps them back. Up is the normal of the ellipsoid, which depends only on the
    geodetic latitude and longitude, so the basis is exact on any ellipsoid.

    Parameters
    ----------
    matrices : NDArray[np.float64]
        The rotations, of shape (N, 3, 3).

    Raises
    ------
    ValueError
        If `matrices` is not of shape (N, 3, 3).
    """

    matrices: NDArray[np.float64]

    def __post_init__(self) -> None:
        if self.matrices.ndim != 3 or self.matrices.shape[1:] != (3, 3):
            raise ValueError(f"matrices must be of shape (N, 3, 3): {self.matrices.shape}")

    @classmethod
    def at(cls, coordinates: GeoCoordinateBase) -> EastNorthUpBasis:
        """
        Build the bases at places.

        Parameters
        ----------
        coordinates : GeoCoordinateBase
            The geodetic latitudes and longitudes of the places.

        Returns
        -------
        EastNorthUpBasis
            One basis per place.
        """
        latitude: NDArray[np.float64] = np.radians(
            np.asarray(coordinates.latitude.degree, dtype=np.float64).reshape(-1)
        )
        longitude: NDArray[np.float64] = np.radians(
            np.asarray(coordinates.longitude.degree, dtype=np.float64).reshape(-1)
        )
        sin_latitude, cos_latitude = np.sin(latitude), np.cos(latitude)
        sin_longitude, cos_longitude = np.sin(longitude), np.cos(longitude)
        east = np.stack([-sin_longitude, cos_longitude, np.zeros_like(latitude)], axis=-1)
        north = np.stack(
            [-sin_latitude * cos_longitude, -sin_latitude * sin_longitude, cos_latitude], axis=-1
        )
        up = np.stack(
            [cos_latitude * cos_longitude, cos_latitude * sin_longitude, sin_latitude], axis=-1
        )
        return cls(matrices=np.stack([east, north, up], axis=-1))

    def to_east_north_up(self, vectors: NDArray[np.float64]) -> NDArray[np.float64]:
        """
        Express Earth-centred vectors in the east-north-up axes of their places.

        Parameters
        ----------
        vectors : NDArray[np.float64]
            One Earth-centred vector per place, of shape (N, 3).

        Returns
        -------
        NDArray[np.float64]
            The east, north and up components, of shape (N, 3).

        Raises
        ------
        ValueError
            If `vectors` is not of shape (N, 3).
        """
        self._check(vectors)
        return (np.swapaxes(self.matrices, 1, 2) @ vectors[:, :, np.newaxis])[:, :, 0]

    def from_east_north_up(self, vectors: NDArray[np.float64]) -> NDArray[np.float64]:
        """
        Express east-north-up vectors of each place in Earth-centred axes.

        Parameters
        ----------
        vectors : NDArray[np.float64]
            The east, north and up components per place, of shape (N, 3).

        Returns
        -------
        NDArray[np.float64]
            The Earth-centred vectors, of shape (N, 3).

        Raises
        ------
        ValueError
            If `vectors` is not of shape (N, 3).
        """
        self._check(vectors)
        return (self.matrices @ vectors[:, :, np.newaxis])[:, :, 0]

    def _check(self, vectors: NDArray[np.float64]) -> None:
        if vectors.shape != (len(self), 3):
            raise ValueError(f"vectors must be of shape ({len(self)}, 3): {vectors.shape}")

    def __len__(self) -> int:
        return len(self.matrices)
