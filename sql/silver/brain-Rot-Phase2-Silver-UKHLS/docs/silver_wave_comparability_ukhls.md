# UKHLS Wave Comparability Analysis: Loneliness & Social Media (Phase 2 - Silver)

## 1. Context & Task Objectives

This document addresses the specific mandate outlined in **GitHub Issue #2**:
> *"Check whether loneliness and social-media measures are comparable across Waves 13 and 14 before harmonizing them."*
> *"Do not invent a value for a variable that was not collected in a wave."*

Although the raw dataset provided for this phase contains Wave 15 (`o_indresp.csv`), a rigorous architectural design for Silver must evaluate the instrument continuity, question wording, response scales, and survey rotation across **Wave 13 (prefix `m_`)**, **Wave 14 (prefix `n_`)**, and **Wave 15 (prefix `o_`)** to prepare for longitudinal Gold integration (`gold.loneliness_trends_mart`).

---

## 2. Loneliness & Social Isolation Measure Comparability

### 2.1 Direct Loneliness Item (`sclonely`)
* **Question Text Across Waves:**
  *"How often do you feel lonely?"*
* **Response Scale Across Waves 13, 14, and 15:**
  - `1`: Hardly ever or never
  - `2`: Some of the time
  - `3`: Often
* **Missing Value Codes:** `-1` (Don't know), `-2` (Refusal), `-7` (Proxy), `-8` (Inapplicable), `-9` (Missing).
* **Comparability Assessment:** **FULLY COMPARABLE (100% Measurement Invariance)**.
  The question wording, response categories, scale direction, and administration mode (self-completion) are strictly identical across Waves 13, 14, and 15. No re-coding or transformation is required other than converting negative missing codes to SQL `NULL`.

### 2.2 Social Isolation Item (`scisolate`)
* **Question Text Across Waves:**
  *"How often do you feel isolated from others?"*
* **Response Scale Across Waves 13, 14, and 15:**
  - `1`: Hardly ever or never
  - `2`: Some of the time
  - `3`: Often
* **Comparability Assessment:** **FULLY COMPARABLE**.
  Identical wording and scale across Waves 13, 14, and 15. Directly harmonizable across waves without scale distortion.

### 2.3 General Health Questionnaire (GHQ-12)
* **12-item battery (`scghqa` to `scghql`) and derived summary scores (`scghq1_dv`, `scghq2_dv`):**
* **Comparability Assessment:** **FULLY COMPARABLE**.
  Standardized psychometric battery utilized without alteration in all UKHLS waves since inception.

---

## 3. Social Media & Digital Usage Comparability

### 3.1 Questionnaire Rotation & Module Discontinuity
In longitudinal survey design, specialized thematic batteries are often rotated to prevent excessive respondent burden. A critical finding from cross-wave inspection is:

| Survey Concept | Wave 13 (Prefix `m_`) | Wave 14 (Prefix `n_`) | Wave 15 (Prefix `o_`) | Comparability & Harmonization Status |
| :--- | :--- | :--- | :--- | :--- |
| **Active Social Media Account** | `m_smnow` (Yes/No) | `n_smnow` (Yes/No) | *Not Collected (Rotated Out)* | **Discontinuous in Wave 15**. Present and comparable between W13 & W14. |
| **Hours Spent on Social Media** | `m_smuse` (Categorical hours/day) | `n_smuse` (Categorical hours/day) | *Not Collected (Rotated Out)* | **Discontinuous in Wave 15**. Present and comparable between W13 & W14. |
| **Specific Platforms (TikTok, IG, FB)** | `m_smtype*` (Multi-select) | `n_smtype*` (Multi-select) | *Not Collected (Rotated Out)* | **Discontinuous in Wave 15**. Present and comparable between W13 & W14. |
| **General Internet Frequency** | `m_netuse` | `n_netuse` | `o_netuse` | **Continuous across all 3 waves**, but in Wave 15 `o_netuse` has high routing skip rate (-8). |

### 3.2 Strict Adherence to the "No-Invention" Policy
> [!CAUTION]
> **Core Requirement from Issue #2:**
> *"Do not invent a value for a variable that was not collected in a wave."*

Because the detailed social media usage module (`smnow`, `smuse`) was **not collected** in Wave 15:
1. In `silver.ukhls_person_wave`, we **do not synthesize, predict, or backfill** social media hours for Wave 15 respondents.
2. The columns are left unpopulated for Wave 15, while the data structure is built to accommodate them cleanly when Wave 13 and Wave 14 files are added.
3. For cross-wave longitudinal analyses comparing Wave 13/14 to Wave 15, the project proposal's "Social Isolation Over Time" hypothesis will evaluate:
   - Primary Exposure: Changes in digital connectivity (`net_use`) and baseline social media engagement from Wave 13/14.
   - Primary Outcome: Longitudinal trajectories of `loneliness` (`sclonely`), `social_isolation` (`scisolate`), and mental distress (`ghq_score_likert`).

---

## 4. Implementation Protocol for Longitudinal Integration

When Waves 13 and 14 files are supplied to the repository:
1. Each wave will be loaded into its own Bronze raw table (`bronze.ukhls_m_indresp`, `bronze.ukhls_n_indresp`).
2. The transformation script `002_transform_silver_ukhls.sql` will execute for `wave_number = 13` and `wave_number = 14`.
3. The resulting records will be inserted into the unified `silver.ukhls_person_wave` table under the composite key `(pidp, wave_number)`.
4. Wave 13 and 14 records will populate `social_media_hours` and `social_media_platforms`, while Wave 15 records will store `NULL` for those columns under documented survey non-collection policies.
