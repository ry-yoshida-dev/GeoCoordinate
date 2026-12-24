from __future__ import annotations

import re
from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class SexagesimalComponents:
    """
    Degrees, minutes and seconds of one unsigned angle, as they were written.

    Parameters
    ----------
    text : str
        The text the components were read from, quoted in error messages.
    degrees : float
        The degrees, not negative.
    minutes : float | None
        The minutes, or None when not written.
    seconds : float | None
        The seconds, or None when not written.

    Raises
    ------
    ValueError
        If a component is negative, seconds are written without minutes, a
        component other than the last is fractional, or a minute or second is 60
        or greater.
    """

    text: str
    degrees: float
    minutes: float | None
    seconds: float | None

    BASE: ClassVar[int] = 60
    SECONDS_PER_DEGREE: ClassVar[int] = 3600

    def __post_init__(self) -> None:
        minutes: float = self.minutes or 0.0
        seconds: float = self.seconds or 0.0
        if min(self.degrees, minutes, seconds) < 0:
            raise ValueError(f"components must not be negative, given: {self.text!r}")
        if self.seconds is not None and self.minutes is None:
            raise ValueError(f"seconds require minutes, given: {self.text!r}")
        is_degrees_fractional_before_minutes: bool = (
            self.minutes is not None and not self.degrees.is_integer()
        )
        is_minutes_fractional_before_seconds: bool = (
            self.seconds is not None and not minutes.is_integer()
        )
        if is_degrees_fractional_before_minutes or is_minutes_fractional_before_seconds:
            raise ValueError(f"only the last component may be fractional, given: {self.text!r}")
        if minutes >= self.BASE or seconds >= self.BASE:
            raise ValueError(f"minutes and seconds must be less than 60, given: {self.text!r}")

    @staticmethod
    def pattern(prefix: str = "") -> str:
        """
        Return the regular expression of the components, such as `35°40'52.27"`.

        Parameters
        ----------
        prefix : str
            The prefix of the group names, for expressions that hold several angles.

        Returns
        -------
        str
            The expression, whose groups `from_match` reads.
        """
        number: str = r"\d+(?:\.\d+)?"
        return (
            rf"(?P<{prefix}degrees>{number})\s*°"
            + rf"(?:\s*(?P<{prefix}minutes>{number})\s*['\u2032])?"
            + rf"(?:\s*(?P<{prefix}seconds>{number})\s*[\"\u2033])?"
        )

    @classmethod
    def from_match(
        cls, matched: re.Match[str], text: str, prefix: str = ""
    ) -> SexagesimalComponents | None:
        """
        Read the components from a match of an expression holding `pattern`.

        Parameters
        ----------
        matched : re.Match[str]
            The match.
        text : str
            The text as the user wrote it.
        prefix : str
            The prefix given to `pattern`.

        Returns
        -------
        SexagesimalComponents | None
            The components, or None when `pattern` took no part in the match.

        Raises
        ------
        ValueError
            If the components are not valid.
        """
        degrees: str | None = matched.group(f"{prefix}degrees")
        if degrees is None:
            return None
        minutes: str | None = matched.group(f"{prefix}minutes")
        seconds: str | None = matched.group(f"{prefix}seconds")
        return cls(
            text=text,
            degrees=float(degrees),
            minutes=None if minutes is None else float(minutes),
            seconds=None if seconds is None else float(seconds),
        )

    @property
    def decimal_degrees(self) -> float:
        """
        Return the angle in decimal degrees.

        Returns
        -------
        float
            The unsigned angle.
        """
        return (
            self.degrees
            + (self.minutes or 0.0) / self.BASE
            + (self.seconds or 0.0) / self.SECONDS_PER_DEGREE
        )
