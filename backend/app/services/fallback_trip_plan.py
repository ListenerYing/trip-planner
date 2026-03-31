"""Fallback trip plan generation."""

from datetime import datetime, timedelta

from app.models.schemas import Attraction, DayPlan, Location, Meal, TripPlan, TripRequest


def build_fallback_trip_plan(request: TripRequest) -> TripPlan:
    """Create a conservative fallback trip plan."""
    start_date = datetime.strptime(request.start_date, "%Y-%m-%d")
    days = []

    for day_index in range(request.travel_days):
        current_date = start_date + timedelta(days=day_index)
        attractions = []
        for offset in range(2):
            attractions.append(
                Attraction(
                    name=f"{request.city}景点{offset + 1}",
                    address=f"{request.city}市",
                    location=Location(
                        longitude=116.4 + day_index * 0.01 + offset * 0.005,
                        latitude=39.9 + day_index * 0.01 + offset * 0.005,
                    ),
                    visit_duration=120,
                    description=f"适合{request.city}行程安排的备用景点",
                    category="景点",
                )
            )

        meals = [
            Meal(type="breakfast", name=f"第{day_index + 1}天早餐", description="当地特色早餐"),
            Meal(type="lunch", name=f"第{day_index + 1}天午餐", description="午餐推荐"),
            Meal(type="dinner", name=f"第{day_index + 1}天晚餐", description="晚餐推荐"),
        ]

        days.append(
            DayPlan(
                date=current_date.strftime("%Y-%m-%d"),
                day_index=day_index,
                description=f"第{day_index + 1}天行程",
                transportation=request.transportation,
                accommodation=request.accommodation,
                attractions=attractions,
                meals=meals,
            )
        )

    return TripPlan(
        city=request.city,
        start_date=request.start_date,
        end_date=request.end_date,
        days=days,
        weather_info=[],
        overall_suggestions=f"这是为您规划的{request.city}{request.travel_days}日备用行程，建议出行前再次确认开放时间与天气。",
    )

