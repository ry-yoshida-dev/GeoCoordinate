from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from typing import ClassVar

from ..sexagesimal import SexagesimalComponents
from .axis_direction import AxisDirection
from .component import CoordinateTextComponent


def _component_pattern(name: str, number: str) -> str:
    return (
        rf"(?:(?P<{name}_leading>[NSEWXY])\s*[=:]?\s*)?"
        + rf"(?P<{name}_sign>[+-])?"
        + rf"(?:{SexagesimalComponents.pattern(f'{name}_')}|(?P<{name}_number>{number}))"
        + rf"(?({name}_leading)|(?:\s*(?P<{name}_trailing>[NSEW]))?)"
    )


def _pair_pattern(first_number: str, second_number: str, separator: str) -> re.Pattern[str]:
    # Labels on the same side of both numbers separate them on their own.
    label_boundary: str = r"(?(first_leading)(?=[NSEWXY])|(?<=[NSEW]))"
    return re.compile(
        r"\s*"
        + _component_pattern("first", first_number)
        + rf"(?:{separator}|{label_boundary})"
        + _component_pattern("second", second_number)
        + r"\s*",
        re.ASCII,
    )


@dataclass(frozen=True)
class CoordinateText:
    """
    The two coordinates of one place, written as text by hand or copied from a map
    or a document.

    `parse` reads the forms such texts take:

    - decimal numbers, such as `35.6812, 139.7671`, with `+` or `-` signs
    - degrees, minutes and seconds, such as `35°40'52.32"N 139°46'1.56"E`, with
      only the last component fractional
    - hemisphere letters before or after the number, such as `N35.68` or `35.68N`
    - axis labels before the number, such as `X=-35367.23 Y=-5995.18`
    - Japanese, such as `北緯35度40分52秒 東経139度46分1秒`, and full-width
      digits and punctuation
    - thousands separators, such as `-35,367.23 -5,995.18`

    The two coordinates are separated by a comma, semicolon, slash or spaces, or
    by nothing when labels tell them apart, as in `北緯35度東経139度`. A comma
    separates them when that reads the text as two numbers, and groups thousands
    otherwise, so `35,139` is two numbers and `12,345 6,789` is two numbers of five
    and four digits. Texts whose commas could be either, such as `386,000,949,000`,
    are rejected, and so are signs apart from their number, as in `35.68 - 139.76`,
    where the dash may be a separator.

    Which coordinate measures which axis is left to `arrange_north_east`, as it
    depends on the coordinate reference system the text is read in.

    Parameters
    ----------
    first : CoordinateTextComponent
        The coordinate written first.
    second : CoordinateTextComponent
        The coordinate written second.

    Raises
    ------
    ValueError
        If only one coordinate carries a degree sign, as when the mark of the
        seconds is missing in `35°40' 52`.
    """

    first: CoordinateTextComponent
    second: CoordinateTextComponent

    REPLACEMENTS: ClassVar[tuple[tuple[str, str], ...]] = (
        ("北緯", "N"),
        ("南緯", "S"),
        ("東経", "E"),
        ("西経", "W"),
        ("度", "°"),
        ("分", "'"),
        ("秒", '"'),
        ("\u2032", "'"),
        ("\u2033", '"'),
        ("\u2019", "'"),
        ("\u201d", '"'),
        ("''", '"'),
        ("\u00ba", "°"),
        ("\u02da", "°"),
        ("\u2212", "-"),
        ("\u2010", "-"),
        ("\u2011", "-"),
        ("\u2013", "-"),
        ("\u3001", ","),
        ("\uff64", ","),
    )
    PLAIN_NUMBER: ClassVar[str] = r"\d+(?:\.\d+)?"
    GROUPED_NUMBER: ClassVar[str] = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"
    FRACTIONAL_NUMBER: ClassVar[str] = r"(?:\d{1,3}(?:,\d{3})+|\d+)\.\d+"
    SEPARATOR: ClassVar[str] = r"\s*[,;/]\s*|\s+"
    # A comma that cannot be taken for one that groups thousands.
    UNGROUPING_SEPARATOR: ClassVar[str] = r"\s*[;/]\s*|\s+|\s*,\s+|\s*,(?=[+\-NSEWXY])|(?<=[NSEW]),"
    PATTERNS: ClassVar[tuple[re.Pattern[str], ...]] = (
        _pair_pattern(PLAIN_NUMBER, PLAIN_NUMBER, SEPARATOR),
        _pair_pattern(GROUPED_NUMBER, GROUPED_NUMBER, UNGROUPING_SEPARATOR),
        _pair_pattern(FRACTIONAL_NUMBER, GROUPED_NUMBER, SEPARATOR),
    )

    def __post_init__(self) -> None:
        if self.first.is_angular != self.second.is_angular:
            raise ValueError(
                "both coordinates or neither must carry a degree sign, "
                + f"given: {self.first}, {self.second}"
            )

    @classmethod
    def normalize(cls, text: str) -> str:
        """
        Rewrite a text in the ASCII symbols and upper-case letters `parse` reads.

        Japanese hemisphere words and units become letters and symbols, such as
        `北緯35度` becoming `N35°`; primes, minus signs, dashes and full-width
        characters become their ASCII forms.

        Parameters
        ----------
        text : str
            The text as written.

        Returns
        -------
        str
            The text in ASCII symbols, upper case.
        """
        replaced: str = text
        for written, symbol in cls.REPLACEMENTS:
            replaced = replaced.replace(written, symbol)
        return unicodedata.normalize("NFKC", replaced).upper()

    @classmethod
    def parse(cls, text: str) -> CoordinateText:
        """
        Read the two coordinates of a text.

        Parameters
        ----------
        text : str
            The text, such as `35.6812, 139.7671` or `北緯35度40分52秒 東経139度46分1秒`.

        Returns
        -------
        CoordinateText
            The two coordinates in the order written.

        Raises
        ------
        ValueError
            If the text is not two coordinates, only one of them carries a degree
            sign, or their degrees, minutes and seconds are not valid sexagesimal
            components.
        """
        normalized: str = cls.normalize(text)
        for pattern in cls.PATTERNS:
            matched: re.Match[str] | None = pattern.fullmatch(normalized)
            if matched is not None:
                return cls(
                    first=cls._component(matched, "first", text),
                    second=cls._component(matched, "second", text),
                )
        raise ValueError(f"text must be two coordinates, given: {text!r}")

    def arrange_north_east(
        self,
        labels: Mapping[str, AxisDirection],
        unlabeled_order: tuple[AxisDirection, AxisDirection],
    ) -> tuple[CoordinateTextComponent, CoordinateTextComponent]:
        """
        Tell which coordinate measures the north axis and which the east axis.

        A labelled coordinate measures the axis of its label; when only one is
        labelled, the other measures the other axis; when neither is, they are in
        `unlabeled_order`.

        Parameters
        ----------
        labels : Mapping[str, AxisDirection]
            The axis each label names, such as `N` and `S` for north.
        unlabeled_order : tuple[AxisDirection, AxisDirection]
            The axes of unlabelled coordinates, in the order written.

        Returns
        -------
        tuple[CoordinateTextComponent, CoordinateTextComponent]
            The coordinates of the north and east axes.

        Raises
        ------
        ValueError
            If `unlabeled_order` names one axis twice, a label is not in `labels`,
            or both coordinates are labelled with the same axis.
        """
        if unlabeled_order[0] == unlabeled_order[1]:
            raise ValueError(f"unlabeled_order must name two axes, given: {unlabeled_order}")
        first: AxisDirection | None = self._direction(self.first, labels)
        second: AxisDirection | None = self._direction(self.second, labels)
        match first, second:
            case None, None:
                first, second = unlabeled_order
            case AxisDirection(), None:
                second = first.perpendicular
            case None, AxisDirection():
                first = second.perpendicular
            case _:
                pass
        if first == second:
            raise ValueError(f"both coordinates are labelled {first}")
        if first == AxisDirection.NORTH:
            return self.first, self.second
        return self.second, self.first

    @staticmethod
    def _direction(
        component: CoordinateTextComponent, labels: Mapping[str, AxisDirection]
    ) -> AxisDirection | None:
        if component.label is None:
            return None
        if component.label not in labels:
            raise ValueError(f"label must be one of {sorted(labels)}, given: {component.label!r}")
        return labels[component.label]

    @staticmethod
    def _component(matched: re.Match[str], name: str, text: str) -> CoordinateTextComponent:
        components: SexagesimalComponents | None = SexagesimalComponents.from_match(
            matched, text, f"{name}_"
        )
        magnitude: float = (
            float(matched.group(f"{name}_number").replace(",", ""))
            if components is None
            else components.decimal_degrees
        )
        leading: str | None = matched.group(f"{name}_leading")
        return CoordinateTextComponent(
            value=-magnitude if matched.group(f"{name}_sign") == "-" else magnitude,
            label=leading if leading is not None else matched.group(f"{name}_trailing"),
            is_angular=components is not None,
        )
