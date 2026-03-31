# 后端 LangChain LangGraph 最小化重构设计

## 背景

当前后端使用 `HelloAgents + SimpleAgent + MCPTool` 组织旅行规划流程。对外 API 已经被前端消费，短期目标不是改动接口，而是将后端内部执行引擎切换到 `LangChain + LangGraph`，并保留原有提示词、请求响应模型、降级策略与 API 兼容性。

本次重构只覆盖 `backend/`，不改前端。

## 目标

- 保持 `POST /api/trip/plan` 和 `GET /api/trip/health` 不变
- 保持 `TripRequest`、`TripPlanResponse`、`TripPlan` 等 schema 不变
- 复用现有后端中的核心提示词文本
- 用 `LangGraph` 替换当前手写串行多 agent 编排
- 用 `LangChain` 替换当前 `HelloAgentsLLM` 直连方式
- 保留高德地图现有接入能力，先通过兼容适配层接入，不在本轮改造成完整的原生 LangChain tool 体系
- 保留超时、结果清洗、JSON 解析、fallback 行程生成
- 保证测试可运行，服务可启动

## 非目标

- 不改前端接口
- 不重写地图服务为全新 SDK
- 不引入持久化记忆或多轮会话状态
- 不改 POI 与地图其他路由的业务行为
- 不做大范围 schema 调整

## 推荐方案

采用一个最小的工作流图替代当前 `MultiAgentTripPlanner`：

`Trip API -> TripApplicationService -> LangGraph TripPlanningGraph -> nodes -> TripPlan`

图中的节点按当前流程保持四段：

1. `fetch_attractions`
2. `fetch_weather`
3. `fetch_hotels`
4. `generate_itinerary`
5. `parse_or_fallback`

前三个节点负责收集上下文，第四个节点负责整合生成 JSON，第五个节点负责解析和降级。虽然前三个节点逻辑上可并行，但最小方案先保持顺序执行，减少复杂度并更稳定地复用现有超时语义。

## 架构

### 1. API 层

保留现有 FastAPI 路由：

- `backend/app/api/routes/trip.py`

职责：

- 接收 `TripRequest`
- 调用新的应用服务
- 返回原有 `TripPlanResponse`
- 健康检查返回兼容字段

### 2. 应用服务层

新增：

- `backend/app/services/trip_service.py`

职责：

- 作为 API 与 LangGraph 之间的稳定入口
- 暴露 `plan_trip(request: TripRequest) -> TripPlan`
- 管理 graph 实例的单例生命周期
- 为健康检查暴露 graph 元数据

### 3. 工作流层

新增：

- `backend/app/workflows/trip_planning_graph.py`
- `backend/app/workflows/trip_state.py`

职责：

- 定义 LangGraph `StateGraph`
- 明确 state 字段，包括请求、各阶段原始结果、最终响应文本、解析后的结果、错误信息
- 将现有“多 agent 串行步骤”映射为可测试的节点函数

建议 state 字段：

- `request`
- `attractions_context`
- `weather_context`
- `hotels_context`
- `planner_response`
- `trip_plan`
- `errors`

### 4. Prompt 层

新增：

- `backend/app/prompts/trip_prompts.py`

职责：

- 存放从旧 `trip_planner_agent.py` 提取出的提示词常量
- 尽量原文复用
- 提供 planner prompt 与各阶段 query builder

### 5. LLM 层

重构：

- `backend/app/services/llm_service.py`

职责：

- 返回 LangChain chat model 实例
- 从环境变量读取模型配置
- 优先兼容现有 `OPENAI_*` 与 `LLM_*` 环境变量

首选实现：

- `langchain_openai.ChatOpenAI`

原因：

- 与现有 `OPENAI_BASE_URL`、`OPENAI_API_KEY`、兼容 OpenAI API 的供应商更匹配
- 改动最小

### 6. 地图工具适配层

新增：

- `backend/app/services/amap_tool_adapter.py`

职责：

- 封装现有 `hello_agents.tools.MCPTool`
- 向 graph node 暴露稳定方法：
  - `search_poi_context`
  - `weather_context`
  - `hotel_context`
- 本轮返回文本上下文，不强制做结构化大改

这样能把 HelloAgents 依赖收缩到“地图工具兼容层”，而不是继续散落在 agent 编排层和 LLM 层。

### 7. 解析与降级层

新增：

- `backend/app/services/trip_plan_parser.py`
- `backend/app/services/fallback_trip_plan.py`

职责：

- 从 LLM 文本中提取 JSON
- 转成 `TripPlan`
- 失败时生成备用计划

## 数据流

1. API 收到 `TripRequest`
2. `TripApplicationService` 调用 graph
3. graph 依次获取景点、天气、酒店上下文
4. graph 将上下文与原请求交给 planner prompt
5. LLM 返回 JSON 或包裹在 markdown code block 中的 JSON
6. parser 将结果转成 `TripPlan`
7. 如任何阶段失败，记录错误并尽量进入 fallback
8. API 返回 `TripPlanResponse`

## 错误处理

- 单个上下文节点失败时，不中断整体流程，记录错误并返回空上下文
- planner 失败或 JSON 不可解析时，返回 fallback 行程
- 保留阶段超时控制，继续沿用短超时避免前端长时间卡住

## 测试策略

测试以最小回归为主：

- API 健康检查 shape 兼容
- graph/service 在节点超时时快速 fallback
- planner 文本解析成功时返回 `TripPlan`
- parser 无法解析时走 fallback

必要时更新原有 `test_trip_planner_agent.py`，但新的中心对象应转向 `TripApplicationService` 或 graph facade，而不是旧 agent 类。

## 文件调整方案

新增文件：

- `backend/app/prompts/__init__.py`
- `backend/app/prompts/trip_prompts.py`
- `backend/app/workflows/__init__.py`
- `backend/app/workflows/trip_state.py`
- `backend/app/workflows/trip_planning_graph.py`
- `backend/app/services/amap_tool_adapter.py`
- `backend/app/services/trip_plan_parser.py`
- `backend/app/services/fallback_trip_plan.py`
- `backend/app/services/trip_service.py`

重构文件：

- `backend/app/api/routes/trip.py`
- `backend/app/services/llm_service.py`
- `backend/requirements.txt`
- `backend/tests/test_trip_api.py`
- `backend/tests/test_trip_planner_agent.py`

兼容保留文件：

- `backend/app/agents/trip_planner_agent.py`

处理方式：

- 变成薄兼容入口，内部委托给新的 `TripApplicationService`
- 这样可以减少现有 import 断裂

## 技术栈

- FastAPI
- Pydantic v2
- LangChain
- LangGraph
- langchain-openai
- 现有 hello-agents MCPTool 兼容适配

## 可运行判定

满足以下条件即视为完成本轮目标：

- 后端依赖安装成功
- 核心测试通过
- `uvicorn app.api.main:app` 可启动
- `GET /api/trip/health` 正常响应
- `POST /api/trip/plan` 在 mock 或降级场景下返回合法数据结构
