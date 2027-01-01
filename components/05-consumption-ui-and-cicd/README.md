# Component 05: Consumption UI, Agent Runtime & CI/CD

[← Back to Main Repository](../../README.md) · [Architecture Overview](../../docs/architecture.md) · [System LLD](../../docs/lld.md)

---

## What / Why / How

* **What:** The user-facing consumption layer and automated verification pipeline for `semantic-layer-05`:
  * **Gradio 6.0 Web UI ([`app.py`](../../app.py)):** Launches on `0.0.0.0:8080` with a Control Plane sidebar (active serving mart, audit sink, approved metrics from `mcp_server.list_approved_metrics()`, allowed dimensions, and 3 clickable demo prompts including a guardrail rejection test) and a live chat window.
  * **Gemini Agent Runtime ([`test_agent.py`](../../test_agent.py)):** Uses `gemini-3.5-flash-lite` via `google-genai` with Automatic Function Calling (`temperature=0`), binding only `mcp_server.list_approved_metrics` and `mcp_server.query_governed_metric`.
  * **Contract Test Suite ([`tests/test_contracts.py`](../../tests/test_contracts.py)):** Validates YAML structure, exact 5 metrics and 4 allowed dimensions, absence of dangerous terms, and mocked guardrail enforcement before BigQuery is called.
  * **CI Workflow ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)):** Runs on every push and PR to `main` — validates all `*.yaml` files with PyYAML, runs `pytest -v` on Python 3.12, and compiles Dataform SQLX on **Node.js 24**.
* **Why:** Gives business users a clean, governed natural-language interface without exposing raw SQL or database credentials, while CI guarantees that contract drift, syntax errors, or broken SQLX dependencies never reach `main`.
* **How:** `app.py` routes chat messages to `run_demo(message)` in `test_agent.py`. Gemini invokes FastMCP tools through Automatic Function Calling (`chat.send_message()`). Any `ValueError` or `RuntimeError` (such as an unapproved metric or missing `GEMINI_API_KEY`) is caught safely and rendered in the chat UI without crashing the app.

### Inputs & Outputs

| Direction | Artifact / Source | Role |
| :--- | :--- | :--- |
| **Inputs (User)** | Gradio chat textbox / demo buttons (`app.py`) or CLI (`test_agent.py`) | Natural-language KPI questions or guardrail tests. |
| **Inputs (Secrets)** | `GEMINI_API_KEY` environment variable | Authenticates `genai.Client(api_key=api_key)`. Never hardcoded or committed. |
| **Inputs (Tools)** | `mcp_server.list_approved_metrics`, `mcp_server.query_governed_metric` | The only callable tools registered with Gemini Automatic Function Calling. |
| **Outputs (UI / CLI)** | Governed markdown responses or safe rejection messages | Displays verified metrics or explains why a request was blocked. |
| **Outputs (CI)** | GitHub Actions checks (`.github/workflows/ci.yml`) | Pass/fail gate covering PyYAML, `pytest -v`, and `dataform compile` (Node.js 24). |

---

## High-Level Design (HLD)

### Consumption & CI/CD Flow

```mermaid
flowchart LR
    USER["Business User / Analyst"]

    subgraph UI["Consumption Layer"]
        GRADIO["app.py (Gradio 6.0)<br/>0.0.0.0:8080<br/>Control Plane Sidebar + Chat"]
        AGENT["test_agent.py<br/>gemini-3.5-flash-lite<br/>AFC (temperature=0)"]
    end

    subgraph MCP["FastMCP Control Plane"]
        TOOLS["list_approved_metrics<br/>query_governed_metric"]
    end

    subgraph CICD["GitHub Actions (.github/workflows/ci.yml)"]
        PY["Python 3.12<br/>PyYAML + pytest -v<br/>(tests/test_contracts.py)"]
        NODE["Node.js 24<br/>@dataform/cli@3.4.0 compile"]
    end

    USER <-->|"Prompt / Response"| GRADIO
    GRADIO -->|"run_demo(message)"| AGENT
    AGENT <-->|"AFC Tool Calls"| TOOLS
    PY -.->|"Gates merges to main"| MCP
    NODE -.->|"Validates SQLX DAG"| MCP
```

---

## Low-Level Design (LLD)

### 1. Gradio 6.0 UI (`app.py`)
* **Theme:** `gr.themes.Default` with `primary_hue="blue"`, `secondary_hue="slate"`, `neutral_hue="slate"`, and `Roboto` font.
* **Server:** `demo.launch(server_name="0.0.0.0", server_port=8080, theme=light_theme)`.
* **Functions:**
  * `chat_respond(message, history)` — ignores blank messages, appends user/assistant turns, calls `run_demo(message)`, and catches any exception into a safe markdown message (`Request blocked or failed safely: ... No raw SQL was executed against BigQuery.`).
  * `load_metrics_markdown()` — dynamically reads `mcp_server.list_approved_metrics()` for the sidebar, falling back to the static list of 5 approved metrics if unavailable.
* **Built-in Demo Prompts:**
  1. `"Compare gross revenue, gross margin percentage, and return rate across product categories and brands."`
  2. `"Compare total orders and total gross margin by country."`
  3. `"Query the metric discount_leakage grouped by warehouse_id."` *(guardrail rejection test)*

### 2. Gemini Agent Runtime (`test_agent.py`)
* **Model:** `gemini-3.5-flash-lite`
* **Temperature:** `0` (deterministic tool selection)
* **System instruction:** Requires calling `list_approved_metrics` first, then `query_governed_metric`; prohibits raw SQL or guessed numbers.
* **Registered AFC tools:** `[mcp_server.list_approved_metrics, mcp_server.query_governed_metric]`
* **Auth guard:** Raises `RuntimeError("GEMINI_API_KEY is not set in the environment.")` if missing.

### 3. CI/CD Pipeline (`.github/workflows/ci.yml`)

| Step | Runtime | Command / Action | Purpose |
| :--- | :--- | :--- | :--- |
| Checkout | — | `actions/checkout@v4` | Checks out the repository. |
| Python setup | Python `3.12` | `pip install -r requirements.txt pytest` | Installs app, BigQuery, FastMCP, Gemini, and test dependencies. |
| YAML validation | Python `3.12` | `yaml.safe_load(...)` across all `*.yaml` files | Blocks malformed YAML contracts before merge (skips `.venv` and `node_modules`). |
| Contract tests | Python `3.12` | `pytest -v` (uses `pytest.ini` `pythonpath = .`) | Runs [`tests/test_contracts.py`](../../tests/test_contracts.py) (7 checks including mocked `_get_bq_client`). |
| Node setup | Node.js `24` | `actions/setup-node@v4` | Prepares Dataform compilation environment. |
| SQLX compile | Node.js `24` | `npx --yes @dataform/cli@3.4.0 compile` (`working-directory: dataform`) | Verifies all Bronze/Silver/Gold SQLX references compile cleanly. |

*(Diagram auto-rendering runs separately in [`.github/workflows/render-diagrams.yml`](../../.github/workflows/render-diagrams.yml) on pushes to `main` touching `docs/diagrams/**`.)*

### 4. Error Handling Matrix

| Condition | Detection Point | User-Facing / CI Outcome |
| :--- | :--- | :--- |
| Missing `GEMINI_API_KEY` | `test_agent.py` (`run_demo`) | Raises `RuntimeError`; caught by `app.py` and displayed safely in chat. |
| Unapproved metric (`discount_leakage`) or dimension (`warehouse_id`) | `metric_tools.py` | Raises `ValueError` before BigQuery call; caught and explained in chat. |
| Empty chat submission | `app.py` (`chat_respond`) | Returns `("", history)` with no LLM or warehouse call. |
| Broken YAML or contract regression | `.github/workflows/ci.yml` | PyYAML / `pytest -v` fails CI and blocks PR merge. |
| Broken Dataform SQLX reference | `.github/workflows/ci.yml` | `@dataform/cli@3.4.0 compile` fails CI on Node.js 24. |

---

## Step-by-Step Build & Verification

### 1. Install Dependencies & Export API Key
```bash
pip install -r requirements.txt pytest
export GEMINI_API_KEY="your-api-key"
```

### 2. Run Contract Tests (Matches CI)
```bash
python3 -m pytest -v tests/test_contracts.py
```

### 3. Validate All YAML Files & Compile Dataform SQLX (Matches CI)
```bash
python3 -c "
import yaml
from pathlib import Path
for p in Path('.').rglob('*.yaml'):
    if '.venv' in p.parts or 'node_modules' in p.parts:
        continue
    yaml.safe_load(p.read_text(encoding='utf-8'))
    print('OK:', p)
"

npx --yes @dataform/cli@3.4.0 compile --project-dir=dataform
```

### 4. Run the CLI Agent Smoke Test
```bash
python3 test_agent.py
```

### 5. Launch the Gradio 6.0 Web UI
```bash
python3 app.py
```
Open `http://localhost:8080` (or the Cloud Shell Web Preview on port `8080`), test the two governed demo prompts, and click the third demo prompt (`discount_leakage` / `warehouse_id`) to confirm the guardrail blocks the query safely before hitting BigQuery.

---

**← Previous Stage:** [Component 04: FastMCP Control Plane](../04-fastmcp-control-plane/README.md) · **Back to Overview:** [Main Repository](../../README.md)
