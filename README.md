# Brain Rot Data Warehouse

This repository contains the SQL Server scripts and project documentation for the team data warehouse.

## Structure

```text
frontend/          Future frontend and its interface documentation
backend/src/apis/  Future backend API source code
sql/setup/         Shared database and schema setup scripts
sql/bronze/        Source ingestion scripts
sql/silver/        Cleaning and validation scripts
sql/gold/          Analysis-ready tables and views
data/              Local data files (ignored by Git)
docs/              Project proposal and course documentation
```

The empty directories contain `.gitkeep` files so Git can retain them. Do not commit credentials or restricted source data. Save SQL changes as `.sql` files and review them before applying them to the shared database.

## Initialize a local SQL Server database

Create an empty local database (for example, `BrainRot_DEV`) in SQL Server Management Studio (SSMS). Open `sql/setup/001_initialize_warehouse.sql` in a new query window, select that database from the database dropdown, and execute the entire script. The script uses the selected existing database; it does not create one. Do not run it against `master`.

The final verification queries should return three schemas (`bronze`, `silver`, `gold`), four metadata tables, and a row count of zero for each table on a fresh database. Run the script a second time to confirm that the same tables remain and their row counts are unchanged. Apply later numbered setup scripts in order.

# Professor deliverables

See [deliverables and current status](docs/PROFESSOR_DELIVERABLES.md) for the five-mart lineage, Gold measures, validation evidence, and EDA/ML status.

The [professor evidence bundle](docs/professor/README.md) groups the Bronze, Silver, and Gold source documentation under `docs/`. The [Streamlit interface reference](frontend/docs/README.md) keeps page content and model/report rules with the frontend.
