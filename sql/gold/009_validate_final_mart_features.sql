USE [main-db];
GO
-- Read-only assertions. Apply Silver 004, FL579 Gold 004 and final Gold 008 first.
SET NOCOUNT ON;
IF (SELECT COUNT(*) FROM sys.columns WHERE object_id=OBJECT_ID(N'gold.v_five_source_final_mart')) <> 62
    THROW 51000, 'Expected the 62-column V2 final mart.', 1;

IF EXISTS (
    SELECT 1 FROM gold.v_five_source_final_mart AS f
    CROSS APPLY (VALUES (f.youth_study_hours_school_day), (f.youth_messaging_hours_school_day),
        (f.youth_video_hours_school_day), (f.youth_gaming_hours_school_day),
        (f.youth_total_screen_hours_school_day), (f.youth_total_screen_hours_weekend)) AS v(hours)
    WHERE v.hours IS NOT NULL AND (v.hours < 0 OR v.hours > 24)
) THROW 51001, 'Expanded duration outside 0-24 hours.', 1;

IF EXISTS (SELECT 1 FROM gold.v_five_source_final_mart
    WHERE ((youth_total_screen_hours_school_day IS NULL OR youth_total_screen_hours_weekend IS NULL)
            AND youth_screen_weekend_minus_schoolday_hours IS NOT NULL)
       OR (youth_total_screen_hours_school_day IS NOT NULL AND youth_total_screen_hours_weekend IS NOT NULL
           AND (youth_screen_weekend_minus_schoolday_hours IS NULL OR
             ABS(youth_screen_weekend_minus_schoolday_hours -
                 (youth_total_screen_hours_weekend-youth_total_screen_hours_school_day)) > 0.0001)))
    THROW 51004, 'Screen delta must be weekend minus school day with NULL propagation.', 1;

IF EXISTS (SELECT 1 FROM gold.v_five_source_final_mart
    GROUP BY final_mart_id HAVING COUNT_BIG(*) > 1)
    THROW 51005, 'Duplicate scenario row ID.', 1;

-- Counts report the evaluated instance, not hard-coded historical expectations.
SELECT SYSUTCDATETIME() AS checked_at_utc, DB_NAME() AS database_name,
       COUNT_BIG(*) AS scenario_rows, COUNT_BIG(DISTINCT fl579_youth_respondent_id) AS distinct_youth,
       SUM(CASE WHEN youth_video_hours_school_day IS NULL THEN 1 ELSE 0 END) AS missing_video_rows,
       SUM(CASE WHEN youth_screen_weekend_minus_schoolday_hours IS NULL THEN 1 ELSE 0 END) AS missing_delta_rows
FROM gold.v_five_source_final_mart;
GO
