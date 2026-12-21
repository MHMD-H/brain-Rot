# Youth activity and screen-pattern features

**Scope:** seven SQL-derived fields; no Smartphone expansion. **Status:** definitions implemented; current SQL execution pending.

## 1. Purpose and scope

Add activity-specific duration and school-day/weekend screen pattern measures from the same youth response. No new source, cohort restriction or target is introduced.

## 2. Inputs and outputs

| Output | Source components | Unit / construct |
|---|---|---|
| youth_study_hours_school_day | q3_1_hr/min | Monday-Friday study/homework screen hours |
| youth_messaging_hours_school_day | q3_3_hr/min | Monday-Friday messaging-app hours |
| youth_video_hours_school_day | q3_4_hr/min | Monday-Friday TV/video/streaming hours |
| youth_gaming_hours_school_day | q3_5_hr/min | Monday-Friday gaming hours |
| youth_total_screen_hours_school_day | q2_1_hr/min | Typical school-day total screen hours |
| youth_total_screen_hours_weekend | q2_2_hr/min | Typical Saturday/Sunday total screen hours, not two-day sum |
| youth_screen_weekend_minus_schoolday_hours | preceding totals | Signed weekend-day minus school-day total screen hours |

## 3. Grain and keys

One value per original youth response, repeated unchanged across that youth's matched final scenarios. New expressions do not participate in any join. Original respondent IDs remain intact.

## 4. Transformation and NULL rules

Use `hours + minutes / 60`, cast to DECIMAL(10,4). Require both components, hours 0-24, minutes 0-60 and combined total <=1440 minutes. Invalid, missing or inapplicable components give NULL, not zero. Subtract the two validated totals; NULL propagates and negative differences are valid. Do not sum concurrent activity durations into an invented total or call the screen delta a social-media delta.

## 5. Evidence and lineage

[feature_mapping_evidence.json](../feature_mapping_evidence.json) records source catalog/workbook hashes and Q2a/Q2b/Q3a/Q3c/Q3d/Q3e headings at B6. Full routing is not claimed verified. Original typed response columns -> Silver cohort 004 -> youth Gold reporting 004 -> final Gold 008. [Final catalog](../../../../gold/docs/final_mart/feature_catalog.csv) contains all 62 fields.

## 6. Validation

Read-only Gold 009 checks count/ranges/delta/row-ID uniqueness. The documentation checker verifies exact SQL projection order, unchanged original 55 fields, seven appended fields and absence of derived Smartphone aliases. No live SQL PASS is claimed.

## 7. Execution

The user runs the warehouse and extracts Gold. No Python feature derivation, offline CSV merge, model-input modification or preprocessing adaptation is supplied. Follow the shared runbook for the view dependency order.

## 8. Limits

Video covers TV/videos/streaming, not specifically short-form platforms. Weekends measure total screens, not a separate social-media duration. Adding warehouse columns does not establish a predictive gain; prior model scores remain unchanged.
