"""Compatibility adapter for the existing Amap MCP integration."""

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

from app.models.schemas import TripRequest
from app.services.amap_service import get_amap_mcp_tool
from app.prompts.trip_prompts import (
    build_attraction_query,
    build_hotel_query,
    build_weather_query,
)


class AmapToolAdapter:
    """Wrap the current MCPTool and expose text context helpers."""

    def __init__(self):
        self.mcp_tool = get_amap_mcp_tool()

    def search_poi_context(self, request: TripRequest) -> str:
        return self._run_text_search(build_attraction_query(request), request.city)

    def weather_context(self, request: TripRequest) -> str:
        return self._run_weather_search(request.city, build_weather_query(request))

    def hotel_context(self, request: TripRequest) -> str:
        return self._run_text_search(build_hotel_query(request), request.city)

    def _run_text_search(self, query: str, city: str) -> str:
        keyword = query.split("的", 1)[-1].split("相关", 1)[0].replace("适合", "").replace("酒店", "酒店")
        return self.mcp_tool.run(
            {
                "action": "call_tool",
                "tool_name": "maps_text_search",
                "arguments": {
                    "keywords": keyword,
                    "city": city,
                    "citylimit": "true",
                },
            }
        )

    def _run_weather_search(self, city: str, _query: str) -> str:
        return self.mcp_tool.run(
            {
                "action": "call_tool",
                "tool_name": "maps_weather",
                "arguments": {"city": city},
            }
        )


def run_with_timeout(func, timeout_seconds: float):
    """Run a callable with a timeout and return an empty string on failure."""
    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(func)
    try:
        return future.result(timeout=timeout_seconds)
    except FuturesTimeoutError:
        future.cancel()
        return ""
    except Exception:
        return ""
    finally:
        executor.shutdown(wait=False, cancel_futures=True)

