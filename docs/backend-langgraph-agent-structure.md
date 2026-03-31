# Backend LangGraph Agent Structure

## Overview

当前后端 agent 已从 `HelloAgents` 的多 `SimpleAgent` 串联，重构为一个以 `LangGraph` 为核心的单工作流 agent。对外仍然保持原有 FastAPI API，不改前端调用方式。

核心入口：

- `backend/app/api/routes/trip.py`
- `backend/app/services/trip_service.py`
- `backend/app/workflows/trip_planning_graph.py`

## Runtime Flow

请求路径：

`POST /api/trip/plan`

执行链路：

1. FastAPI 路由接收 `TripRequest`
2. 路由调用 `TripService.plan_trip`
3. `TripService` 调用 `TripPlanningGraph.invoke`
4. Graph 按顺序执行各 node
5. 最终返回 `TripPlan`
6. 路由包装为 `TripPlanResponse`

## Agent Graph

Graph 名称：

- `trip-planning-graph`

State 字段定义在：

- `backend/app/workflows/trip_state.py`

主要字段：

- `request`
- `attractions_context`
- `weather_context`
- `hotels_context`
- `planner_response`
- `trip_plan`
- `errors`

Node 顺序：

1. `fetch_attractions`
2. `fetch_weather`
3. `fetch_hotels`
4. `generate_itinerary`
5. `parse_or_fallback`

结束节点：

- `END`

## Node Responsibilities

### 1. `fetch_attractions`

文件：

- `backend/app/workflows/trip_planning_graph.py`
- `backend/app/services/amap_tool_adapter.py`

职责：

- 调用地图兼容适配层获取景点上下文
- 应用超时控制
- 对工具返回的无效文本做归一化过滤

### 2. `fetch_weather`

职责：

- 获取天气上下文
- 失败时返回空字符串，不中断 graph

### 3. `fetch_hotels`

职责：

- 获取酒店上下文
- 作为 planner 的住宿输入

### 4. `generate_itinerary`

文件：

- `backend/app/prompts/trip_prompts.py`
- `backend/app/services/trip_service.py`

职责：

- 拼装 planner prompt
- 调用 LangChain chat model
- 输出原始 JSON 文本或空字符串

说明：

- 如果没有配置 LLM key，则使用 `NullPlannerChain`
- `NullPlannerChain` 不抛错，只返回空字符串，后续自然进入 fallback

### 5. `parse_or_fallback`

文件：

- `backend/app/services/trip_plan_parser.py`
- `backend/app/services/fallback_trip_plan.py`

职责：

- 尝试从模型输出中提取 JSON
- 解析为 `TripPlan`
- 如果 planner 无输出、上下文全部缺失、或 JSON 解析失败，则生成备用行程

## Component Map

### API Layer

- `backend/app/api/routes/trip.py`

只负责 HTTP 输入输出，不负责业务编排。

### Application Service

- `backend/app/services/trip_service.py`

职责：

- 管理 graph 生命周期
- 作为新的后端统一入口
- 为健康检查暴露 `graph_name` 和 `tool_count`

### Prompt Layer

- `backend/app/prompts/trip_prompts.py`

职责：

- 复用并集中管理原有提示词
- 生成 attractions/weather/hotel/planner query

### Tool Adapter Layer

- `backend/app/services/amap_tool_adapter.py`

职责：

- 兼容现有 `hello_agents.tools.MCPTool`
- 将地图工具能力压缩成适合 graph node 使用的 3 个文本上下文方法

### Model Layer

- `backend/app/services/llm_service.py`

职责：

- 提供 LangChain `ChatOpenAI`
- 兼容 `LLM_*` 和 `OPENAI_*` 环境变量
- 无 key 时返回 `None`

### Compatibility Layer

- `backend/app/agents/trip_planner_agent.py`

职责：

- 保留旧入口名 `MultiAgentTripPlanner`
- 内部直接委托给 `TripService`
- 避免老 import 立即失效

## Why This Structure

这次结构的重点不是“更多 agent”，而是“更稳的编排边界”。

选择这个结构的原因：

- API 保持不变，前端零迁移
- Prompt、解析、fallback、tool 调用、graph 编排被拆到独立文件
- 任何单个节点失败都不会直接拖垮整个请求
- 没有 LLM key 时依然可以返回合法 fallback 结果
- 后续如果要把地图能力改成原生 LangChain tools，只需要替换 adapter 和 graph node，不必重写 API

## Minimal File List

关键文件如下：

- `backend/app/api/routes/trip.py`
- `backend/app/services/trip_service.py`
- `backend/app/services/llm_service.py`
- `backend/app/services/amap_tool_adapter.py`
- `backend/app/services/trip_plan_parser.py`
- `backend/app/services/fallback_trip_plan.py`
- `backend/app/prompts/trip_prompts.py`
- `backend/app/workflows/trip_state.py`
- `backend/app/workflows/trip_planning_graph.py`
- `backend/app/agents/trip_planner_agent.py`

## Verification Status

已验证：

- 后端单元测试通过
- FastAPI app 可导入
- `GET /api/trip/health` 可返回健康状态
- `POST /api/trip/plan` 在当前环境下可返回合法结构，必要时走 fallback
