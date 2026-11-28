# Brain Rot Insights

Three Streamlit pages share one mart selector. The interface uses the five implemented Gold views described in `docs/AGE_COHORT_INTEGRATION_CATALOG.md`; it does not embed mockup figures. The untracked `local/cluster_runs.json` is optional and must contain aggregate outputs only.

## Run

```powershell
python -m pip install -r frontend/requirements.txt
cd frontend
python -m streamlit run app.py
```

Run from `frontend/` so Streamlit loads `.streamlit/config.toml` and uses the intended light theme. Restart an already running app after changing the theme.

Copy `.env.example` to `.env` inside `frontend/`, then set `BRAIN_ROT_SQL_SERVER` to the exact **Server name** used in SSMS. The app loads this local file automatically; `.env` is ignored by Git. PowerShell environment variables take precedence over its values. Keep `BRAIN_ROT_GOLD_VALIDATED=0` until the Gold validation scripts have passed on that same server. Restart the app after editing `.env`.

Without SQL Server or a validated run artifact, all pages remain usable and state explicitly what is missing. Ask the Analysis can still answer mart-level questions when no validated cluster run exists. Report generation requires a configured local Ollama model; a connection or timeout error produces no report.

## Local LLM

Run `ollama list` to confirm the installed model, then set `BRAIN_ROT_LLM_URL=http://127.0.0.1:11434` and `BRAIN_ROT_LLM_MODEL=<exact name>` in ignored `frontend/.env`. Start the local Ollama service before using Generate Report. Only HTTP loopback URLs are accepted; the app does not connect to cloud LLMs. The request contains the selected mart's reviewed definitions, live Gold group counts and means when available, and optional numeric aggregate metrics, sizes, and profiles from a validated local cluster run. These separate descriptive group summaries do not establish an individual-level association between two measures. It excludes individual records, IDs, raw CSVs, credentials, and free-form artifact text. The report records the source view, run, and cluster scope. Model answers still require human review before publication.

## Enable Gold aggregates

Run the source-specific Gold validators and `sql/gold/flash_eurobarometer_579/006_validate_age_integration.sql` and `007_validate_four_business_marts.sql` against the target instance. Record their outcome outside Git, then set `BRAIN_ROT_GOLD_VALIDATED=1` for that same environment. Configure `BRAIN_ROT_SQL_SERVER` and optionally `BRAIN_ROT_ODBC_DRIVER` (default `ODBC Driver 18 for SQL Server`). The default `BRAIN_ROT_SQL_AUTH=trusted` uses Windows authentication; for a dedicated read-only login use `BRAIN_ROT_SQL_AUTH=password`, `BRAIN_ROT_SQL_USER`, and `BRAIN_ROT_SQL_PASSWORD` in the environment. Grant only `SELECT` on the approved Gold views. The service runs allowlisted `COUNT`, `AVG`, and distinct-country queries. It never retrieves individual records or stores secrets. The validation flag is an operator attestation, not automated proof of the database state.

SQL connections use encryption and certificate verification by default. If this local development SQL Server uses a self-signed certificate and SSMS only connects with **Trust server certificate** checked, you may explicitly set `BRAIN_ROT_SQL_TRUST_SERVER_CERTIFICATE=1` in ignored `frontend/.env`. This skips server identity verification for that connection; prefer a trusted certificate for a shared or remote server. A successful SSMS connection does not by itself establish that all five Gold views passed validation.

Charts show unweighted descriptive means and sample coverage, not published study results. For FL579, suitable country or EU weighting needs a reviewed analysis before interpretation. The experiment mart is already an aggregate view, so its chart row count is group-by-task rows, not participants. Some source-specific chart groupings have a single age or limited categories; these are intentionally honest rather than synthetic distributions.

The youth overview also shows an unweighted Q3b school-day duration × Q7 response table, with separate rows for don't know, inapplicable, missing, and unrecognized answers. The table follows the selected country. It is a descriptive comparison, not an adjusted or survey-weighted association estimate.

## Optional clustering artifact

Cluster Explorer reads aggregate reports already produced under `backend/src/model/` and displays a mean-profile map, cluster-size chart, descriptive labels, a measure glossary, and cards for all five marts. These are aggregate means, not respondent-level scatter points. FL579 youth and parent runs are **exploratory** because their current report has no untouched held-out test result. The UKHLS Wave 15 run is **validated** after its train/test and validation summaries reconcile. The Nature runs follow the decision in their resolved Phase 4 reports: an accepted small-sample run is labeled **exploratory**, while a rejected run is shown for research inspection only. Unresolved Git conflict markers make those reports unavailable until the merge is resolved. Ask the Analysis offers cluster-specific questions only for validated runs. No individual-level CSV or joblib file is loaded by the frontend.

Create `frontend/local/cluster_runs.json` after a run is trained and validated. Only aggregate metadata and profiles belong here; this path is ignored by Git. The loader accepts only matching `mart_key`, exact `source_view`, `validation_status: "validated"`, and nonempty `run_id`, `validation_reference`, `features`, `preprocessing`, `metrics`, and `clusters` (each with `id`, `size`, `profile`). Example structure, with no invented values:

```json
{"runs": [{"mart_key": "memory", "source_view": "gold.v_nature_mendeley_memory_task_mart", "validation_status": "validated", "run_id": "<recorded run>", "validation_reference": "<validation report>", "features": ["<verified feature>"], "preprocessing": "<recorded steps>", "metrics": {"<metric>": "<evaluated value>"}, "clusters": [{"id": "<id>", "size": "<aggregate count>", "profile": {"<feature>": "<aggregate>"}}]}]}
```

The artifact format is an integration point, not a claim that any run has passed validation. Avoid individual embeddings, points, respondent IDs, raw data, credentials, and free-form LLM context in this file.

## Design system

Ink `#102A43`, paper `#F5F8FA`, panel `#FFFFFF`, line `#CFDEE7`, measured-value teal `#087F8C`, caution amber `#A85A00`. Segoe UI/Inter with a readable 16px body and restrained display scale. The source question is the visual anchor; navigation, provenance, limits, and chart controls follow in reading order. Streamlit native controls provide keyboard and touch interactions. The mockup is visual direction only.
