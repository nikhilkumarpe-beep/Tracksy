"""Run with python -m unittest discover -s tests (uses a temporary database)."""
import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

os.environ["TRACKSY_DEMO"] = "true"
database = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{Path(database.name) / 'demo.db'}"

from app.main import app


class ShipmentBooking(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.client.__enter__()
        cls.addClassCleanup(cls.client.__exit__, None, None, None)
        login = cls.client.post("/api/auth/login", json={"email": "supplier@demo.com", "password": "tracksy2024"})
        cls.headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        cls.shipment = dict(origin_city="Bengaluru", origin_address="Warehouse", origin_country="India",
                            origin_lat=12.9716, origin_lon=77.5946, dest_city="Chennai", dest_country="India",
                            dest_address="Depot", dest_lat=13.0827, dest_lon=80.2707, goods_type="Electronics",
                            weight_kg=500, volume_m3=1.5, transport_mode="road")

    def test_quote_matches_booking_and_tracking(self):
        quote = self.client.post("/api/orders/quote", json=self.shipment, headers=self.headers)
        self.assertEqual(quote.status_code, 200)
        booking = self.client.post("/api/orders/", json=self.shipment, headers=self.headers)
        self.assertEqual(booking.status_code, 200)
        order = booking.json()
        self.assertRegex(order["tracking_id"], r"^[0-9A-F]{32}$")
        for key in ("distance_km", "cost_usd", "carbon_kg"):
            self.assertEqual(order[key], quote.json()[key])
        self.assertAlmostEqual(order["distance_km"], 290, delta=2)
        tracking = self.client.get("/api/tracking/public/" + order["tracking_id"])
        self.assertEqual(tracking.json()["dest"]["city"], "Chennai")
        self.assertEqual(tracking.json()["mode"], "road")

    def test_input_bounds(self):
        for change in ({"weight_kg": 0}, {"dest_lon": 181}, {"volume_m3": -1}):
            result = self.client.post("/api/orders/quote", json=self.shipment | change, headers=self.headers)
            self.assertEqual(result.status_code, 422)

    def test_order_detail_requires_login(self):
        self.assertEqual(self.client.get("/api/orders/1").status_code, 401)

    def test_customer_dashboard_opens_deliveries(self):
        dashboard = self.client.get("/customer/dashboard")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn('id="dispatch-title">My deliveries</h1>', dashboard.text)
        self.assertIn('id="dispatch-list"', dashboard.text)
        self.assertNotIn('class="dispatch-action" href="/supplier/new-order"', dashboard.text)

    def test_unknown_public_tracking_returns_not_found(self):
        response = self.client.get("/api/tracking/public/missing-test-id")
        self.assertEqual(response.status_code, 404)

    def test_readiness_checks_database(self):
        response = self.client.get("/health/ready")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ready"})

    def login(self, email):
        result = self.client.post("/api/auth/login", json={"email": email, "password": "tracksy2024"})
        self.assertEqual(result.status_code, 200)
        return {"Authorization": "Bearer " + result.json()["access_token"]}

    def test_admin_boundaries(self):
        for method, endpoint in [
            ("GET", "tracking/positions"), ("GET", "tracking/live"),
            ("GET", "fleet/drivers"), ("GET", "analytics/summary"),
            ("POST", "disruptions/simulate"), ("POST", "alerts/bulk-read"),
        ]:
            with self.subTest(endpoint=endpoint):
                url = "/api/" + endpoint
                self.assertEqual(self.client.request(method, url).status_code, 401)
                self.assertEqual(self.client.request(method, url, headers=self.headers).status_code, 403)

    def test_tracking_assignment_and_snapshot(self):
        driver = self.login("driver@demo.com")
        admin = self.login("admin@tracksy.io")
        active = self.client.get("/api/orders/?status=in_transit", headers=driver).json()
        order = active[0]
        event = dict(order_id=order["id"], lat=13.01, lon=77.56, heading=45,
                     speed_kmh=30, status="In Transit", message="Dispatch",
                     transport_mode=order["transport_mode"])
        url = "/api/tracking/update"
        self.assertEqual(self.client.post(url, json=event).status_code, 401)
        self.assertEqual(self.client.post(url, headers=self.headers, json=event).status_code, 403)
        pending = self.client.get("/api/orders/?status=pending", headers=admin).json()[0]
        for change, expected in [
            ({"order_id":pending["id"]}, 404), ({"lat":91}, 422), ({"heading":-1}, 422),
            ({"speed_kmh":-1}, 422), ({"transport_mode":"rail"}, 409),
            ({"lat":13.02}, 200), ({"lat":13.03}, 200),
        ]:
            result = self.client.post(url, headers=driver, json=event | change)
            self.assertEqual(result.status_code, expected, result.text)
        snapshot = self.client.get("/api/tracking/positions", headers=admin).json()
        matches = [item["lat"] for item in snapshot if item["id"] == order["id"]]
        self.assertEqual(matches, [13.03])
        public = self.client.get("/api/tracking/public/" + order["tracking_id"])
        self.assertEqual(public.json()["current_pos"]["lat"], 13.03)

    def test_demo_login_and_admin_page(self):
        self.assertIn("Demo Roles", self.client.get("/login").text)
        self.assertIn("Simulate Disruption", self.client.get("/admin/dashboard").text)
