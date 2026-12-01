# Final Gold mart EDA

Run this after the six required Gold views exist in `[main-db]`. The script reads the final integrated view and the five original marts, then writes only aggregate tables, charts, and a Markdown report. It does not save individual survey records.

```powershell
python -m pip install -r backend/src/eda/requirements.txt
python backend/src/eda/run_eda.py
```

Set `BRAIN_ROT_SQL_SERVER` to the exact working SSMS server name. The script also reads the local ignored `frontend/.env` for `BRAIN_ROT_SQL_AUTH`, `BRAIN_ROT_SQL_USER`, `BRAIN_ROT_SQL_PASSWORD`, `BRAIN_ROT_ODBC_DRIVER`, and `BRAIN_ROT_SQL_TRUST_SERVER_CERTIFICATE`. It never starts SQL Server or alters the database.

The generated report is `backend/src/eda/output/eda_report.md`. It distinguishes final-view rows from source respondents; it cannot count people shared across independent studies because there is no shared person ID. The age/hour scatter is descriptive and does not select K for a future clustering model.

For an offline presentation backup, open `backend/src/eda/final_mart_backup_eda.ipynb`. It reads `C:\Users\moham_f78sqay\Desktop\converted\final-mart.csv` by default, recognizes the current headerless 30-column export, and does not write individual rows. Set `BRAIN_ROT_FINAL_MART_CSV` to use a newer full export. The inspected local file has 1000 rows; notebook counts describe only that export and cannot recover source-wide participant counts or cross-study identity overlap.
