import numpy as np
import pytest
from numpy.typing import NDArray
from pyproj import Transformer

from geo_coordinate import (
    EarthCenteredCoordinates,
    EastNorthUp,
    EastNorthUpBasis,
    Ellipsoid,
    GeocentricConversion,
    GeoCoordinate,
    GeoCoordinates,
    GeodeticCrs,
    GeodeticPosition,
    LocalTangentPlane,
    OriginPlacement,
    TangentAxes,
)

TOKYO = GeoCoordinate.from_degrees(35.6812, 139.7671)


class TestGeocentricConversion:
    def test_axes_point_to_the_prime_meridian_and_the_pole(self) -> None:
        ellipsoid = Ellipsoid.GRS80
        places = GeoCoordinates.from_degrees(
            latitude=np.array([0.0, 0.0, 90.0]), longitude=np.array([0.0, 90.0, 0.0])
        )

        points = GeocentricConversion(ellipsoid).to_earth_centered(places, np.zeros(3))

        np.testing.assert_allclose(
            points.points,
            [
                [ellipsoid.semi_major_axis_meter, 0.0, 0.0],
                [0.0, ellipsoid.semi_major_axis_meter, 0.0],
                [0.0, 0.0, ellipsoid.semi_minor_axis_meter],
            ],
            atol=1e-6,
        )

    def test_round_trips_with_heights(self) -> None:
        conversion = GeocentricConversion()
        places = GeoCoordinates.from_degrees(
            latitude=np.array([35.6812, -33.8688]), longitude=np.array([139.7671, 151.2093])
        )
        heights = np.array([40.0, -12.5])

        position = conversion.to_geodetic(conversion.to_earth_centered(places, heights))

        np.testing.assert_allclose(position.coordinates.latitude.degree, [35.6812, -33.8688])
        np.testing.assert_allclose(position.coordinates.longitude.degree, [139.7671, 151.2093])
        np.testing.assert_allclose(position.ellipsoidal_height, heights, atol=1e-6)

    def test_straight_distance_includes_the_height(self) -> None:
        conversion = GeocentricConversion()

        ground = conversion.to_earth_centered(TOKYO, np.array([0.0]))
        above = conversion.to_earth_centered(TOKYO, np.array([100.0]))

        assert ground.distance_to(above).meter[0] == pytest.approx(100.0)

    def test_rejects_heights_of_another_length(self) -> None:
        with pytest.raises(ValueError, match="ellipsoidal_height"):
            GeocentricConversion().to_earth_centered(TOKYO, np.zeros(2))

    def test_rejects_invalid_points(self) -> None:
        with pytest.raises(ValueError, match="same shape"):
            EarthCenteredCoordinates(x=np.zeros(1), y=np.zeros(2), z=np.zeros(1))
        with pytest.raises(ValueError, match=r"\(N, 3\)"):
            EarthCenteredCoordinates.from_points(np.zeros((1, 2)))


class TestLocalTangentPlane:
    def test_origin_is_at_zero(self) -> None:
        plane = LocalTangentPlane(TOKYO, origin_ellipsoidal_height=40.0)

        points = plane.to_east_north_up(TOKYO, np.array([40.0]))

        np.testing.assert_allclose(points.points, [[0.0, 0.0, 0.0]], atol=1e-6)

    def test_axes_point_east_north_and_up(self) -> None:
        plane = LocalTangentPlane(TOKYO)
        places = GeoCoordinates.from_degrees(
            latitude=np.array([35.6812, 35.6912, 35.6812]),
            longitude=np.array([139.7771, 139.7671, 139.7671]),
        )

        points = plane.to_east_north_up(places, np.array([0.0, 0.0, 50.0]))

        assert points.east[0] > 900.0
        assert abs(points.north[0]) < 1.0
        assert points.north[1] > 1100.0
        assert abs(points.east[1]) < 1e-6
        assert points.up[2] == pytest.approx(50.0)
        assert points.azimuth.degree[0] == pytest.approx(90.0, abs=0.1)
        northward = points.azimuth.degree[1]
        assert min(northward, 360.0 - northward) == pytest.approx(0.0, abs=1e-6)
        assert points.elevation_angle.degree[2] == pytest.approx(90.0)

    def test_up_drops_with_the_curvature_of_the_earth(self) -> None:
        plane = LocalTangentPlane(TOKYO)
        far = GeoCoordinate.from_degrees(35.6812 + 0.9, 139.7671)

        points = plane.to_east_north_up(far, np.array([0.0]))

        assert points.up[0] < -700.0

    def test_round_trips(self) -> None:
        plane = LocalTangentPlane(TOKYO, origin_ellipsoidal_height=40.0, ellipsoid=Ellipsoid.WGS84)
        points = EastNorthUp.from_points(np.array([[120.0, -45.0, 30.0], [-3000.0, 2500.0, -5.0]]))

        restored = plane.to_east_north_up(
            (position := plane.to_geodetic(points)).coordinates, position.ellipsoidal_height
        )

        assert restored == points

    def test_measures_ranges(self) -> None:
        points = EastNorthUp(east=np.array([3.0]), north=np.array([4.0]), up=np.array([12.0]))

        assert points.horizontal_distance.meter[0] == pytest.approx(5.0)
        assert points.slant_range.meter[0] == pytest.approx(13.0)

    def test_rejects_a_height_that_is_not_finite(self) -> None:
        with pytest.raises(ValueError, match="finite"):
            LocalTangentPlane(TOKYO, origin_ellipsoidal_height=float("inf"))


SITE = GeodeticPosition(
    coordinates=GeoCoordinates.from_degrees(
        latitude=np.array([35.0, 35.4, 34.6, 36.2, 33.9]),
        longitude=np.array([139.0, 139.8, 138.1, 140.3, 137.5]),
    ),
    ellipsoidal_height=np.array([40.0, -60.0, 3500.0, 120.0, 10.0]),
)


def topocentric(
    plane: LocalTangentPlane, position: GeodeticPosition, ellipsoid: Ellipsoid
) -> NDArray[np.float64]:
    transformer = Transformer.from_pipeline(
        "+proj=pipeline +step +proj=unitconvert +xy_in=deg +xy_out=rad"
        + f" +step +proj=cart {ellipsoid.proj_parameters}"
        + f" +step +proj=topocentric {ellipsoid.proj_parameters}"
        + f" +lon_0={float(plane.origin.longitude.degree[0])!r}"
        + f" +lat_0={float(plane.origin.latitude.degree[0])!r}"
        + f" +h_0={plane.origin_ellipsoidal_height!r}"
    )
    east, north, up = transformer.transform(
        position.coordinates.longitude.degree,
        position.coordinates.latitude.degree,
        position.ellipsoidal_height,
    )
    return np.column_stack([east, north, up]).astype(np.float64)


class TestTangentFrames:
    @pytest.mark.parametrize("crs", [GeodeticCrs.WGS84, GeodeticCrs.TOKYO])
    def test_local_coordinates_match_proj_topocentric(self, crs: GeodeticCrs) -> None:
        plane = LocalTangentPlane.around(SITE, geodetic_crs=crs)

        np.testing.assert_allclose(
            plane.to_local(SITE), topocentric(plane, SITE, crs.ellipsoid), atol=1e-8
        )
        assert plane.ellipsoid is crs.ellipsoid
        assert plane.geodetic_crs is crs

    def test_north_east_down_permutes_east_north_up(self) -> None:
        east_north_up = LocalTangentPlane(TOKYO, 40.0)
        north_east_down = LocalTangentPlane(TOKYO, 40.0, axes=TangentAxes.NORTH_EAST_DOWN)

        enu = east_north_up.to_local(SITE)

        np.testing.assert_allclose(
            north_east_down.to_local(SITE), enu[:, [1, 0, 2]] * [1.0, 1.0, -1.0], atol=1e-9
        )
        np.testing.assert_array_equal(TangentAxes.NORTH_EAST_DOWN.up, [0.0, 0.0, -1.0])
        np.testing.assert_allclose(
            north_east_down.to_east_north_up(SITE.coordinates, SITE.ellipsoidal_height).points,
            enu,
            atol=1e-9,
        )

    @pytest.mark.parametrize("axes", list(TangentAxes))
    def test_round_trips_through_local_and_earth_centred_coordinates(
        self, axes: TangentAxes
    ) -> None:
        plane = LocalTangentPlane.around(SITE, OriginPlacement.MEDIAN, axes)
        local = plane.to_local(SITE)

        restored = plane.from_local(local)
        earth_centered = plane.local_to_earth_centered(local)

        np.testing.assert_allclose(
            restored.coordinates.latitude.degree, SITE.coordinates.latitude.degree, atol=1e-11
        )
        np.testing.assert_allclose(restored.ellipsoidal_height, SITE.ellipsoidal_height, atol=1e-6)
        np.testing.assert_allclose(plane.earth_centered_to_local(earth_centered), local, atol=1e-8)
        np.testing.assert_allclose(plane.rotation @ plane.rotation.T, np.eye(3), atol=1e-15)

    def test_origin_placements(self) -> None:
        places = GeodeticPosition(
            coordinates=GeoCoordinates.from_degrees(
                latitude=np.array([35.0, 35.2, 35.1, 36.0]),
                longitude=np.array([179.9, -179.8, -179.9, 179.7]),
            ),
            ellipsoidal_height=np.array([10.0, 30.0, 20.0, 900.0]),
        )
        conversion = GeocentricConversion(Ellipsoid.GRS80)

        median = OriginPlacement.MEDIAN.locate(places, conversion)
        centroid = OriginPlacement.CENTROID.locate(places, conversion)

        np.testing.assert_allclose(median.coordinates.latitude.degree, [35.15])
        np.testing.assert_allclose(median.coordinates.longitude.degree, [-180.0], atol=1e-9)
        np.testing.assert_allclose(median.ellipsoidal_height, [25.0])
        np.testing.assert_allclose(
            conversion.position_to_earth_centered(centroid).points,
            np.mean(conversion.position_to_earth_centered(places).points, axis=0)[np.newaxis],
            atol=1e-6,
        )
        with pytest.raises(ValueError, match="at least one place"):
            OriginPlacement.MEDIAN.locate(
                GeodeticPosition(
                    coordinates=GeoCoordinates.from_degrees(
                        latitude=np.zeros(0), longitude=np.zeros(0)
                    ),
                    ellipsoidal_height=np.zeros(0),
                ),
                conversion,
            )

    @pytest.mark.parametrize("spread", [0.01, 0.05])
    def test_median_origin_lies_right_under_the_places(self, spread: float) -> None:
        generator = np.random.default_rng(1)
        places = GeodeticPosition(
            coordinates=GeoCoordinates.from_degrees(
                latitude=35.68 + generator.uniform(-spread, spread, 9),
                longitude=139.76 + generator.uniform(-spread, spread, 9),
            ),
            ellipsoidal_height=generator.uniform(10.0, 15.0, 9),
        )

        plane = LocalTangentPlane.around(places, OriginPlacement.MEDIAN)

        assert 10.0 <= plane.origin_ellipsoidal_height <= 15.0
        # Heights within 5 m, plus the drop of the ellipsoid below the tangent plane.
        drop: float = (1.5 * spread * 111e3) ** 2 / (2.0 * 6.37e6)
        assert np.max(np.abs(plane.to_local(places)[:, 2])) < 5.0 + drop

    def test_origin_lies_among_the_places(self) -> None:
        plane = LocalTangentPlane.around(SITE)

        np.testing.assert_allclose(np.mean(plane.to_local(SITE), axis=0), 0.0, atol=1e-6)

    def test_east_north_up_rotations_carry_vectors_of_each_place(self) -> None:
        plane = LocalTangentPlane.around(SITE, axes=TangentAxes.NORTH_EAST_DOWN)
        basis = EastNorthUpBasis.at(SITE.coordinates)
        offsets = np.tile([0.0, 0.0, 1.0], (len(SITE), 1))
        above = GeodeticPosition(
            coordinates=SITE.coordinates, ellipsoidal_height=SITE.ellipsoidal_height + 1.0
        )

        rotated = np.einsum("nij,nj->ni", plane.east_north_up_rotations(SITE.coordinates), offsets)

        np.testing.assert_allclose(rotated, plane.to_local(above) - plane.to_local(SITE), atol=1e-6)
        np.testing.assert_allclose(
            basis.to_east_north_up(basis.from_east_north_up(offsets)), offsets, atol=1e-15
        )
        with pytest.raises(ValueError, match="vectors"):
            basis.to_east_north_up(np.zeros((2, 3)))
        with pytest.raises(ValueError, match="matrices"):
            EastNorthUpBasis(np.zeros((2, 3)))

    def test_rejects_an_ellipsoid_of_another_datum(self) -> None:
        with pytest.raises(ValueError, match="Tokyo Datum is on"):
            LocalTangentPlane(TOKYO, ellipsoid=Ellipsoid.GRS80, geodetic_crs=GeodeticCrs.TOKYO)
        with pytest.raises(ValueError, match="Tokyo Datum is on"):
            LocalTangentPlane.around(
                SITE, ellipsoid=Ellipsoid.GRS80, geodetic_crs=GeodeticCrs.TOKYO
            )
        with pytest.raises(ValueError, match=r"\(N, 3\)"):
            LocalTangentPlane(TOKYO).from_local(np.zeros(3))
