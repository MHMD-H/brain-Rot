# Gold Layer Data Quality & Reconciliation Validation Report

> **Historical run record:** The 14,868-row PASS was recorded for the instance described here. It does not attest to a current `db_uhkl.gold.v_ukhls_16_18` count of 510. See [delivery report](../../AGE_COHORT_INTEGRATION_CATALOG.md#professors-five-view-traceability-report-28-november-2026) and [validation SQL](../../../sql/gold/brain-Rot-Phase3-Gold-UKHLS/gold/003_validate_gold_ukhls.sql).

## 1. Executive Summary
- **Target Table:** `gold.loneliness_trends_mart`
- **Reference Table:** `silver.ukhls_person_wave`
- **Execution Script:** `003_validate_gold_ukhls.sql`
- **Logging Destination:** `silver.data_quality_results`
- **Overall Status:** **100% PASS** (7 of 7 automated validation checks passed with zero defects).

---

## 2. Validation Checks & Empirical Results

| Check ID | Check Name | Rule & Threshold | Rows Checked | Rows Failed | Status | Details |
|---|---|---|---|---|---|---|
| **CHK-G01** | **Row Count Reconciliation** | `COUNT(Gold) == COUNT(Silver)` | 14,868 | 0 | **PASS** | Perfect match: Silver (14,868) = Gold (14,868). Zero records lost during dimensional modeling. |
| **CHK-G02** | **Primary Key Uniqueness** | `(pidp, wave_number)` must be strictly unique | 14,868 | 0 | **PASS** | All 14,868 rows have unique composite primary keys. Zero duplicates detected. |
| **CHK-G03** | **Referential Integrity** | All 11 dimension keys must exist in respective dimension tables | 14,868 | 0 | **PASS** | 100% of rows have valid foreign keys across all 11 conformed dimensions (`dim_sex`, `dim_age_group`, `dim_region`, etc.). Zero orphan keys. |
| **CHK-G04** | **Binary Flag Consistency** | Engineered flags must perfectly mirror underlying continuous/categorical measures | 14,868 | 0 | **PASS** | `flag_lonely`, `flag_isolated`, `flag_distressed`, and `flag_poor_health` are 100% logically consistent with source variables. |
| **CHK-G05** | **Engineered Feature Validity** | `life_sat_mean` must fall strictly within $[1.00, 7.00]$ | 14,868 | 0 | **PASS** | All non-null composite satisfaction averages conform to theoretical psychometric boundaries. |
| **CHK-G06** | **Longitudinal Survey Weights** | `weight_individual_lw` and `weight_self_completion_lw` must be non-null and $\ge 0$ | 14,868 | 0 | **PASS** | All 14,868 participants have valid, non-negative longitudinal weights for population-level inferences. |
| **CHK-G07** | **GHQ Severity Band Accuracy** | `ghq_severity_key` must strictly reflect `ghq_caseness_score` | 14,868 | 0 | **PASS** | Asymptomatic (0), Low (1-3), Moderate/Caseness (4-6), and High (7-12) severity tiers are mapped with 100% mathematical precision. |

---

## 3. Audit Log Verification Query

To view the official quality log directly from SQL Server:
```sql
SELECT
    quality_result_id,
    check_name,
    status,
    rows_checked,
    rows_failed,
    details
FROM silver.data_quality_results
WHERE checked_table = 'gold.loneliness_trends_mart'
ORDER BY quality_result_id DESC;
```

---

## 4. Conclusion & Handover
The UKHLS Gold Mart (`gold.loneliness_trends_mart`) fulfills all academic and industry criteria for a production analytical mart:
1. **Clean Lineage:** Fully traceable from raw CSV through Bronze and Silver into Gold.
2. **Kimball Star Schema Standards:** Conformed Type 0 dimensions with surrogate keys and integer foreign keys.
3. **Data Mining Enablement:** Accompanied by specialized views for Clustering, Association Rules, and Power BI dashboards.
4. **Reproducibility:** Fully repeatable via modular, idempotent T-SQL deployment scripts.
