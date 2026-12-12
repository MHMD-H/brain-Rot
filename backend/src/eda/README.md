# Final Gold mart EDA

## Current V2 offline analysis

```powershell
python backend/src/eda/final_mart_v2_eda.py --input "C:\Users\moham_f78sqay\Desktop\converted\final-mart-V2.csv"
```

The 62-column V2 report is written to `output/final_v2/report.html` and `report.md`.
It separates all, fully matched, and incomplete-linkage populations; scenario and
distinct-youth distributions; missingness; all seven added activity/screen fields;
repetition by country/age/Q7/linkage; and four-bit linkage patterns. Grouped youth
means use distinct CRT groups and group/task units, not arbitrary first scenarios.
The notebook below is a presentation entry point for the same implementation.
No imputer or scaler is fitted for training by EDA. All exports here are aggregates.

## Historical live-SQL source exploration

Run this after the six required Gold views exist in `[main-db]`. The script reads the final integrated view and the five original marts, then writes only aggregate tables, charts, and a Markdown report. It does not save individual survey records.

```powershell
python -m pip install -r backend/src/eda/requirements.txt
python backend/src/eda/run_eda.py
```

Set `BRAIN_ROT_SQL_SERVER` to the exact working SSMS server name. The script also reads the local ignored `frontend/.env` for `BRAIN_ROT_SQL_AUTH`, `BRAIN_ROT_SQL_USER`, `BRAIN_ROT_SQL_PASSWORD`, `BRAIN_ROT_ODBC_DRIVER`, and `BRAIN_ROT_SQL_TRUST_SERVER_CERTIFICATE`. It never starts SQL Server or alters the database.

The generated report is `backend/src/eda/output/eda_report.md`. It distinguishes final-view rows from source respondents; it cannot count people shared across independent studies because there is no shared person ID. The age/hour scatter is descriptive and does not establish a causal association.

For offline presentation, open `backend/src/eda/final_mart_backup_eda.ipynb`.
It now defaults to the 62-column V2 export; `BRAIN_ROT_FINAL_MART_CSV` may override
the input path. Export counts do not establish source-wide counts or shared people
between independent studies. Historical live-SQL outputs are not refreshed by V2 EDA.
