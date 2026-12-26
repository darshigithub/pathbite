import pytest

from app.utils.polyline import (
    GeoPoint,
    decode_polyline,
    encode_polyline,
    haversine_meters,
    min_distance_to_polyline_meters,
    points_to_wkt_linestring,
    sample_route_points,
)


def test_encode_and_decode_roundtrip():
    points = [
        GeoPoint(12.9716, 77.5946),
        GeoPoint(12.7159, 77.2812),
        GeoPoint(12.2958, 76.6394),
    ]
    encoded = encode_polyline(points)
    decoded = decode_polyline(encoded)
    assert len(decoded) == len(points)
    for orig, dec in zip(points, decoded):
        assert abs(orig.latitude - dec.latitude) < 1e-4
        assert abs(orig.longitude - dec.longitude) < 1e-4


def test_decode_empty_polyline():
    assert decode_polyline("") == []


def test_decode_invalid_polyline_raises():
    with pytest.raises(ValueError, match="truncated"):
        decode_polyline("_p~iF")


def test_haversine_bengaluru_to_mysuru_approx():
    blr = GeoPoint(12.9716, 77.5946)
    mys = GeoPoint(12.2958, 76.6394)
    dist = haversine_meters(blr, mys)
    assert 120_000 < dist < 140_000


def test_min_distance_to_polyline():
    route = [GeoPoint(12.9716, 77.5946), GeoPoint(12.2958, 76.6394)]
    near_point = GeoPoint(12.6337, 77.1170)  # midpoint
    far_point = GeoPoint(12.9000, 76.9000)

    assert min_distance_to_polyline_meters(near_point, route) < 500
    assert min_distance_to_polyline_meters(far_point, route) > 20_000


def test_sample_route_points_covers_full_route():
    blr = GeoPoint(12.9716, 77.5946)
    mys = GeoPoint(12.2958, 76.6394)
    samples = sample_route_points([blr, mys], spacing_meters=15_000)

    assert len(samples) >= 8
    assert haversine_meters(samples[0], blr) < 1.0
    assert haversine_meters(samples[-1], mys) < 150.0


def test_points_to_wkt_linestring():
    wkt = points_to_wkt_linestring([GeoPoint(12.9, 77.5), GeoPoint(12.3, 76.6)])
    assert wkt == "LINESTRING(77.5 12.9, 76.6 12.3)"
