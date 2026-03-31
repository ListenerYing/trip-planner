"""Helpers for parsing planner responses into TripPlan models."""

import json

from app.models.schemas import TripPlan


def extract_json_text(response: str) -> str:
    """Extract JSON content from model output."""
    if "```json" in response:
        start = response.find("```json") + 7
        end = response.find("```", start)
        return response[start:end].strip()
    if "```" in response:
        start = response.find("```") + 3
        end = response.find("```", start)
        return response[start:end].strip()
    if "{" in response and "}" in response:
        start = response.find("{")
        end = response.rfind("}") + 1
        return response[start:end].strip()
    raise ValueError("响应中未找到 JSON 数据")


def parse_trip_plan_response(response: str) -> TripPlan:
    """Parse planner text output into a TripPlan."""
    json_text = extract_json_text(response)
    return TripPlan(**json.loads(json_text))

