from __future__ import annotations

from enum import Enum

import numpy as np
from numpy.typing import NDArray


class OriginPlacement(Enum):
    """
    Where a tangent frame built around a set of places puts its origin.

    The origin is placed in Earth-centred coordinates and then moved to the latitude,
    longitude and ellipsoidal height of that point, so the frame is tangent to the
    ellipsoid right under the places.

    Attributes
    ----------
    CENTROID
        The mean of the places, which keeps local coordinates as small as possible on
        average.
    MEDIAN
        The coordinate-wise median of the places, which a minority of gross errors, such
        as wrong GPS fixes, cannot pull away.
    """

    CENTROID = "centroid"
    MEDIAN = "median"

    def locate(self, points: NDArray[np.float64]) -> NDArray[np.float64]:
        """
        Return the origin of a set of Earth-centred points.

        Parameters
        ----------
        points : NDArray[np.float64]
            The Earth-centred coordinates in meters, of shape (N, 3) with N >= 1.

        Returns
        -------
        NDArray[np.float64]
            The origin, of shape (3,).

        Raises
        ------
        ValueError
            If `points` is not a non-empty array of shape (N, 3).
        """
        if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0:
            raise ValueError(f"points must be of shape (N, 3) with N >= 1: {points.shape}")
        match self:
            case OriginPlacement.CENTROID:
                return np.mean(points, axis=0)
            case OriginPlacement.MEDIAN:
                return np.median(points, axis=0)
