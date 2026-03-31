"""Prompt constants and builders for the trip planning workflow."""

from app.models.schemas import TripRequest


ATTRACTION_AGENT_PROMPT = """你是景点搜索专家。你的任务是根据城市和用户偏好搜索合适的景点。

重要提示:
你必须使用工具来搜索景点。不要自己编造景点信息。
"""

WEATHER_AGENT_PROMPT = """你是天气查询专家。你的任务是查询指定城市的天气信息。

重要提示:
你必须使用工具来查询天气。不要自己编造天气信息。
"""

HOTEL_AGENT_PROMPT = """你是酒店推荐专家。你的任务是根据城市和景点位置推荐合适的酒店。

重要提示:
你必须使用工具来搜索酒店。不要自己编造酒店信息。
"""

PLANNER_SYSTEM_PROMPT = """你是行程规划专家。你的任务是根据景点信息、天气信息和酒店信息生成详细的旅行计划。

请严格输出合法 JSON，结构必须满足既有 TripPlan schema。

要求:
1. weather_info 数组必须包含每一天的天气信息
2. 温度必须是纯数字
3. 每天安排 2-3 个景点
4. 考虑景点之间的距离和游览时间
5. 每天必须包含早中晚三餐
6. 必须包含预算信息
"""


def build_attraction_query(request: TripRequest) -> str:
    keyword = request.preferences[0] if request.preferences else "景点"
    return f"请搜索{request.city}的{keyword}相关景点，并返回适合旅行规划的简明上下文。"


def build_weather_query(request: TripRequest) -> str:
    return f"请查询{request.city}在{request.start_date}到{request.end_date}期间的天气信息，并返回适合旅行规划的简明上下文。"


def build_hotel_query(request: TripRequest) -> str:
    return f"请搜索{request.city}适合{request.accommodation}偏好的酒店，并返回适合旅行规划的简明上下文。"


def build_planner_user_prompt(
    request: TripRequest,
    attractions: str,
    weather: str,
    hotels: str,
) -> str:
    prompt = f"""请根据以下信息生成{request.city}的{request.travel_days}天旅行计划:

基本信息:
- 城市: {request.city}
- 日期: {request.start_date} 至 {request.end_date}
- 天数: {request.travel_days}
- 交通方式: {request.transportation}
- 住宿偏好: {request.accommodation}
- 偏好: {', '.join(request.preferences) if request.preferences else '无'}

景点信息:
{attractions or "暂无可靠景点结果，请基于常见城市旅行规律给出稳健安排。"}

天气信息:
{weather or "暂无可靠天气结果，请给出保守出行建议。"}

酒店信息:
{hotels or "暂无可靠酒店结果，请给出通用住宿建议。"}

输出要求:
- 仅输出 JSON 或 markdown 代码块中的 JSON
- 必须包含 city/start_date/end_date/days/weather_info/overall_suggestions/budget
- 每天必须包含 attractions 与 meals
- 预算字段必须为数字
"""
    if request.free_text_input:
        prompt += f"\n额外要求:\n{request.free_text_input}\n"
    return prompt

