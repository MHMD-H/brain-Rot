# Brain Rot Insights

The Streamlit app provides Mart Overview, interactive V1 EDA, three V1 clustering views, six binary Q7 model evaluations and hypothetical inference, and a local LLM research note. The current V1 report is [docs/FINAL_ANALYSIS.md](../docs/FINAL_ANALYSIS.md). Historical UI is in `legacy_experiments/`.

```powershell
python -m pip install -r frontend/requirements.txt
python -m streamlit run frontend/app.py
```

From the repository root, first run the three commands in [the model README](../backend/src/model/final_mart_prediction/README.md) to create ignored local `.joblib` models and JSON audits. The EDA and model pages read `C:\Users\moham_f78sqay\Desktop\converted\final-mart-V1.csv`. Model metrics and cluster profiles remain available from local audits when the CSV is absent; scenario input defaults and interactive EDA need the CSV.

Configure `frontend/.env` from `.env.example`: `BRAIN_ROT_LLM_URL=http://127.0.0.1:11434` and `BRAIN_ROT_LLM_MODEL=<installed ollama model>`. The local LLM receives mart definitions, aggregate V1 scores and, on request, a hypothetical prediction. It receives no individual rows or respondent IDs and does not produce predictions itself. The local service must be running to answer; the ML pages still work without it.

Optional live Gold summary charts use `BRAIN_ROT_SQL_SERVER` and a read-only SQL Server connection; set `BRAIN_ROT_GOLD_VALIDATED=1` only after running the Gold validators on the same instance. Current V1 CSV analysis and historical SQL Gold charts are labeled separately. See [SQL contracts](../docs/WAREHOUSE_INDEX.md).
