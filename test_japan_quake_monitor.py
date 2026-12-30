import csv
import os
import tempfile
import unittest

from japan_quake_monitor import (
    JAPAN_BBOX,
    SAMPLE,
    append_csv,
    filter_quakes,
    format_quake,
    in_bbox,
    parse_feed,
)


class ParseTests(unittest.TestCase):
    def test_parse_sorts_newest_first(self):
        quakes = parse_feed(SAMPLE)
        self.assertEqual([q.id for q in quakes], ["sample001", "sample002", "sample003"])

    def test_parse_skips_incomplete_features(self):
        data = {"features": [{"id": "x", "properties": {}, "geometry": {}}]}
        self.assertEqual(parse_feed(data), [])

    def test_fields(self):
        q = parse_feed(SAMPLE)[0]
        self.assertEqual(q.mag, 5.6)
        self.assertEqual(q.depth_km, 42.0)
        self.assertFalse(q.tsunami)


class FilterTests(unittest.TestCase):
    def setUp(self):
        self.quakes = parse_feed(SAMPLE)

    def test_japan_bbox(self):
        inside = [q.id for q in self.quakes if in_bbox(q, JAPAN_BBOX)]
        self.assertEqual(inside, ["sample001", "sample003"])

    def test_min_mag_and_region(self):
        result = filter_quakes(self.quakes, 4.5, JAPAN_BBOX)
        self.assertEqual([q.id for q in result], ["sample001"])

    def test_global_keeps_all_above_mag(self):
        result = filter_quakes(self.quakes, 4.5, None)
        self.assertEqual([q.id for q in result], ["sample001", "sample002"])


class OutputTests(unittest.TestCase):
    def test_format_has_mag_time_place(self):
        text = format_quake(parse_feed(SAMPLE)[0])
        self.assertIn("M5.6", text)
        self.assertIn("JST", text)
        self.assertIn("Sample City", text)

    def test_tsunami_flag_shown(self):
        text = format_quake(parse_feed(SAMPLE)[1])
        self.assertIn("tsunami flag", text)

    def test_csv_append_dedupes(self):
        quakes = parse_feed(SAMPLE)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "log.csv")
            append_csv(path, quakes)
            append_csv(path, quakes)  # second run adds nothing
            with open(path, newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["id"], "sample001")


if __name__ == "__main__":
    unittest.main()
