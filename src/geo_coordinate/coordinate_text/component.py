from __future__ import annotations

from dataclasses import dataclass

from ..hemisphere import LatitudeHemisphere, LongitudeHemisphere


@dataclass(frozen=True)
class CoordinateTextComponent:
    """
    One of the two coordinates of a `CoordinateText`, as it was written.

    Parameters
    ----------
    value : float
        The number with its sign, in decimal degrees when written in degrees,
        minutes and seconds.
    label : str | None
        The upper-case letter written before or after the number, such as `N`
        of a hemisphere or `X` of an axis, or None when none was written.
    is_angular : bool
        Whether the number was written with a degree sign, as an angle rather
        than a length.
    """

    value: float
    label: str | None
    is_angular: bool

    def apply_hemisphere(
        self, hemisphere_type: type[LatitudeHemisphere] | type[LongitudeHemisphere]
    ) -> float:
        """
        Return the value signed by its hemisphere letter, such as negative for `S`.

        Parameters
        ----------
        hemisphere_type : type[LatitudeHemisphere] | type[LongitudeHemisphere]
            The hemispheres the letter names.

        Returns
        -------
        float
            The value, negated for a southern or western letter.

        Raises
        ------
        ValueError
            If the label is not a letter of `hemisphere_type`, or a negative value
            carries a letter as well.
        """
        if self.label is None:
            return self.value
        hemisphere: LatitudeHemisphere | LongitudeHemisphere = hemisphere_type(self.label)
        if self.value < 0:
            raise ValueError(
                "a signed value must not carry a hemisphere letter, "
                + f"given: {self.value}{self.label}"
            )
        return -self.value if hemisphere.is_negative else self.value
