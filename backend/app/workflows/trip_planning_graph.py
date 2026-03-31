"""LangGraph workflow for trip planning."""

from langgraph.graph import END, StateGraph

from app.prompts.trip_prompts import (
    PLANNER_SYSTEM_PROMPT,
    build_planner_user_prompt,
)
from app.services.amap_tool_adapter import run_with_timeout
from app.services.fallback_trip_plan import build_fallback_trip_plan
from app.services.trip_plan_parser import parse_trip_plan_response
from app.workflows.trip_state import TripPlanningState


class TripPlanningGraph:
    """Build and run the trip planning graph."""

    def __init__(self, tool_adapter, planner_chain, timeout_seconds: float = 8):
        self.tool_adapter = tool_adapter
        self.planner_chain = planner_chain
        self.timeout_seconds = timeout_seconds
        self.graph = self._build()

    @property
    def name(self) -> str:
        return "trip-planning-graph"

    def _build(self):
        graph = StateGraph(TripPlanningState)
        graph.add_node("fetch_attractions", self.fetch_attractions)
        graph.add_node("fetch_weather", self.fetch_weather)
        graph.add_node("fetch_hotels", self.fetch_hotels)
        graph.add_node("generate_itinerary", self.generate_itinerary)
        graph.add_node("parse_or_fallback", self.parse_or_fallback)
        graph.set_entry_point("fetch_attractions")
        graph.add_edge("fetch_attractions", "fetch_weather")
        graph.add_edge("fetch_weather", "fetch_hotels")
        graph.add_edge("fetch_hotels", "generate_itinerary")
        graph.add_edge("generate_itinerary", "parse_or_fallback")
        graph.add_edge("parse_or_fallback", END)
        return graph.compile()

    def invoke(self, request):
        state = TripPlanningState(
            request=request,
            attractions_context="",
            weather_context="",
            hotels_context="",
            planner_response="",
            trip_plan=None,
            errors=[],
        )
        return self.graph.invoke(state)

    def fetch_attractions(self, state: TripPlanningState):
        context = run_with_timeout(
            lambda: self.tool_adapter.search_poi_context(state["request"]),
            self.timeout_seconds,
        )
        return {"attractions_context": self._normalize_context(context)}

    def fetch_weather(self, state: TripPlanningState):
        context = run_with_timeout(
            lambda: self.tool_adapter.weather_context(state["request"]),
            self.timeout_seconds,
        )
        return {"weather_context": self._normalize_context(context)}

    def fetch_hotels(self, state: TripPlanningState):
        context = run_with_timeout(
            lambda: self.tool_adapter.hotel_context(state["request"]),
            self.timeout_seconds,
        )
        return {"hotels_context": self._normalize_context(context)}

    def generate_itinerary(self, state: TripPlanningState):
        user_prompt = build_planner_user_prompt(
            state["request"],
            state["attractions_context"],
            state["weather_context"],
            state["hotels_context"],
        )
        response = run_with_timeout(
            lambda: self.planner_chain.invoke(
                {
                    "system_prompt": PLANNER_SYSTEM_PROMPT,
                    "user_prompt": user_prompt,
                }
            ),
            self.timeout_seconds,
        )
        if isinstance(response, dict) and "text" in response:
            response = response["text"]
        return {"planner_response": response or ""}

    def parse_or_fallback(self, state: TripPlanningState):
        try:
            has_context = any(
                [
                    state["attractions_context"],
                    state["weather_context"],
                    state["hotels_context"],
                ]
            )
            if state["planner_response"] and has_context:
                plan = parse_trip_plan_response(state["planner_response"])
            else:
                plan = build_fallback_trip_plan(state["request"])
            return {"trip_plan": plan}
        except Exception as exc:
            return {
                "trip_plan": build_fallback_trip_plan(state["request"]),
                "errors": state["errors"] + [str(exc)],
            }

    def _normalize_context(self, response: str) -> str:
        if not response:
            return ""
        invalid_markers = [
            "<tool_call>",
            "TOOL_CALL:",
            "让我尝试",
            "另一种方式",
            "调用地图搜索工具",
            "调用天气查询功能",
            "使用正确的参数格式",
        ]
        if any(marker in response for marker in invalid_markers):
            return ""
        return response.strip()
