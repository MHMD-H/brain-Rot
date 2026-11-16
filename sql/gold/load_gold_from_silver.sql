

USE dm_project_dw;
GO

SET NOCOUNT ON;
SET XACT_ABORT ON;

BEGIN TRY
    BEGIN TRANSACTION;

    -- 1. Clear existing Gold data (Clean Reload - Facts first due to FK constraints)
    DELETE FROM gold.fact_ukhls_wave15;
    DELETE FROM gold.dim_ukhls_participants;

    DELETE FROM gold.fact_eb_youths_survey;
    DELETE FROM gold.dim_eb_youths_participants;

    DELETE FROM gold.fact_eb_parents_survey;
    DELETE FROM gold.dim_eb_parents_participants;

    -- ------------------------------------------------------------------------
    -- 2. Load UKHLS Star Schema
    -- ------------------------------------------------------------------------
    -- Load Dimension
    INSERT INTO gold.dim_ukhls_participants (
        pidp, sex_label, age_group_13, urban_rural, government_office_region
    )
    SELECT DISTINCT
        pidp, sex_label, age_group_13, urban_rural, government_office_region
    FROM silver.ukhls_person_wave
    WHERE wave_number = 15 AND pidp IS NOT NULL;

    -- Load Fact with JOIN to get participant_key (Surrogate Key)
    INSERT INTO gold.fact_ukhls_wave15 (
        participant_key, pidp, wave_number, age_dv, general_health,
        sf12_physical_component, sf12_mental_component,
        ghq_score_likert, ghq_score_caseness,
        loneliness, social_isolation, life_sat_overall,
        net_use, weight_indscus_lw
    )
    SELECT
        d.participant_key,
        s.pidp,
        s.wave_number,
        s.age_dv,
        s.general_health,
        s.sf12_physical_component,
        s.sf12_mental_component,
        s.ghq_score_likert,
        s.ghq_score_caseness,
        s.loneliness,
        s.social_isolation,
        s.life_sat_overall,
        s.net_use,
        s.weight_indscus_lw
    FROM silver.ukhls_person_wave s
    INNER JOIN gold.dim_ukhls_participants d
        ON s.pidp = d.pidp
    WHERE s.wave_number = 15;

    -- ------------------------------------------------------------------------
    -- 3. Load Eurobarometer Youths Star Schema
    -- ------------------------------------------------------------------------
    INSERT INTO gold.dim_eb_youths_participants (
        participant_id, iso_country_code, country_label, interview_language
    )
    SELECT DISTINCT
        participant_id, iso_country_code, country_label, interview_language
    FROM silver.eb_fl579_youths
    WHERE participant_id IS NOT NULL;

    INSERT INTO gold.fact_eb_youths_survey (
        participant_key, participant_id, weight_w1, weight_w87
    )
    SELECT
        d.participant_key,
        s.participant_id,
        s.weight_w1,
        s.weight_w87
    FROM silver.eb_fl579_youths s
    INNER JOIN gold.dim_eb_youths_participants d
        ON s.participant_id = d.participant_id;

    -- ------------------------------------------------------------------------
    -- 4. Load Eurobarometer Parents Star Schema
    -- ------------------------------------------------------------------------
    INSERT INTO gold.dim_eb_parents_participants (
        participant_id, iso_country_code, country_label, interview_language
    )
    SELECT DISTINCT
        participant_id, iso_country_code, country_label, interview_language
    FROM silver.eb_fl579_parents
    WHERE participant_id IS NOT NULL;

    INSERT INTO gold.fact_eb_parents_survey (
        participant_key, participant_id, weight_w1, weight_w87
    )
    SELECT
        d.participant_key,
        s.participant_id,
        s.weight_w1,
        s.weight_w87
    FROM silver.eb_fl579_parents s
    INNER JOIN gold.dim_eb_parents_participants d
        ON s.participant_id = d.participant_id;

    COMMIT TRANSACTION;
    PRINT 'Gold Layer Star Schemas loaded successfully with active PK/FK Joins!';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;
    PRINT 'Error loading Gold Layer: ' + ERROR_MESSAGE();
    THROW;
END CATCH;
GO