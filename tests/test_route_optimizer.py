import math
import unittest
from types import SimpleNamespace

from app.models import TransportMode
from app.services.route_optimizer import RouteOptimizer


class RouteDistanceTests(unittest.TestCase):
    def setUp(self):
        self.optimizer = RouteOptimizer()

    def test_identical_coordinates(self):
        self.assertEqual(self.optimizer._haversine(12.97, 77.59, 12.97, 77.59), 0.0)

    def test_antipodal_coordinates_are_finite(self):
        # The intermediate haversine value rounds above one for some
        # valid opposing coordinates, including this pair on Python 3.12.
        for latitude in (-89.92, -45.0, 0.0, 45.0, 89.92):
            with self.subTest(latitude=latitude):
                distance = self.optimizer._haversine(latitude, 0, -latitude, 180)
                self.assertAlmostEqual(distance, math.pi * 6371, delta=0.001)

    def test_antimeridian_short_path(self):
        distance = self.optimizer._haversine(0, 179.9, 0, -179.9)
        self.assertAlmostEqual(distance, 6371 * math.radians(0.2), places=6)

    def test_distance_is_symmetric(self):
        forward = self.optimizer._haversine(12.97, 77.59, 13.08, 80.27)
        reverse = self.optimizer._haversine(13.08, 80.27, 12.97, 77.59)
        self.assertAlmostEqual(forward, reverse, places=9)

    def test_long_distance_quote_has_finite_metrics(self):
        shipment = SimpleNamespace(
            origin_lat=-89.92, origin_lon=0,
            dest_lat=89.92, dest_lon=180,
            transport_mode=TransportMode.ROAD, weight_kg=500,
        )
        quote = self.optimizer.quote(shipment)
        for name in ("distance_km", "estimated_hours", "cost_usd", "carbon_kg"):
            with self.subTest(metric=name):
                self.assertTrue(math.isfinite(quote[name]))
                self.assertGreater(quote[name], 0)
