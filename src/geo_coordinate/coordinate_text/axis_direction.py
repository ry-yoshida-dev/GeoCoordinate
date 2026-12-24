from __future__ import annotations

from enum import Enum


class AxisDirection(Enum):
    """
    Direction a coordinate grows in, named as PROJ names the axes of a CRS.

    Attributes
    ----------
    NORTH
        Northward, as latitudes and northings grow.
    EAST
        Eastward, as longitudes and eastings grow.
    """

    NORTH = "north"
    EAST = "east"

    @property
    def perpendicular(self) -> AxisDirection:
        """
        Return the direction of the other axis of a horizontal pair.

        Returns
        -------
        AxisDirection
            `EAST` for `NORTH`, and `NORTH` for `EAST`.
        """
        match self:
            case AxisDirection.NORTH:
                return AxisDirection.EAST
            case AxisDirection.EAST:
                return AxisDirection.NORTH
