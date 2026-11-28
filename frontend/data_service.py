"""Read-only, allowlisted aggregate queries. No individual rows leave SQL Server."""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

from catalog import MARTS

load_dotenv(Path(__file__).with_name(".env"), override=False)


class DataUnavailable(Exception):
    pass


def _connect(database):
    if os.getenv("BRAIN_ROT_GOLD_VALIDATED") != "1":
        raise DataUnavailable("Gold validation has not been confirmed. Run the warehouse validation scripts, then set BRAIN_ROT_GOLD_VALIDATED=1 for this environment.")
    try:
        import pyodbc
    except ImportError as exc:
        raise DataUnavailable("Install pyodbc to enable read-only SQL Server aggregates.") from exc
    server = os.getenv("BRAIN_ROT_SQL_SERVER")
    if not server:
        raise DataUnavailable("SQL Server is not configured. Set BRAIN_ROT_SQL_SERVER after Gold validation.")
    driver = os.getenv("BRAIN_ROT_ODBC_DRIVER", "ODBC Driver 18 for SQL Server")
    auth = os.getenv("BRAIN_ROT_SQL_AUTH", "trusted")
    parts = [f"DRIVER={{{driver}}}", f"SERVER={server}", f"DATABASE={database}", "Encrypt=yes", "TrustServerCertificate=no", "ApplicationIntent=ReadOnly"]
    if auth == "trusted":
        parts.append("Trusted_Connection=yes")
    elif auth == "password":
        user, password = os.getenv("BRAIN_ROT_SQL_USER"), os.getenv("BRAIN_ROT_SQL_PASSWORD")
        if not user or not password:
            raise DataUnavailable("SQL user and password are missing from the environment.")
        parts.extend([f"UID={user}", f"PWD={password}"])
    else:
        raise DataUnavailable("BRAIN_ROT_SQL_AUTH must be trusted or password.")
    try:
        return pyodbc.connect(";".join(parts), timeout=5, autocommit=True)
    except pyodbc.Error as exc:
        raise DataUnavailable("The read-only SQL Server connection failed. Check the server, driver, permissions, and validation status.") from exc


def aggregates(mart_key, chart_label, country=None):
    mart = MARTS[mart_key]
    group, measure, label = mart.charts[chart_label]
    # Every SQL identifier comes from the reviewed catalog above; user values are parameters.
    where = ""
    params = []
    if country:
        if mart_key not in ("youth", "parent"):
            raise DataUnavailable("Country filtering is only available for FL579 marts.")
        where = " WHERE iso_country_code = ?"
        params.append(country)
    sql = (f"SELECT {group} AS category, COUNT_BIG(*) AS row_count, "
           f"COUNT({measure}) AS measured_count, AVG(CAST({measure} AS FLOAT)) AS measure_mean "
           f"FROM {mart.view}{where} GROUP BY {group} ORDER BY {group}")
    try:
        with _connect(mart.database) as connection:
            cursor = connection.cursor()
            cursor.execute(sql, *params)
            rows = [{"category": str(r[0]), "row_count": int(r[1]), "measured_count": int(r[2]),
                     "mean": float(r[3]) if r[3] is not None else None} for r in cursor.fetchall()]
        return rows, label
    except DataUnavailable:
        raise
    except Exception as exc:
        raise DataUnavailable("Aggregate query failed. Confirm the selected Gold view exists and the account has SELECT permission.") from exc


def countries(mart_key):
    mart = MARTS[mart_key]
    if mart_key not in ("youth", "parent"):
        return []
    try:
        with _connect(mart.database) as connection:
            rows = connection.cursor().execute(f"SELECT DISTINCT iso_country_code FROM {mart.view} WHERE iso_country_code IS NOT NULL ORDER BY iso_country_code").fetchall()
        return [str(row[0]) for row in rows]
    except DataUnavailable:
        raise
    except Exception as exc:
        raise DataUnavailable("Country options could not be loaded from Gold.") from exc


def model_runs(mart_key):
    """Optional reviewed aggregate artifact. File is local and ignored by Git."""
    path = Path(__file__).parent / "local" / "cluster_runs.json"
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        runs = payload.get("runs", [])
        result = []
        for run in runs:
            if run.get("mart_key") != mart_key or run.get("validation_status") != "validated":
                continue
            required = ("run_id", "source_view", "features", "preprocessing", "metrics", "clusters", "validation_reference")
            if not all(run.get(name) for name in required) or run["source_view"] != MARTS[mart_key].view:
                continue
            if not all("id" in c and "size" in c and "profile" in c for c in run["clusters"]):
                continue
            result.append(run)
        return result
    except (ValueError, TypeError, OSError) as exc:
        raise DataUnavailable("The local model artifact is invalid. Check its JSON structure and validation metadata.") from exc
