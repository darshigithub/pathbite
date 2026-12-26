import { decodePolyline, formatDistance, formatDuration, formatPriceLevel } from "../src/utils/format";

describe("format utilities", () => {
  test("formats distances", () => {
    expect(formatDistance(850)).toBe("850 m");
    expect(formatDistance(2500)).toBe("2.5 km");
    expect(formatDistance(null)).toBe("Unavailable");
  });

  test("formats durations", () => {
    expect(formatDuration(600)).toBe("10 min");
    expect(formatDuration(3600)).toBe("1 hr");
    expect(formatDuration(5400)).toBe("1 hr 30 min");
    expect(formatDuration(undefined)).toBe("Unavailable");
  });

  test("formats price levels", () => {
    expect(formatPriceLevel(0)).toBe("Free");
    expect(formatPriceLevel(2)).toBe("$$");
    expect(formatPriceLevel(null)).toBe("N/A");
  });

  test("decodes polyline safely", () => {
    expect(decodePolyline("")).toEqual([]);
    const coords = decodePolyline("_p~iF~ps|U_ulLnnqC");
    expect(coords.length).toBe(2);
    expect(coords[0].latitude).toBeCloseTo(38.5, 2);
  });
});
