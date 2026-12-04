# Axiom
### AI Workflow Execution & Observability

**From black-box AI agents to transparent, controllable workflows.**

Axiom is a lightweight AI workflow execution and observability platform that transforms natural-language business tasks into structured execution plans, runs them through tools, and provides real-time visibility into every step.

Instead of treating an AI agent as a black box, Axiom makes its execution traceable, monitorable, and controllable.

---

## The Problem

AI agents are becoming capable of handling increasingly complex business tasks, from retrieving customer information to searching internal documentation and automating operational workflows.

But as these agents move beyond simple demos and into real workflows, a critical challenge emerges:

**How do you trust an AI agent when you cannot clearly see what it is doing?**

A typical agent workflow can involve multiple decisions, tool calls, external data retrieval, and actions that may fail or produce unexpected results.

Without proper execution visibility, developers and operators can struggle to answer fundamental questions:

- What steps did the agent decide to take?
- Which tools did it invoke, and with what inputs?
- Did a tool fail, return unexpected data, or get retried?
- Did the agent actually complete the task, or merely claim it did?
- Should a sensitive action require human approval before execution?

The gap isn't simply making AI agents smarter. It's making their execution **observable, reliable, and accountable.**

---

## The Solution — Axiom

Axiom introduces an execution and observability layer around AI-powered workflows.

Users submit a task in natural language. Axiom converts it into a structured plan, allows the user to review it, executes the workflow through available tools, and exposes the entire execution process through a visual timeline.

Every run provides visibility into the plan, tool calls, execution status, outputs, errors, retries, and final result.

The goal is simple:

**Make AI workflow execution something you can inspect, understand, and control.**

---

## Key Features

- **Natural Language Task Execution** — Turn business requests into structured, executable workflows.
- **AI Workflow Planning** — Generate step-by-step plans with tool selection and expected outputs.
- **Human-in-the-Loop Approval** — Review execution plans and approve sensitive actions before they proceed.
- **Execution Timeline** — Track individual workflow steps through pending, running, completed, and failed states.
- **Tool-Level Observability** — Inspect tool inputs, outputs, execution status, and errors.
- **LLM Request Observability** — Inspect the provider, model, status, latency, and secondary-fallback usage for each LLM request.
- **Provider Fallback** — Retry a request with a configured secondary provider after a temporary primary-provider error or timeout.
- **Failure Handling & Retries** — Recover from failed tool calls with controlled retry logic.
- **Grounded Results** — Generate final responses using actual execution results instead of assuming actions succeeded.
- **Run History** — Persist workflow executions and inspect previous runs.

---

## Example Workflow

**User Request:**

> "Find the latest information about customer Acme Corp, search our internal documents for their renewal details, and create a follow-up task."

Axiom breaks the request into steps:

1. Retrieve customer information using the **CRM Lookup** tool (`crm_lookup`).
2. Search relevant documents using the **Document Search** tool (`doc_search`).
3. Summarize the retrieved information and identify renewal details.
4. Prepare a follow-up task for human review (`task_creator`).
5. Execute the approved action and generate a final grounded summary.

The user can inspect each step, view tool outputs, identify failures, and understand how the workflow reached its final result.

---

## Architecture

Axiom follows a modular architecture separating the user interface, workflow orchestration, AI planning, and tool execution.

- **Frontend:** React, Vite, TypeScript, Tailwind CSS
- **Backend:** Python, FastAPI
- **AI Layer:** LLM-based structured workflow planning and tool calling, secondary-provider fallback for temporary errors, and built-in local deterministic mode when `OPENAI_API_KEY` is not configured
- **Tool Execution:** Modular tool registry with mock CRM (`crm_lookup`), document search (`doc_search`), and task creation (`task_creator`) tools
- **Persistence:** SQLite for workflow runs, step attempts, LLM request telemetry, execution events, and created tasks
- **Validation:** Pydantic for structured requests, plans, tool arguments, and execution results

```text
├── .env.example
├── README.md
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py              # FastAPI REST + SSE endpoints
│   │   ├── config.py            # Environment settings
│   │   ├── db.py                # SQLite persistence layer
│   │   ├── schemas.py           # Pydantic v2 models
│   │   ├── orchestrator.py      # Workflow engine, retries & approval gates
│   │   ├── llm/                 # Structured planning, tool calling & synthesis
│   │   ├── tools/               # Modular CRM, Document Search & Task Creator tools
│   │   └── data/                # Mock CRM accounts, tickets & internal playbooks
│   └── tests/                   # Pytest unit & integration tests
└── frontend/
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── App.tsx
        ├── api/client.ts
        ├── types/agentops.ts
        └── components/          # Dashboard, Plan Approval, Timeline, Trace Modal, Run History & Tools
```

---

## Quickstart

### 1. Configure Environment
```bash
cp .env.example .env
```
Leave `OPENAI_API_KEY` empty to run immediately in the built-in local deterministic mode, or provide an OpenAI-compatible API key for live LLM structured planning and tool calling. Optionally configure `SECONDARY_LLM_API_KEY`, `SECONDARY_LLM_BASE_URL`, and `SECONDARY_LLM_MODEL` in `.env`; `SECONDARY_LLM_PROVIDER` sets the display name and `LLM_TIMEOUT_SECONDS` sets the request timeout.

When the primary provider times out or returns a temporary connection, rate-limit, or server error, Axiom attempts the configured secondary provider. Other provider errors continue to use the built-in local deterministic fallback. Each request's provider, model, status, latency, and secondary-fallback usage is recorded in its execution trace.

### 2. Run Backend (FastAPI)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 3. Run Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### 4. Run Tests
```bash
cd backend
python3 -m pytest -v tests
```

---

## Why Axiom?

AI agents are evolving from conversational assistants into systems that perform actions.

Axiom explores the infrastructure needed to make that transition safer and more dependable by bringing execution visibility, structured workflows, controlled tool access, and human oversight into a single platform.

It is a practical exploration of **AI agent orchestration, execution monitoring, and reliability engineering.**

---

## Current Scope

Axiom is a prototype designed to demonstrate the core execution and observability lifecycle using mock business tools.

It focuses on workflow planning, execution transparency, failure handling, approval boundaries, and persistent run history rather than production integrations or large-scale infrastructure.

---

## Vision

Build toward a world where AI agents can perform complex tasks while every execution remains transparent, inspectable, and under human control.

**Axiom — Trust the execution, not just the output.**
