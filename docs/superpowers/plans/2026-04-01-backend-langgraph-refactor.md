# Backend LangGraph Refactor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the backend's HelloAgents orchestration with a minimal LangChain and LangGraph workflow while preserving existing API contracts and prompts.

**Architecture:** Keep FastAPI routes and Pydantic schemas stable. Introduce a `TripApplicationService` backed by a LangGraph state machine with sequential context-collection nodes and a final planner node. Keep the current Amap MCP integration behind a compatibility adapter and preserve fallback behavior.

**Tech Stack:** FastAPI, Pydantic v2, LangChain, LangGraph, langchain-openai, hello-agents MCPTool adapter, unittest, TestClient

---

### Task 1: Stabilize repository and docs

**Files:**
- Create: `.gitignore`
- Create: `docs/superpowers/specs/2026-04-01-backend-langgraph-refactor-design.md`
- Create: `docs/superpowers/plans/2026-04-01-backend-langgraph-refactor.md`

- [ ] **Step 1: Add ignore rules**

Add root ignore rules for local env files, caches, Python artifacts, and frontend dependencies.

- [ ] **Step 2: Save the approved design**

Write the backend-only design document with architecture, boundaries, and file responsibilities.

- [ ] **Step 3: Save the implementation plan**

Write this plan to disk for execution tracking.

- [ ] **Step 4: Review repository status**

Run: `git status --short`
Expected: Only intended docs and source files appear as tracked changes.

### Task 2: Write failing compatibility tests first

**Files:**
- Modify: `backend/tests/test_trip_planner_agent.py`
- Modify: `backend/tests/test_trip_api.py`

- [ ] **Step 1: Write a failing service-level fallback test**

Add a test that targets the new orchestration facade and asserts timeout-driven fallback behavior.

- [ ] **Step 2: Run the targeted test to verify failure**

Run: `cd backend && python -m unittest tests.test_trip_planner_agent -v`
Expected: FAIL because the new service or graph facade does not exist yet.

- [ ] **Step 3: Extend API compatibility test toward the new service shape**

Patch the API route dependency to use the new service getter and assert health output remains compatible.

- [ ] **Step 4: Run API test to verify failure or incomplete wiring**

Run: `cd backend && python -m unittest tests.test_trip_api -v`
Expected: FAIL until route wiring is updated.

### Task 3: Introduce prompts, parser, fallback, and tool adapter

**Files:**
- Create: `backend/app/prompts/__init__.py`
- Create: `backend/app/prompts/trip_prompts.py`
- Create: `backend/app/services/amap_tool_adapter.py`
- Create: `backend/app/services/trip_plan_parser.py`
- Create: `backend/app/services/fallback_trip_plan.py`

- [ ] **Step 1: Extract prompt constants and query builders**

Move reusable prompt text and planner query construction into `trip_prompts.py`.

- [ ] **Step 2: Add JSON parsing helper**

Implement a parser that extracts JSON from plain text or fenced code blocks and returns `TripPlan`.

- [ ] **Step 3: Add fallback plan helper**

Move the current fallback itinerary creation into a dedicated helper module.

- [ ] **Step 4: Add Amap compatibility adapter**

Wrap the existing `MCPTool` and expose simple text-context methods for attractions, weather, and hotels.

- [ ] **Step 5: Run the parser and fallback tests**

Run: `cd backend && python -m unittest tests.test_trip_planner_agent -v`
Expected: Remaining failures are now only about graph/service wiring.

### Task 4: Build LangChain and LangGraph orchestration

**Files:**
- Create: `backend/app/workflows/__init__.py`
- Create: `backend/app/workflows/trip_state.py`
- Create: `backend/app/workflows/trip_planning_graph.py`
- Modify: `backend/app/services/llm_service.py`
- Create: `backend/app/services/trip_service.py`

- [ ] **Step 1: Add LangChain model factory**

Implement `get_chat_model()` using environment-compatible settings.

- [ ] **Step 2: Define graph state**

Create typed state for request, intermediate contexts, planner output, parsed trip plan, and errors.

- [ ] **Step 3: Implement graph nodes**

Add sequential nodes for attractions, weather, hotels, planner generation, and parse-or-fallback.

- [ ] **Step 4: Implement application service**

Expose a singleton service that calls the graph and serves as the new backend entrypoint.

- [ ] **Step 5: Run service tests**

Run: `cd backend && python -m unittest tests.test_trip_planner_agent -v`
Expected: PASS for service fallback and parse cases.

### Task 5: Preserve route and legacy entry compatibility

**Files:**
- Modify: `backend/app/api/routes/trip.py`
- Modify: `backend/app/agents/trip_planner_agent.py`

- [ ] **Step 1: Rewire the API route**

Change the route to call `get_trip_service()` while keeping the HTTP contract unchanged.

- [ ] **Step 2: Add a thin legacy compatibility wrapper**

Keep `get_trip_planner_agent()` and `MultiAgentTripPlanner` as wrappers delegating to the new service so older imports still work.

- [ ] **Step 3: Run API tests**

Run: `cd backend && python -m unittest tests.test_trip_api -v`
Expected: PASS with the compatibility route shape preserved.

### Task 6: Add dependencies and verify end-to-end startup

**Files:**
- Modify: `backend/requirements.txt`

- [ ] **Step 1: Add LangChain dependencies**

Add the minimum packages needed for `LangChain`, `LangGraph`, and `langchain-openai`.

- [ ] **Step 2: Install backend dependencies**

Run: `cd backend && python -m pip install -r requirements.txt`
Expected: Successful installation.

- [ ] **Step 3: Run the backend test suite**

Run: `cd backend && python -m unittest discover -s tests -v`
Expected: PASS with 0 failures.

- [ ] **Step 4: Verify the app imports and starts**

Run: `cd backend && python -c "from app.api.main import app; print(app.title)"`
Expected: Prints the FastAPI app title without import errors.

- [ ] **Step 5: Smoke-test the health route**

Run: `cd backend && python - <<'PY'\nfrom fastapi.testclient import TestClient\nfrom app.api.main import app\nclient = TestClient(app)\nprint(client.get('/api/trip/health').json())\nPY`
Expected: JSON containing `"status": "healthy"`.

### Task 7: Commit and publish

**Files:**
- Modify: all intended tracked files

- [ ] **Step 1: Review the final diff**

Run: `git status --short && git diff -- backend`
Expected: Only intended backend and docs changes are present.

- [ ] **Step 2: Create the initial commit**

Run: `git add . && git commit -m "refactor: migrate backend trip planner to langgraph"`
Expected: Commit created on `main`.

- [ ] **Step 3: Push to remote**

Run: `git push -u origin main`
Expected: Branch published successfully.
