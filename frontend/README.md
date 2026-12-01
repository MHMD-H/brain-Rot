# Brain Rot Insights

Four Streamlit pages are available: Mart Overview, EDA Report, Youth Clusters, and Ask the Analysis. The EDA page displays aggregate results generated from the final integrated Gold mart and the five source marts. Youth Clusters reads an aggregate-only local model report.

## Run

```powershell
python -m pip install -r frontend/requirements.txt
cd frontend
python -m streamlit run app.py
```

Run from `frontend/` so Streamlit loads `.streamlit/config.toml` and uses the intended light theme. Restart an already running app after changing the theme.

Copy `.env.example` to `.env` inside `frontend/`, then set `BRAIN_ROT_SQL_SERVER` to the exact **Server name** used in SSMS. The app loads this local file automatically; `.env` is ignored by Git. PowerShell environment variables take precedence over its values. Keep `BRAIN_ROT_GOLD_VALIDATED=0` until the Gold validation scripts have passed on that same server. Restart the app after editing `.env`.

Without SQL Server, the app states which live data are missing. The EDA page also explains when its report has not been generated. Youth Clusters can display local aggregate summaries without a live SQL connection. Run `python backend/src/model/youth_clustering/train_simple.py` for the default all-youth view, `python backend/src/model/youth_clustering/comparisons/train_matched.py --unique-youth` for linked youths with one row each, `python backend/src/model/youth_clustering/comparisons/train_matched.py` for matched scenarios, and `python backend/src/model/youth_clustering/comparisons/train_all_columns_baseline.py` for the preserved original comparison. Choose the run on that page. Ask the Analysis can answer definition questions through a configured local Ollama model; connection or timeout errors produce no report.

## Local LLM

Run `ollama list` to confirm the installed model, then set `BRAIN_ROT_LLM_URL=http://127.0.0.1:11434` and `BRAIN_ROT_LLM_MODEL=<exact name>` in ignored `frontend/.env`. Start the local Ollama service before using Generate Report. Only HTTP loopback URLs are accepted. The request contains the selected mart's reviewed definitions and available live Gold aggregates. It excludes individual records, IDs, raw CSVs, and credentials. Model answers still require human review before publication.

## Enable Gold aggregates

Run the source-specific Gold validators and `sql/gold/flash_eurobarometer_579/006_validate_age_integration.sql` and `007_validate_four_business_marts.sql` against the target instance. Record their outcome outside Git, then set `BRAIN_ROT_GOLD_VALIDATED=1` for that same environment. Configure `BRAIN_ROT_SQL_SERVER` and optionally `BRAIN_ROT_ODBC_DRIVER` (default `ODBC Driver 18 for SQL Server`). The default `BRAIN_ROT_SQL_AUTH=trusted` uses Windows authentication; for a dedicated read-only login use `BRAIN_ROT_SQL_AUTH=password`, `BRAIN_ROT_SQL_USER`, and `BRAIN_ROT_SQL_PASSWORD` in the environment. Grant only `SELECT` on the approved Gold views. The service runs allowlisted `COUNT`, `AVG`, and distinct-country queries. It never retrieves individual records or stores secrets. The validation flag is an operator attestation, not automated proof of the database state.

SQL connections use encryption and certificate verification by default. If this local development SQL Server uses a self-signed certificate and SSMS only connects with **Trust server certificate** checked, you may explicitly set `BRAIN_ROT_SQL_TRUST_SERVER_CERTIFICATE=1` in ignored `frontend/.env`. This skips server identity verification for that connection; prefer a trusted certificate for a shared or remote server. A successful SSMS connection does not by itself establish that all five Gold views passed validation.

Charts show unweighted descriptive means and sample coverage, not published study results. For FL579, suitable country or EU weighting needs a reviewed analysis before interpretation. The experiment mart is already an aggregate view, so its chart row count is group-by-task rows, not participants. Some source-specific chart groupings have a single age or limited categories; these are intentionally honest rather than synthetic distributions.

The youth overview also shows an unweighted Q3b school-day duration × Q7 response table, with separate rows for don't know, inapplicable, missing, and unrecognized answers. The table follows the selected country. It is a descriptive comparison, not an adjusted or survey-weighted association estimate.

## EDA report

After creating the six required views in [main-db], install ackend/src/eda/requirements.txt and run python backend/src/eda/run_eda.py from the repository root. Refresh the EDA Report page to see the generated tables and figures. The report counts distinct source participants separately from repeated final-view rows. Cross-study participant overlap cannot be measured without a documented shared identifier.

## Design system

Ink `#102A43`, paper `#F5F8FA`, panel `#FFFFFF`, line `#CFDEE7`, measured-value teal `#087F8C`, caution amber `#A85A00`. Segoe UI/Inter with a readable 16px body and restrained display scale. The source question is the visual anchor; navigation, provenance, limits, and chart controls follow in reading order. Streamlit native controls provide keyboard and touch interactions. The mockup is visual direction only.
