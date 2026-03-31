"""Legacy compatibility wrapper around the new trip planning service."""

from app.services.trip_service import get_trip_service


class MultiAgentTripPlanner:
    """Compatibility facade that delegates to TripService."""

    def __init__(self):
        self._service = get_trip_service()

    def plan_trip(self, request):
        return self._service.plan_trip(request)


_multi_agent_planner = None


def get_trip_planner_agent() -> MultiAgentTripPlanner:
    """Compatibility singleton for older imports."""
    global _multi_agent_planner
    if _multi_agent_planner is None:
        _multi_agent_planner = MultiAgentTripPlanner()
    return _multi_agent_planner
