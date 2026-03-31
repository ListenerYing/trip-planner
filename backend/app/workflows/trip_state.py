"""State definitions for the trip planning graph."""

from typing import List, Optional, TypedDict

from app.models.schemas import TripPlan, TripRequest


class TripPlanningState(TypedDict):
    request: TripRequest
    attractions_context: str
    weather_context: str
    hotels_context: str
    planner_response: str
    trip_plan: Optional[TripPlan]
    errors: List[str]

