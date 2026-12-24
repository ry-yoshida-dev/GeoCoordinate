import numpy as np
import pytest

from geo_coordinate import (
    AxisDirection,
    CoordinateText,
    GeoCoordinate,
    GeodeticCrs,
    JapanPlaneRectangularZone,
    PlaneCoordinates,
    UtmZone,
    WebMercator,
)

TOKYO_LATITUDE = 35 + 40 / 60 + 52.32 / 3600
TOKYO_LONGITUDE = 139 + 46 / 60 + 1.56 / 3600


class TestCoordinateText:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            (
                "\uff13\uff15\uff0e\uff16\uff18\uff11\uff12\uff0c\u3000\uff11\uff13\uff19",
                "35.6812, 139",
            ),
            ("北緯35度40分52秒", "N35°40'52\""),
            ("35°40\u203252\u2033n", "35°40'52\"N"),
            ("\u221235.5", "-35.5"),
            ("35.68、139.76", "35.68,139.76"),
            ("35\u02da40'52''", "35°40'52\""),
        ],
    )
    def test_normalizes(self, text: str, expected: str) -> None:
        assert CoordinateText.normalize(text) == expected

    def test_reads_comma_as_separator_before_thousands(self) -> None:
        written = CoordinateText.parse("35,139")

        assert (written.first.value, written.second.value) == (35.0, 139.0)

    @pytest.mark.parametrize(
        "text",
        [
            "-35,367.23, -5,995.18",
            "-35,367.23,-5,995.18",
            "-35,367.23 -5,995.18",
            "X=-35,367.23Y=-5,995.18",
            "-35367.23,-5995.18",
        ],
    )
    def test_reads_thousands_separators(self, text: str) -> None:
        written = CoordinateText.parse(text)

        assert (written.first.value, written.second.value) == (-35367.23, -5995.18)

    @pytest.mark.parametrize(
        "text", ["386,000, 949,000", "386,000;949,000", "386,000N,949,000E", "386,000.0,949,000"]
    )
    def test_reads_comma_after_thousands_when_unambiguous(self, text: str) -> None:
        written = CoordinateText.parse(text)

        assert (written.first.value, written.second.value) == (386000.0, 949000.0)

    @pytest.mark.parametrize("text", ["N35.68E139.76", "35.68N139.76E", "北緯35.68東経139.76"])
    def test_reads_labels_as_separator(self, text: str) -> None:
        written = CoordinateText.parse(text)

        assert (written.first.value, written.first.label) == (35.68, "N")
        assert (written.second.value, written.second.label) == (139.76, "E")

    def test_reads_labels_before_and_after(self) -> None:
        written = CoordinateText.parse("N35.68 139.76E")

        assert (written.first.label, written.second.label) == ("N", "E")

    def test_arranges_by_the_other_label(self) -> None:
        written = CoordinateText.parse("139.76E, 35.68")
        labels = {"N": AxisDirection.NORTH, "E": AxisDirection.EAST}

        north, east = written.arrange_north_east(labels, (AxisDirection.NORTH, AxisDirection.EAST))

        assert (north.value, east.value) == (35.68, 139.76)

    @pytest.mark.parametrize(
        ("text", "message"),
        [
            ("35.68", "two coordinates"),
            ("35.68, 139.76, 10", "two coordinates"),
            ("35.68 abc", "two coordinates"),
            ("35.68 - 139.76", "two coordinates"),
            ("35.68 \u2013 139.76", "two coordinates"),
            ("35X 139", "two coordinates"),
            ("386,000,949,000", "two coordinates"),
            ("123,456,789,012", "two coordinates"),
            ("1,234,567", "two coordinates"),
            ("35°40' 52", "must carry a degree sign"),
            ("北緯35度40分 52", "must carry a degree sign"),
            ('35°5" 139°', "seconds require minutes"),
            ("35°60' 139°", "less than 60"),
            ("35.5°30' 139°", "only the last component"),
        ],
    )
    def test_rejects(self, text: str, message: str) -> None:
        with pytest.raises(ValueError, match=message):
            CoordinateText.parse(text)


class TestGeoCoordinateFromText:
    @pytest.mark.parametrize(
        "text",
        [
            f"{TOKYO_LATITUDE}, {TOKYO_LONGITUDE}",
            f"{TOKYO_LATITUDE} {TOKYO_LONGITUDE}",
            f"{TOKYO_LONGITUDE}, {TOKYO_LATITUDE}",
            "35°40'52.32\"N 139°46'1.56\"E",
            "E139°46'1.56\" N35°40'52.32\"",
            "北緯35度40分52.32秒東経139度46分1.56秒",
            "35°40'52.32\"N139°46'1.56\"E",
            "35\u02da40'52.32'' 139\u02da46'1.56''",
            "北緯35度40分52.32秒　東経139度46分1.56秒",
            "35°40\u203252.32\u2033, 139°46\u20321.56\u2033",
        ],
    )
    def test_reads_latitude_and_longitude(self, text: str) -> None:
        coordinate = GeoCoordinate.from_text(text)

        assert coordinate.latitude.degree == pytest.approx(np.array([TOKYO_LATITUDE]))
        assert coordinate.longitude.degree == pytest.approx(np.array([TOKYO_LONGITUDE]))

    def test_reads_southern_and_western_letters(self) -> None:
        coordinate = GeoCoordinate.from_text("33.87S 70.65W")

        assert coordinate.latitude.degree == pytest.approx(np.array([-33.87]))
        assert coordinate.longitude.degree == pytest.approx(np.array([-70.65]))

    def test_reads_negative_signs(self) -> None:
        coordinate = GeoCoordinate.from_text("-33.87, -70.65")

        assert coordinate.latitude.degree == pytest.approx(np.array([-33.87]))
        assert coordinate.longitude.degree == pytest.approx(np.array([-70.65]))

    def test_keeps_latitude_first_when_both_could_be(self) -> None:
        coordinate = GeoCoordinate.from_text("48.86, 2.35")

        assert coordinate.latitude.degree == pytest.approx(np.array([48.86]))

    @pytest.mark.parametrize(
        ("text", "message"),
        [
            ("-35N 139E", "must not carry a hemisphere letter"),
            ("N35 N139", "both coordinates are labelled"),
            ("X35 Y139", "label must be one of"),
            ("95, 200", "latitude must be within"),
        ],
    )
    def test_rejects(self, text: str, message: str) -> None:
        with pytest.raises(ValueError, match=message):
            GeoCoordinate.from_text(text)


class TestPlaneCoordinatesFromText:
    def test_reads_survey_x_first_on_japanese_zone(self) -> None:
        points = PlaneCoordinates.from_text("-35,367.23 -5,995.18", JapanPlaneRectangularZone(9))

        assert points.survey_x == pytest.approx(np.array([-35367.23]))
        assert points.survey_y == pytest.approx(np.array([-5995.18]))

    @pytest.mark.parametrize(
        "text",
        ["Y=-5995.18, X=-35367.23", "E -5995.18 N -35367.23", "Y: -5995.18 -35367.23"],
    )
    def test_reads_labels_of_japanese_zone(self, text: str) -> None:
        points = PlaneCoordinates.from_text(text, JapanPlaneRectangularZone(9))

        assert points.northing == pytest.approx(np.array([-35367.23]))
        assert points.easting == pytest.approx(np.array([-5995.18]))

    def test_reads_easting_first_on_utm_and_web_mercator(self) -> None:
        utm = PlaneCoordinates.from_text(
            "386000 3949000", UtmZone.containing(GeoCoordinate.from_degrees(35.68, 139.77))
        )
        mercator = PlaneCoordinates.from_text("Y=4257000 X=15558000", WebMercator.PSEUDO_MERCATOR)

        assert (utm.easting[0], utm.northing[0]) == (386000.0, 3949000.0)
        assert (mercator.easting[0], mercator.northing[0]) == (15558000.0, 4257000.0)

    @pytest.mark.parametrize(
        ("text", "message"),
        [
            ("35°, 139°", "must be lengths"),
            ("Lat 100 200", "two coordinates"),
            ("S100 E200", "label must be one of"),
        ],
    )
    def test_rejects(self, text: str, message: str) -> None:
        with pytest.raises(ValueError, match=message):
            PlaneCoordinates.from_text(text, JapanPlaneRectangularZone(9))

    def test_rejects_geographic_crs(self) -> None:
        with pytest.raises(ValueError, match="projected CRS"):
            PlaneCoordinates.from_text("100 200", GeodeticCrs.JGD2011)
