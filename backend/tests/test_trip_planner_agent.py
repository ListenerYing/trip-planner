import time
import unittest

from app.services.trip_service import TripService
from app.models.schemas import TripPlan, TripRequest


class SleepingToolAdapter:
    def search_poi_context(self, _request):
        time.sleep(0.2)
        return "never reached"

    def weather_context(self, _request):
        time.sleep(0.2)
        return "never reached"

    def hotel_context(self, _request):
        time.sleep(0.2)
        return "never reached"


class FastToolAdapter:
    def search_poi_context(self, _request):
        return "景点上下文"

    def weather_context(self, _request):
        return "天气上下文"

    def hotel_context(self, _request):
        return "酒店上下文"


class FastPlannerChain:
    def invoke(self, _payload):
        return """
```json
{
  "city": "北京",
  "start_date": "2026-04-10",
  "end_date": "2026-04-11",
  "days": [],
  "weather_info": [],
  "overall_suggestions": "ok",
  "budget": {
    "total_attractions": 0,
    "total_hotels": 0,
    "total_meals": 0,
    "total_transportation": 0,
    "total": 0
  }
}
```
"""


class TripServiceTests(unittest.TestCase):
    def test_plan_trip_falls_back_quickly_when_graph_dependencies_timeout(self):
        service = TripService.__new__(TripService)
        service.tool_adapter = SleepingToolAdapter()
        service.planner_chain = FastPlannerChain()
        service.agent_timeout_seconds = 0.05
        service.graph = service._build_graph()

        request = TripRequest(
            city="北京",
            start_date="2026-04-10",
            end_date="2026-04-11",
            travel_days=2,
            transportation="公共交通",
            accommodation="经济型酒店",
            preferences=["历史文化"],
            free_text_input="",
        )

        start = time.perf_counter()
        result = service.plan_trip(request)
        elapsed = time.perf_counter() - start

        self.assertIsInstance(result, TripPlan)
        self.assertEqual(result.city, "北京")
        self.assertEqual(len(result.days), 2)
        self.assertLess(elapsed, 0.5)

    def test_plan_trip_uses_parser_when_planner_returns_json(self):
        service = TripService.__new__(TripService)
        service.tool_adapter = FastToolAdapter()
        service.planner_chain = FastPlannerChain()
        service.agent_timeout_seconds = 0.05
        service.graph = service._build_graph()

        request = TripRequest(
            city="北京",
            start_date="2026-04-10",
            end_date="2026-04-11",
            travel_days=2,
            transportation="公共交通",
            accommodation="经济型酒店",
            preferences=["历史文化"],
            free_text_input="",
        )

        result = service.plan_trip(request)

        self.assertEqual(result.city, "北京")
        self.assertEqual(result.overall_suggestions, "ok")
        self.assertEqual(result.budget.total, 0)


if __name__ == "__main__":
    unittest.main()
