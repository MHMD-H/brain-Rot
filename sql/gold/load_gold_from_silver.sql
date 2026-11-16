

USE dm_project_dw;
GO

SET NOCOUNT ON;
SET XACT_ABORT ON;

BEGIN TRY
    BEGIN TRANSACTION;

    -- 1. Clear existing Gold data (Facts first due to Foreign Key constraints)
    DELETE FROM gold.fact_eb_youths_survey;
    DELETE FROM gold.dim_eb_youths_participants;

    DELETE FROM gold.fact_eb_parents_survey;
    DELETE FROM gold.dim_eb_parents_participants;

    -- ------------------------------------------------------------------------
    -- 2. Load Eurobarometer Youths Star Schema
    -- ------------------------------------------------------------------------
    -- A. Load Dimension (Unique Youths Participants)
    INSERT INTO gold.dim_eb_youths_participants (
        participant_id, iso_country_code, country_label, interview_language
    )
    SELECT DISTINCT
        participant_id, iso_country_code, country_label, interview_language
    FROM silver.eb_fl579_youths
    WHERE participant_id IS NOT NULL;

    -- B. Load Fact Table with INNER JOIN to retrieve surrogate key (participant_key)
    INSERT INTO gold.fact_eb_youths_survey (
        participant_key, participant_id, weight_w1, weight_w87, weight_w5, weight_w6
    )
    SELECT
        d.participant_key,
        s.participant_id,
        s.weight_w1,
        s.weight_w87,
        s.weight_w5,
        s.weight_w6
    FROM silver.eb_fl579_youths s
    INNER JOIN gold.dim_eb_youths_participants d
        ON s.participant_id = d.participant_id;

    -- ------------------------------------------------------------------------
    -- 3. Load Eurobarometer Parents Star Schema
    -- ------------------------------------------------------------------------
    -- A. Load Dimension (Unique Parents Participants)
    INSERT INTO gold.dim_eb_parents_participants (
        participant_id, iso_country_code, country_label, interview_language
    )
    SELECT DISTINCT
        participant_id, iso_country_code, country_label, interview_language
    FROM silver.eb_fl579_parents
    WHERE participant_id IS NOT NULL;

    -- B. Load Fact Table with INNER JOIN to retrieve surrogate key (participant_key)
    INSERT INTO gold.fact_eb_parents_survey (
        participant_key, participant_id, weight_w1, weight_w87, weight_w5, weight_w6
    )
    SELECT
        d.participant_key,
        s.participant_id,
        s.weight_w1,
        s.weight_w87,
        s.weight_w5,
        s.weight_w6
    FROM silver.eb_fl579_parents s
    INNER JOIN gold.dim_eb_parents_participants d
        ON s.participant_id = d.participant_id;

    COMMIT TRANSACTION;
    PRINT 'Eurobarometer Gold Star Schemas loaded successfully with strict relationships!';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;
    PRINT 'Error loading Gold Layer: ' + ERROR_MESSAGE();
    THROW;
END CATCH;
GO