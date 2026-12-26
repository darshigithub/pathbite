import math
from dataclasses import dataclass

EARTH_RADIUS_METERS = 6_371_000.0


@dataclass(frozen=True)
class GeoPoint:
    latitude: float
    longitude: float


def decode_polyline(encoded: str) -> list[GeoPoint]:
    """Decode a Google encoded polyline string into a list of GeoPoint coordinates."""
    if not encoded:
        return []

    points: list[GeoPoint] = []
    index = 0
    lat = 0
    lng = 0
    length = len(encoded)

    while index < length:
        result = 0
        shift = 0
        while True:
            if index >= length:
                raise ValueError("Invalid encoded polyline: truncated latitude.")
            byte = ord(encoded[index]) - 63
            index += 1
            result |= (byte & 0x1F) << shift
            shift += 5
            if byte < 0x20:
                break
        delta_lat = ~(result >> 1) if (result & 1) else (result >> 1)
        lat += delta_lat

        result = 0
        shift = 0
        while True:
            if index >= length:
                raise ValueError("Invalid encoded polyline: truncated longitude.")
            byte = ord(encoded[index]) - 63
            index += 1
            result |= (byte & 0x1F) << shift
            shift += 5
            if byte < 0x20:
                break
        delta_lng = ~(result >> 1) if (result & 1) else (result >> 1)
        lng += delta_lng

        points.append(GeoPoint(latitude=lat / 1e5, longitude=lng / 1e5))

    return points


def _encode_signed_value(value: int) -> str:
    value = ~(value << 1) if value < 0 else (value << 1)
    chunks: list[str] = []
    while value >= 0x20:
        chunks.append(chr((0x20 | (value & 0x1F)) + 63))
        value >>= 5
    chunks.append(chr(value + 63))
    return "".join(chunks)


def encode_polyline(points: list[GeoPoint]) -> str:
    """Encode a list of GeoPoint coordinates into Google encoded polyline format."""
    if not points:
        return ""

    encoded: list[str] = []
    prev_lat = 0
    prev_lng = 0

    for pt in points:
        lat_e5 = round(pt.latitude * 1e5)
        lng_e5 = round(pt.longitude * 1e5)
        encoded.append(_encode_signed_value(lat_e5 - prev_lat))
        encoded.append(_encode_signed_value(lng_e5 - prev_lng))
        prev_lat = lat_e5
        prev_lng = lng_e5

    return "".join(encoded)


def haversine_meters(a: GeoPoint, b: GeoPoint) -> float:
    """Compute great-circle distance between two points in meters."""
    lat1 = math.radians(a.latitude)
    lat2 = math.radians(b.latitude)
    d_lat = math.radians(b.latitude - a.latitude)
    d_lng = math.radians(b.longitude - a.longitude)

    sin_dlat = math.sin(d_lat / 2.0)
    sin_dlng = math.sin(d_lng / 2.0)
    h = sin_dlat * sin_dlat + math.cos(lat1) * math.cos(lat2) * sin_dlng * sin_dlng
    return 2.0 * EARTH_RADIUS_METERS * math.asin(min(1.0, math.sqrt(h)))


def _point_to_segment_distance_meters(p: GeoPoint, a: GeoPoint, b: GeoPoint) -> float:
    """Approximate shortest distance from point p to segment a-b using local equirectangular projection."""
    ref_lat = math.radians((a.latitude + b.latitude + p.latitude) / 3.0)
    cos_lat = math.cos(ref_lat)

    def to_xy(pt: GeoPoint) -> tuple[float, float]:
        x = math.radians(pt.longitude) * EARTH_RADIUS_METERS * cos_lat
        y = math.radians(pt.latitude) * EARTH_RADIUS_METERS
        return x, y

    px, py = to_xy(p)
    ax, ay = to_xy(a)
    bx, by = to_xy(b)

    dx = bx - ax
    dy = by - ay
    seg_len_sq = dx * dx + dy * dy
    if seg_len_sq == 0.0:
        return math.hypot(px - ax, py - ay)

    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg_len_sq))
    proj_x = ax + t * dx
    proj_y = ay + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def min_distance_to_polyline_meters(point: GeoPoint, polyline: list[GeoPoint]) -> float:
    """Return shortest distance in meters from a point to a polyline."""
    if not polyline:
        return float("inf")
    if len(polyline) == 1:
        return haversine_meters(point, polyline[0])

    return min(
        _point_to_segment_distance_meters(point, polyline[i], polyline[i + 1])
        for i in range(len(polyline) - 1)
    )


def sample_route_points(points: list[GeoPoint], spacing_meters: float) -> list[GeoPoint]:
    """Sample points evenly along a polyline (always including start and end)."""
    if not points:
        return []
    if len(points) == 1 or spacing_meters <= 0:
        return [points[0]]

    samples: list[GeoPoint] = [points[0]]
    accumulated = 0.0

    for i in range(len(points) - 1):
        start = points[i]
        end = points[i + 1]
        seg_dist = haversine_meters(start, end)
        if seg_dist == 0.0:
            continue

        remaining_in_seg = seg_dist
        seg_pos = 0.0
        while accumulated + remaining_in_seg >= spacing_meters:
            step = spacing_meters - accumulated
            seg_pos += step
            ratio = seg_pos / seg_dist
            samples.append(
                GeoPoint(
                    latitude=start.latitude + (end.latitude - start.latitude) * ratio,
                    longitude=start.longitude + (end.longitude - start.longitude) * ratio,
                )
            )
            remaining_in_seg -= step
            accumulated = 0.0

        accumulated += remaining_in_seg

    if haversine_meters(samples[-1], points[-1]) > 100.0:
        samples.append(points[-1])

    return samples


def points_to_wkt_linestring(points: list[GeoPoint]) -> str:
    """Format points as PostGIS WKT LINESTRING(lng lat, ...)."""
    coords = ", ".join(f"{pt.longitude} {pt.latitude}" for pt in points)
    return f"LINESTRING({coords})"
