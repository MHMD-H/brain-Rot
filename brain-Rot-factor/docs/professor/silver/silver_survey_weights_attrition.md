# UKHLS Survey Weights & Panel Attrition Documentation (Phase 2 - Silver)

## 1. Executive Summary & Purpose

The **Understanding Society: UK Household Longitudinal Study (UKHLS)** utilizes a complex multi-stage stratified clustered probability design. Due to differential selection probabilities, unequal household response rates, and cumulative **panel attrition** across waves, unweighted sample estimates will produce biased population inference.

Under the requirements of **Phase 2 — Silver (Issue #2)**, this document defines:
1. The mathematical and conceptual derivation of UKHLS survey weights.
2. The dynamics of panel attrition and non-response bias.
3. Concrete rules for selecting the appropriate survey weight for downstream Gold layer marts and statistical analyses (such as `gold.loneliness_trends_mart`).

---

## 2. Understanding Panel Attrition in UKHLS

Longitudinal studies follow the same individuals over multiple consecutive years. Over time, sample members are lost due to:
* **Refusals:** Individuals declining to participate in subsequent waves.
* **Non-contact / Residential Mobility:** Inability to track participants who moved address.
* **Mortality & Institutionalization:** Death, entry into care homes, or leaving the UK sampling frame.

In UKHLS, panel attrition is non-random: younger adults, ethnic minorities, individuals living in rented accommodations, and individuals experiencing high social isolation or mental health distress have historically higher attrition rates. 

### Why Survey Weights Are Essential
Without weighting:
$$\bar{y}_{\text{unweighted}} = \frac{1}{n} \sum_{i=1}^n y_i \quad \text{(Biased due to attrition)}$$

With longitudinal weighting:
$$\bar{y}_{\text{weighted}} = \frac{\sum_{i=1}^n w_i y_i}{\sum_{i=1}^n w_i} \quad \text{(Corrected for unequal selection \& attrition)}$$

---

## 3. Survey Weight Variables Preserved in Silver

The Silver table `silver.ukhls_person_wave` isolates six primary weight attributes from Bronze:

| Silver Variable Name | Raw UKHLS Variable | Weight Category | Target Population & Instrument Scope | When to Use in Downstream Modeling |
| :--- | :--- | :--- | :--- | :--- |
| `weight_indinus_lw` | `o_indinus_lw` | Longitudinal (Main) | General Population Sample (GPS) individuals responding in all waves up to Wave 15 via main interview. | Multi-wave demographic, economic, and physical health modeling. |
| `weight_indscus_lw` | `o_indscus_lw` | Longitudinal (Self-Completion) | GPS individuals completing the **Self-Completion Questionnaire** across waves. | **PRIMARY WEIGHT FOR LONELINESS & GHQ-12**: All loneliness, isolation, and subjective mental well-being measures derive from self-completion. |
| `weight_indinub_lw` | `o_indinub_lw` | Longitudinal (Combined) | Combined UKHLS General Population Sample + British Household Panel Survey (BHPS) sample. | Long-horizon historical studies extending from original 1991 BHPS cohorts. |
| `weight_indscub_lw` | `o_indscub_lw` | Longitudinal (Combined SC) | Combined UKHLS + BHPS sample completing the self-completion questionnaire. | Long-horizon historical studies of loneliness/well-being incorporating BHPS. |
| `weight_ind5mus_lw` | `o_ind5mus_lw` | Longitudinal (5-Wave) | Balanced panel of respondents participating across 5 designated focal waves. | Focused 5-wave panel models without full-history attrition penalties. |
| `weight_ind5mus_xw` | `o_ind5mus_xw` | Cross-Sectional | All valid respondents in Wave 15 representing the cross-sectional UK population. | Single-wave prevalence estimates and cross-sectional benchmarks for Wave 15. |

---

## 4. Weight Selection Decision Matrix

```mermaid
flowchart TD
    Q1["What is the analytical design?"]
    Q1 -->|Cross-sectional Wave 15 prevalence| W_CS["Use weight_ind5mus_xw"]
    Q1 -->|Longitudinal trend / Change score| Q2["Which questionnaire instrument contains the dependent variable?"]
    Q2 -->|Main Face-to-Face / Web interview e.g., income, employment| W_MAIN["Use weight_indinus_lw"]
    Q2 -->|Self-Completion module e.g., Loneliness, GHQ-12, Life Satisfaction| W_SC["Use weight_indscus_lw (CRITICAL)"]
```

> [!IMPORTANT]
> **Methodological Mandate for Brain Rot Project:**
> Because `loneliness` (`o_sclonely`), `social_isolation` (`o_scisolate`), and `ghq_score_likert` (`o_scghq1_dv`) are collected exclusively in the self-completion booklet, **all regression models, cross-tabulations, and trend aggregations in Gold MUST use `weight_indscus_lw`**. Using main interview weights (`weight_indinus_lw`) would fail to adjust for self-completion non-response (participants who answered the interview but skipped the self-completion module).

---

## 5. Handling Participants with Zero or Missing Weights

In `silver.ukhls_person_wave`:
1. Longitudinal weights are strictly positive real numbers for panel participants.
2. If a respondent joined the survey in a later wave, entered as a temporary sample member, or missed intervening waves, their longitudinal weight is set to `0` or `NULL` by the survey producers.
3. In downstream econometric or survival modeling, observations with zero longitudinal weights are filtered out from weighted estimation or analyzed under unweighted sensitivity checks with cluster-robust standard errors grouped by `psu` and `strata`.
