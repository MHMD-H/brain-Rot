"""Read-only, allowlisted aggregate queries. No individual rows leave SQL Server."""

import json
import importlib
import os
from pathlib import Path

from dotenv import load_dotenv

from catalog import MARTS
import model_adapter


# Streamlit reruns retain imported modules; refresh this small adapter when the
# data-service module reloads after a source-code change.
source_runs = importlib.reload(model_adapter).source_runs

load_dotenv(Path(__file__).with_name(".env"), override=False)


class DataUnavailable(Exception):
    pass


def _connection_hint(exc):
    """Give an actionable diagnosis without displaying credentials or raw driver text."""
    message = str(exc).lower()
    if "certificate chain" in message or "certificate verify" in message or "ssl provider" in message:
        return ("SQL Server's certificate is not trusted. Configure a trusted server certificate, "
                "or for this local development instance explicitly set BRAIN_ROT_SQL_TRUST_SERVER_CERTIFICATE=1 in frontend/.env.")
    if "login failed" in message or "18456" in message:
        return "SQL Server rejected the login. Check the chosen Windows or SQL authentication and Gold-view permissions."
    if "cannot open database" in message or "4060" in message:
        return "The selected mart database is unavailable to this login. Check that it exists on this SQL Server instance."
    if "server is not found" in message or "network-related" in message or "login timeout" in message or "could not open a connection" in message:
        return "SQL Server could not be reached. Use the exact working SSMS Server name and check that the SQL Server service is running."
    return "The read-only SQL Server connection failed. Check the server, driver, permissions, and validation status."


def _connect(database):
    # Pick up newly added local options on Streamlit reruns; shell variables still win.
    load_dotenv(Path(__file__).with_name(".env"), override=False)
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
    trust_cert = os.getenv("BRAIN_ROT_SQL_TRUST_SERVER_CERTIFICATE", "0")
    if trust_cert not in ("0", "1"):
        raise DataUnavailable("BRAIN_ROT_SQL_TRUST_SERVER_CERTIFICATE must be 0 or 1.")
    parts = [f"DRIVER={{{driver}}}", f"SERVER={server}", f"DATABASE={database}", "Encrypt=yes",
             f"TrustServerCertificate={'yes' if trust_cert == '1' else 'no'}", "ApplicationIntent=ReadOnly"]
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
        raise DataUnavailable(_connection_hint(exc)) from exc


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


def youth_duration_q7_distribution(country=None):
    """Unweighted, aggregate Q7 counts by documented school-day duration bands."""
    where = "WHERE iso_country_code = ?" if country else ""
    sql = """
    WITH classified AS (
      SELECT CASE WHEN social_media_minutes_school_day IS NULL THEN 4
                  WHEN social_media_minutes_school_day < 60 THEN 0
                  WHEN social_media_minutes_school_day < 180 THEN 1
                  WHEN social_media_minutes_school_day < 300 THEN 2
                  ELSE 3 END AS duration_code,
             CASE WHEN perceived_impact_ordinal BETWEEN 1 AND 5 THEN perceived_impact_ordinal
                  WHEN LTRIM(RTRIM(perceived_impact_source_answer)) IN (N'6', N'Don''t know', N'DK') THEN 6
                  WHEN LTRIM(RTRIM(perceived_impact_source_answer)) IN (N'.a', N'Inapplicable') THEN 7
                  WHEN perceived_impact_source_answer IS NULL OR LTRIM(RTRIM(perceived_impact_source_answer)) = N'' THEN 8
                  ELSE 9 END AS q7_code
      FROM gold.v_eb_youth_16_18
      {where}
    )
    SELECT duration_code, q7_code, COUNT_BIG(*) AS response_count
    FROM classified GROUP BY duration_code, q7_code
    ORDER BY duration_code, q7_code
    """.format(where=where)
    duration_labels = ("Under 1 hour", "1 to under 3 hours", "3 to under 5 hours", "5 hours or more", "Duration missing")
    q7_labels = ("Very positive", "Rather positive", "Neither positive nor negative",
                 "Rather negative", "Very negative", "Don't know", "Inapplicable", "Missing", "Other unrecognized answer")
    try:
        with _connect("db_fl579") as connection:
            rows = connection.cursor().execute(sql, *([country] if country else [])).fetchall()
        totals = {}
        for duration_code, _, count in rows:
            totals[int(duration_code)] = totals.get(int(duration_code), 0) + int(count)
        return [{"duration_band": duration_labels[int(band)], "q7_response": q7_labels[int(q7) - 1],
                 "count": int(count), "band_total": totals[int(band)],
                 "pct_within_band": round(100 * int(count) / totals[int(band)], 2)}
                for band, q7, count in rows]
    except DataUnavailable:
        raise
    except Exception as exc:
        raise DataUnavailable("The Q3b–Q7 aggregate query failed. Check the youth Gold view and SELECT permission.") from exc


def model_runs(mart_key, include_exploratory=False):
    """Reviewed source summaries plus optional local validated aggregate runs."""
    path = Path(__file__).parent / "local" / "cluster_runs.json"
    try:
        result = source_runs(mart_key)
        if not include_exploratory:
            result = [run for run in result if run["validation_status"] == "validated"]
        if not path.exists():
            return result
        payload = json.loads(path.read_text(encoding="utf-8"))
        runs = payload.get("runs", [])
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
    except model_adapter.ModelMergeConflict as exc:
        raise DataUnavailable("The model report contains unresolved Git merge markers. Resolve the report conflict before displaying these clusters.") from exc
    except (ValueError, TypeError, KeyError, OSError) as exc:
        raise DataUnavailable("A model summary is missing or inconsistent. Check the source validation reports and local aggregate artifact.") from exc
