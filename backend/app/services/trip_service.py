"""Application service for trip planning."""

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser

from app.services.amap_tool_adapter import AmapToolAdapter
from app.services.llm_service import get_chat_model
from app.workflows.trip_planning_graph import TripPlanningGraph


class PlannerChain:
    """Small adapter that turns a chat model into a simple invoke API."""

    def __init__(self, chat_model):
        self.chat_model = chat_model
        self.output_parser = StrOutputParser()

    def invoke(self, payload):
        response = self.chat_model.invoke(
            [
                SystemMessage(content=payload["system_prompt"]),
                HumanMessage(content=payload["user_prompt"]),
            ]
        )
        return self.output_parser.invoke(response)


class NullPlannerChain:
    """Fallback planner used when no LLM credentials are configured."""

    def invoke(self, _payload):
        return ""


class TripService:
    """Backend entrypoint for trip planning."""

    def __init__(self):
        self.agent_timeout_seconds = 8
        self.tool_adapter = AmapToolAdapter()
        chat_model = get_chat_model()
        self.planner_chain = PlannerChain(chat_model) if chat_model else NullPlannerChain()
        self.graph = self._build_graph()

    @property
    def graph_name(self) -> str:
        return self.graph.name

    @property
    def tool_count(self) -> int:
        return 3

    def _build_graph(self):
        return TripPlanningGraph(
            tool_adapter=self.tool_adapter,
            planner_chain=self.planner_chain,
            timeout_seconds=self.agent_timeout_seconds,
        )

    def plan_trip(self, request):
        result = self.graph.invoke(request)
        return result["trip_plan"]


_trip_service = None


def get_trip_service() -> TripService:
    """Singleton access for the trip service."""
    global _trip_service
    if _trip_service is None:
        _trip_service = TripService()
    return _trip_service
