# Brain Rot Data Warehouse

This repository contains the SQL Server scripts and project documentation for the team data warehouse.

## Structure

```text
frontend/          Streamlit mart, EDA, and local LLM interface
backend/src/apis/  Future backend API source code
backend/src/eda/  Reproducible final-mart EDA report generator
backend/src/preprocessing/  Exploratory final-mart feature preparation
backend/src/model/youth_clustering/  FL579 youth K-Means training and evaluation
sql/setup/         Shared database and schema setup scripts
sql/bronze/        Source ingestion scripts
sql/silver/        Cleaning and validation scripts
sql/gold/          Analysis-ready tables and views
data/              Local data files (ignored by Git)
docs/              Project proposal and course documentation
```

The empty directories contain `.gitkeep` files so Git can retain them. Do not commit credentials or restricted source data. Save SQL changes as `.sql` files and review them before applying them to the shared database.

## Initialize a local SQL Server database

Create the intended development database named `main-db` in SQL Server Management Studio (SSMS). The scripts explicitly use `[main-db]`; selecting another database in SSMS does not override their `USE` statements. Review the [execution runbook](sql/docs/RUNBOOK.md) before running setup or destructive full-refresh scripts. Use the incremental view-only workflow for an existing warehouse.

The SQL final mart has **62 columns**: the original 55 plus seven activity and screen-pattern fields. Smartphone-derived additions and the temporary Python enrichment were withdrawn. Preprocessing, loaders, model contracts and notebooks are unchanged; the user will run SQL and extract the final mart. Live deployment is pending.

# Professor deliverables

See [deliverables and current status](sql/docs/DELIVERABLES.md) for the five-mart lineage, Gold measures, validation evidence, and EDA status. Generate the new EDA report from the six Gold views using [backend/src/eda/README.md](backend/src/eda/README.md). The earlier source-specific clustering artifacts have been retired.

The [canonical warehouse documentation](docs/WAREHOUSE_INDEX.md) replaces the old overlapping source narratives and professor bundle. It contains one uniform Bronze/Silver/Gold/Lineage set for each of the five datasets, all-field catalogs, semantic definitions, integration rules, validation status and run instructions. Old generated centralized docs and archives have been removed; source documentation now lives beside each dataset in each SQL layer. The [Streamlit interface reference](frontend/docs/README.md) covers app-specific behavior.
