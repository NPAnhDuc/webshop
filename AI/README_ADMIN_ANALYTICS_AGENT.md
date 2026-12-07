# Admin analytics LangGraph prototype

Uses the existing deterministic sales tools in `shopbot/admin_sales_tools.py`:
`get_schema`, `profile_data`, `clean_data` (preview only), `query_sales`,
`monthly_sales`, `kpi_summary`, `top_bottom`, `inventory_status`, and `plot_chart`.
The model chooses among fixed tool schemas; it never receives SQL execution or
arbitrary code access. Tool outputs are capped at 2,000 characters.

## Install

From `AI/`:

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
pip install -r requirements.txt
```

Start Ollama and ensure the model exists:

```powershell
ollama pull qwen3:4b
ollama serve
```

## Run evaluation

```powershell
$env:PYTHONPATH='.'
python evaluation/admin_analytics_agent_v1/eval_agent.py --report outputs/admin-agent/eval.json
```

The script reports tool selection accuracy, required-argument accuracy,
per-question latency, and failures grouped as no tool call, wrong tool,
wrong parameters, tool error, or runtime error. It uses the synthetic
`scenario_v1` database. Do not treat this development bank as a held-out
quality benchmark.

The graph has explicit `router`, `executor`, and `summarizer` nodes with a
thread-scoped `MemorySaver`. Future planner, strategy-document retrieval, and
approval nodes can be added between routing, tool execution, and summarizing.

The model sees the current turn in full but only the last two earlier turns, each
as its question and final answer (cut at 600 characters). Earlier tool calls and
results stay in the thread state, not in the prompt: with them, three questions
in one session overflowed the 8192-token window and the router returned empty
JSON. Follow-ups and period inheritance read `previous_calls`, not the prompt. If
the router's reply cannot be parsed, it is asked once more with the question
alone, then defaults to `analysis`; the keyword rules still correct the group.

## Existing tool contract notes

- `clean_data(strategy="preview")` reports candidates only. It does not import,
  normalize, delete, impute, or write data.
- `inventory_status` returns the lowest-quantity rows up to `limit`; days of
  inventory is based on trailing 30-day net units. It is not a reorder plan.
- `kpi_summary` compares equal-length date windows; year-ago dates are shifted
  by one calendar year. These comparisons do not adjust for seasonality.
- `monthly_sales` counts orders by order date while ledger amounts follow
  ledger dates, so returns and sales can fall in different reporting months.
- `query_sales` (and `plot_chart`, which calls it) raises an error naming the valid
  values when `category` or `channel` is not in the database, instead of
  returning zero rows (since 2026-12-05, after round 5 of the locked bank). A
  question naming exactly one category is filtered to it, unless the call groups
  by category without a filter (share-of-total questions keep every category).
- `plot_chart` currently supports line/bar only and filters by category. It
  does not accept a channel filter or return chart data to the LLM.
- `profile_data` reports numeric ranges but does not classify statistical
  outliers. These definitions should be reviewed before business use.

## Serving it from the API (since 2026-12-03)

`/api/chat/admin` answers with this agent when the API runs with `ADMIN_ENGINE=agent`
(model: `ADMIN_AGENT_MODEL`, else `OLLAMA_MODEL`; server: `OLLAMA_BASE_URL`). Without the
variable, or whenever the agent fails (Ollama down, agent error), the older engine answers and
`analysis.agentFallback` names the error type. `/health` shows `adminEngine`.

Since 2026-12-04 `start-api.ps1` sets `ADMIN_ENGINE=agent` by default; `-LegacyAdmin` starts the
older engine instead (`-AdminAgent` is still accepted). This followed the admin held-out round 3:
55/60 cases, every case carried from earlier rounds passing, refusals and missing data 60/60
handled as asked; the 5 failures were all among the 10 new hard cases.

- `shopbot/admin_agent_service.py` builds the graph once. Each admin `sessionId` is its own
  LangGraph thread (`admin:<sessionId>`), dropped after `AI_SESSION_TTL`; a request without
  `sessionId` uses a one-off thread that is deleted after the turn.
- The response adds `chartSpec` (the `ChartSpec` type in `backend/src/types`) for a successful
  `plot_chart` or multi-row `query_sales` call. Its rows are recomputed by `query_sales` from the
  arguments the agent used, not taken from model text. The backend already forwards `chartSpec`;
  the admin page does not draw it yet.
- `shopbot/admin_answer_check.py` looks for figures in the answer that no tool returned. Any it
  finds are listed in `analysis.untraced_numbers` and named in a warning line under the answer.

## Mining tools (group `mining`)

- `basket_rules(level=category|sku, start?, end?)`: Apriori on retained order baskets
  (`sales_mining.py`), top rules with support, confidence and lift. With the shipped thresholds
  scenario_v1 gives 7 category rules and 0 SKU rules; thresholds are never relaxed silently.
- `customer_segments(start?, end?)`: RFM + K-Means cluster profiles (counts and medians only,
  no customer ids). scenario_v1: 787 customers, K=6, silhouette 0.387.

Omitted dates mean the whole data range. Questions with basket or segment wording are routed
to `mining` without a model call. Both tools state that lift is association, not cause, and
that the data is synthetic.

## Missing data

Every period tool checks the ledger date range (scenario_v1: 2025-10-01..2026-09-30). A period
entirely outside it returns `status: no_data_in_period` with the available range instead of
zeros; a partly covered period carries `coverage_note`. A month named without a year ("tháng 9")
resolves to the latest such month with data, and the answer is told which period was used.

## End-to-end answer evaluation

```powershell
$env:PYTHONPATH='.'
python evaluation/admin_analytics_agent_v1/eval_answers.py --report ../outputs/admin-agent/answers.json
```

Runs `questions_v2.json` + `questions_mining.json` and scores tool choice, traced figures,
missing-data handling and latency p50/p95, keeping every answer for reading. These are
development banks on synthetic data; suggestion usefulness is not scored automatically.
