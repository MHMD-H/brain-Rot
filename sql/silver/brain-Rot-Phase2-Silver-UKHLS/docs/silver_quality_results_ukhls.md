# UKHLS Wave 15 Silver Data Quality & Verification Results (Phase 2 - Silver)

> **Historical run record:** This report names `BrainRot_DWH`; it is retained as evidence of that run and does not certify the current `db_uhkl` instance. See [delivery status](../../../../docs/PROFESSOR_DELIVERABLES.md).

## 1. Execution Summary

This report documents the official execution results and quality-gate validations performed on the UKHLS Wave 15 dataset in the Silver layer (`silver.ukhls_person_wave`) of the `BrainRot_DWH` Data Warehouse.

The Silver transformation reads directly from the canonical raw Bronze table (`bronze.uk_indresp_raw`) which was loaded via the approved single-column raw text ingestion pattern.

All queries were executed directly against the local SQL Server instance (`MINEMAMD / BrainRot_DWH`) and permanently logged into the warehouse metadata tables (`silver.transformation_log` and `silver.data_quality_results`).

* **Target Database:** `BrainRot_DWH`
* **Source Table:** `bronze.uk_indresp_raw` (14,870 lines = 2 header rows + 14,868 data rows)
* **Target Table:** `silver.ukhls_person_wave`
* **Reconciliation Outcome:** **100% RECONCILED (0 discrepancies, 0 dropped rows)**

---

## 2. Row-Level Reconciliation Matrix

| Metric | Count | Reconciliation Status | Notes |
| :--- | :--- | :--- | :--- |
| **Total Lines in Bronze (`uk_indresp_raw`)** | `14,870` | Baseline | 2 dual-header lines + 14,868 participant survey responses |
| **Bronze Analytical Data Rows** | `14,868` | Baseline | Evaluated by excluding header rows (`row_id > 2`) |
| **Silver Accepted Rows Written** | `14,868` | **MATCH (100%)** | Cleaned, typed, and inserted into `silver.ukhls_person_wave` |
| **Silver Rejected Rows** | `0` | Expected | Zero malformed or duplicate identifiers |
| **Reconciliation Formula** | $\text{Read} = \text{Written} + \text{Rejected}$ | **BALANCED** | $14,868 = 14,868 + 0$ |

---

## 3. Automated Quality Gate Checks (`silver.data_quality_results`)

The following checks were executed by `003_validate_silver_ukhls.sql` and logged to `silver.data_quality_results`:

| Check ID | Check Name | Tested Scope | Rows Checked | Rows Failed | Status | Verification Details |
| :---: | :--- | :--- | :---: | :---: | :---: | :--- |
| **QCK-01** | **Reconciliation: Bronze vs Silver Row Count** | Population completeness | 14,868 | 0 | **PASS** | Perfect match: Bronze data rows (14,868) equals Silver rows (14,868). |
| **QCK-02** | **Uniqueness: Primary Key (pidp, wave_number)** | Longitudinal grain integrity | 14,868 | 0 | **PASS** | All 14,868 rows have unique longitudinal keys. Zero duplicate pairs found. |
| **QCK-03** | **Completeness: Elimination of Negative Survey Codes** | Semantics & missingness | 14,868 | 0 | **PASS** | All negative codes (-1 to -9) successfully transformed to SQL `NULL`. Zero negative values in analytical fields. |
| **QCK-04** | **Validity: Age (16-120) and Sex (1,2) Domain Constraints** | Demographic bounds | 14,868 | 0 | **PASS** | Participant ages range strictly from 16 to 102. Sex codes are strictly 1 (Male), 2 (Female), or NULL (converted from -9). |
| **QCK-05** | **Validity: Loneliness & Social Isolation (Values 1 to 3)** | Core project metrics | 14,868 | 0 | **PASS** | All populated loneliness and social isolation responses are within valid Likert range (1=Hardly ever, 2=Some, 3=Often). |
| **QCK-06** | **Validity: GHQ-12 Score Ranges (Likert 0-36, Caseness 0-12)** | Mental health scales | 14,868 | 0 | **PASS** | All calculated GHQ-12 scores conform to official psychometric scale limits. |
| **QCK-07** | **Integrity: Survey Weights Non-Negativity** | Complex survey design | 14,868 | 0 | **PASS** | All individual and self-completion longitudinal survey weights are non-negative and properly formatted. |

---

## 4. Key Metric Distributions in Silver

```sql
SELECT 
    loneliness_label,
    COUNT(*) AS respondent_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(), 2) AS percentage
FROM silver.ukhls_person_wave
GROUP BY loneliness_label
ORDER BY respondent_count DESC;
```

### Empirical Results from Silver Database:

| Loneliness Category | Respondent Count | Percentage of Wave 15 Sample |
| :--- | :--- | :--- |
| **Hardly ever/never** | 8,654 | 58.21% |
| **Some of the time** | 4,768 | 32.07% |
| **Often** | 1,175 | 7.90% |
| *(Missing / Routing Skip)* | 271 | 1.82% |
| **Total** | **14,868** | **100.00%** |

---

## 5. Conclusion & Verification

The Silver pipeline is now fully harmonized with the single-table Bronze architecture (`bronze.uk_indresp_raw`):
1. It reads directly from `bronze.uk_indresp_raw` without any external split CSV dependencies.
2. It executes repeatably in SQL Server Management Studio (SSMS).
3. It achieves 100% reconciliation against the source dataset.
4. All 7 quality checks pass with zero failures.
