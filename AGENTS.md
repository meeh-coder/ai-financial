# AGENTS.md

## Cursor Cloud specific instructions

### What this repo is
`ai-financial` is a **Dify workflow module** (config + docs + helper scripts) for a
gold/forex (XAU/USD) trading analysis assistant. It is **not** a standalone runnable
web/app service. The runtime engine (Dify: `api`/`worker`/`sandbox` + Postgres/Redis +
a Vision-capable LLM) is an **external, self-hosted deployment that is NOT vendored in
this repo** (no `docker-compose.yml`, no Dify DSL export). See `README.md`, `dify/SETUP.md`,
and `dify/BACKEND_INTEGRATION.md`.

### Locally runnable pieces (no external Dify needed)
- `dify/api-examples/run_workflow.py` / `dify_client.py` — Python API client. Only
  third-party dep is `requests` (already installed by the update script). Build/inspect a
  real workflow request from the sample data without any server:
  `cd dify/api-examples && python3 run_workflow.py --dry-run --charts a.png b.png c.png d.png`
  (`--charts` requires exactly 4 paths; files need not exist for `--dry-run`).
- `dify/code-nodes/*.py` — the **core analysis business logic** (validate/indicators →
  confluence score → risk gate → merge decision). These are stdlib-only and are meant to
  run *inside* Dify Code nodes: each file ends with `result = main(<vars>)` referencing
  Dify-injected variables, so they are NOT directly `python3`-runnable and NOT importable
  as modules (the trailing call raises `NameError`). To exercise them locally, `exec()`
  each file's source in a namespace that predefines the input vars, then read `result`.
- `dify/api-examples/run_pipeline_demo.py` — runnable end-to-end demo that chains all 4
  code nodes on the sample data (validate → confluence → risk gate → merged
  `decision_json`), using built-in mock LLM outputs for the Vision/numeric/final steps so
  it works without any Dify/LLM: `cd dify/api-examples && python3 run_pipeline_demo.py`.

### Testing / lint / build
- There is **no test suite, no linter config, and no build step** in this repo.
- "Running the app" locally = running the client script and/or the code-node logic against
  the sample data in `dify/api-examples/` (`sample_kline.json`, `sample_position.json`).
- Full end-to-end (real charts → Vision LLM → decision) requires standing up an external
  Dify stack + a Vision LLM API key and building the workflow by hand per `dify/SETUP.md`;
  that is out of scope for local dev here.

### Gotchas
- The sample K-line data has 30 bars per timeframe. `01_validate_and_preprocess.py` needs
  50 bars to compute EMA50, so `trend` reads `unknown` (and `major_bias` `mixed`) on the
  sample data. This is expected, not a bug.
- Requires Python 3.10+ (the scripts use `X | None` / `list[str]` syntax).
