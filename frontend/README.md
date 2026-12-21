# Brain Rot Insights — current V2 interface

Four pages: source-aware Mart Overview, interactive V2 EDA, Ask the Analysis,
and V2 Machine Learning. Current classification evidence comes only from
`backend/src/model/final_mart_prediction/testing_evaluation/v2_run/`.

Run from the repository root in PowerShell:

```powershell
.\frontend\run.ps1
```

The launcher starts the existing Ollama installation when needed and opens a
loopback-only Streamlit service on the first available port starting at 8501.
It prints the exact URL. Pass `-Port 8502` or `-Python <python.exe>` if needed.
It does not download models, install packages, or recreate training artifacts.
Direct launch is also supported:

```powershell
python -m streamlit run frontend/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501
```

## Current files and semantics

- `current_run.py` validates the V2 audit/source fingerprint and supplies compact
  aggregate classification evidence for the pages and LLM.
- The EDA page reads the complete 62-column export from the audit path: 23,553
  scenarios / 10,047 youths. Filters show source coverage, country, age and either
  respondent or scenario denominators. Neutral and missing Q7 remain visible.
- The Machine Learning page shows 27 evaluations: three all-youth representations,
  three feature sets (3/35/42 columns), and three algorithms. CV selects candidates;
  maximum test accuracy is not the selection rule. All use the same 1,317 test youths.
- Hypothetical inputs use defaults from prepared **training** rows. The seven
  additions are exposed for expanded/integrated models. Weekend difference is
  calculated from its two total-screen inputs. Saved fitted pipelines are used
  directly; frontend interactions never fit preprocessing or retrain models.
- `docs/FINAL_ANALYSIS_V2.md` and the generated `backend/src/eda/output/final_v2/`
  report supply downloadable current tables and figures. Obsolete model artifacts have been removed.

## Local LLM and optional SQL

Use `frontend/.env` with `BRAIN_ROT_LLM_URL=http://127.0.0.1:11434` and the installed
`BRAIN_ROT_LLM_MODEL` (currently `qwen3:4b`). The client sends reviewed definitions,
compact aggregate V2 scores, CV-selected model records and explicitly hypothetical
inputs/probabilities. It sends no source rows, respondent IDs or credentials.
The JSON response must distinguish the answer, its evidence and missing evidence.
The local model explains classifier outputs; it does not produce or change them.
Connection/model failure produces an explicit message, never a fabricated answer.

Mart Overview can read approved live Gold summaries using the documented SQL
environment configuration. Offline EDA, comparisons and inference work without SQL.
Do not mark `BRAIN_ROT_GOLD_VALIDATED=1` without validating that database instance.

Verification: four-page AppTest coverage, integrated inference for every
representation, arithmetic for the weekend difference, and a private-row-free
V2 evidence contract. Live Ollama connectivity is a separate runtime check.

The delivery-evidence expander on EDA and Machine Learning provides PNG/CSV/report
and executed-notebook downloads. Highest observed positive recall is shown beside
the main counts for the selected representation; the comparison table omits the
negative-recall column, while full per-class artifacts retain it.

ROC-AUC is visible in the comparison table, chart selector, CV-selected headline
and aggregate LLM evidence. It uses a 0-1 scale with negative perceived impact as
the event; CV accuracy remains the model-selection criterion.
