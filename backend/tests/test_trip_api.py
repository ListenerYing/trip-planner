import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.api.main import app


class StubPlanner:
    def __init__(self):
        self.graph_name = "trip-planning-graph"
        self.tool_count = 3


class TripApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_trip_health_uses_multi_agent_planner_shape(self):
        with patch("app.api.routes.trip.get_trip_service", return_value=StubPlanner()):
            response = self.client.get("/api/trip/health")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "healthy")
        self.assertEqual(body["service"], "trip-planner")
        self.assertEqual(body["tools_count"], 3)
        self.assertEqual(body["agent_name"], "trip-planning-graph")


if __name__ == "__main__":
    unittest.main()
