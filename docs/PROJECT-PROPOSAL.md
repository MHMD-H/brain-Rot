# Project Master Proposal

> **Implementation reconciliation - 28 November 2026.** Sections below preserve the
> 13 November planning proposal for history; its proposed Nature study, UKHLS
> Waves 13–14, table names, and three-mart expectation do **not** describe the
> current warehouse. The implemented sources are independent FL579 youth and
> parent ZA9166 v1.0.0 surveys; UKHLS **Wave 15** (`o_indresp.csv`);
> a **321-row Mendeley survey** (`mendeley_data.csv.csv`, 306 valid under current
> Silver rules); and a separate **60-participant experiment** (`q.csv`,
> `acc.csv`, `ddm.csv`, `rt.csv`) whose ages are undocumented. Do not attribute
> the Mendeley or experiment files to the proposed 2026 Chinese-adult cognitive
> control dataset without a verified source crosswalk. The experiment and
> Mendeley respondents have no shared IDs. UKHLS Wave 15 alone cannot yield a
> longitudinal trend; `o_netuse` does not measure social-media hours. The
> implemented Gold products are youth, parent, UKHLS, Mendeley, experiment,
> and a source-aware cross-study **age count** summary. The team's recently
> reported counts (10,646 youth; 1,741 parent; 510 UKHLS; 47 valid age-18
> Mendeley; 120 experiment pairs / 240 pre/post rows) were not independently
> rechecked here. Historical PASS reports concern earlier instances or snapshots;
> current validation evidence remains to be captured. For current definitions
> use [the five-view report](AGE_COHORT_INTEGRATION_CATALOG.md#professors-five-view-traceability-report-28-november-2026).

## Digital Consumption, Cognitive Performance, and Social Isolation: A Multi-Source Data Warehouse and Data Mining Framework

**Project Type:** Data Warehouse & Data Mining  
**Architecture:** Medallion Architecture (Bronze, Silver, Gold)  
**Team Size:** 5 Members  
**Status:** Proposed — Pre-Implementation  
**Version:** 1.1
**Date:** November 13, 2026

---

# 1. Project Overview

The project aims to develop a multi-source Data Warehouse that integrates and organizes data related to three interconnected research dimensions:

1. Digital media and social media consumption.
2. Cognitive performance, attention, and executive control.
3. Social isolation, loneliness, and their changes over time.

The project is motivated by growing concerns about excessive digital media consumption, particularly short-form video content, and its potential association with cognitive performance and real-world social well-being.

The popular term **Brain Rot** is used as the motivation for the project, not as a formally diagnosed medical condition or directly measurable scientific variable.

The system will follow a Medallion Architecture consisting of Bronze, Silver, and Gold layers. Once the analytical data is prepared, Data Mining techniques will be applied to discover patterns, associations, behavioral profiles, and longitudinal relationships.

The final objective is to create a reproducible analytical infrastructure that allows researchers to study these dimensions using multiple independent sources while maintaining scientific validity and data traceability.

# 2. Problem Statement

Digital media consumption, cognitive performance, and social isolation are often investigated through separate datasets.

For example:

- Some studies examine screen time, social media habits, and mental well-being.
- Others examine short-form video consumption and cognitive abilities.
- Longitudinal studies examine loneliness and social relationships over time.

This fragmentation creates several challenges.

**Data Fragmentation**

Relevant information is distributed across different sources, formats, measurement instruments, and populations.

**Lack of Standardized Analytical Infrastructure**

There is no project-specific Data Warehouse that organizes the three selected sources into a reproducible analytical framework.

**Difficulty Comparing Findings**

Studies use different definitions, measurements, and participant populations, making direct comparison difficult.

**Limited Temporal Understanding**

Cross-sectional datasets cannot establish how digital behavior and social isolation influence each other over time.

**Risk of Misleading Integration**

Combining independent datasets using demographic similarities alone can create artificial relationships that were never observed.

The project addresses these challenges through data engineering, transparent data modeling, and source-aware Data Mining.

# 3. Research Questions

The project will investigate the following questions.

**RQ1 — Digital Consumption and Mental Well-being**

What patterns of screen and social media consumption are associated with differences in mental well-being indicators among adolescents?

**RQ2 — Digital Consumption and Cognitive Performance**

How are short-form video consumption and media multitasking associated with attention, working memory, inhibitory control, and other cognitive performance measures?

**RQ3 — Social Isolation Over Time**

How do loneliness and social relationship indicators change across repeated survey waves?

**RQ4 — Bidirectional Relationships**

When sufficient repeated measurements are available, does earlier social media use predict later loneliness, and does earlier loneliness predict subsequent social media use?

**RQ5 — Cross-Study Patterns**

What similarities and differences emerge across digital well-being, cognitive performance, and loneliness analyses?

RQ4 is conditional on the availability of appropriate repeated measurements for the same individuals.

# 4. Project Objectives

## 4.1 Primary Objective

To build a scalable, reproducible, and source-aware Data Warehouse supporting exploratory Data Mining across digital consumption, cognitive performance, and social isolation.

## 4.2 Technical Objectives

- Collect and document three research data sources.
- Build ingestion pipelines for heterogeneous file formats.
- Preserve original data through a Bronze Layer.
- Clean, validate, and standardize the data through a Silver Layer.
- Construct analysis-ready Gold data marts.
- Maintain data lineage, metadata, and quality reports.
- Implement automated validation and repeatable pipelines.
- Prepare reliable feature sets for Data Mining.

## 4.3 Analytical Objectives

- Identify digital consumption profiles.
- Explore associations between usage patterns and mental well-being.
- Identify cognitive profiles related to digital media behavior.
- Measure changes in loneliness across survey waves.
- Investigate possible temporal associations.
- Compare findings across the independent research sources.
- Provide evidence-informed interpretations and recommendations.

# 5. Selected Datasets

## Dataset 1 — Flash Eurobarometer FL579

**Official Title:** Impact of Excessive Screen Time and Social Media on Young People's Mental Health

**Source:** European Commission

**Link:**
https://data.europa.eu/data/datasets/s3686_fl579_eng?locale=en

### Research Responsibility

Digital Consumption & Mental Well-being

### Purpose

This dataset provides information about screen time, social media use, and related well-being indicators among European adolescents.

### Intended Analysis

- Digital consumption intensity.
- Social media usage profiles.
- Demographic differences.
- Relationships between usage and available well-being indicators.
- Association Rule Mining.
- Behavioral Clustering.

### Important Requirements

The team must prioritize participant-level microdata for Data Mining rather than relying only on aggregated Excel tables.

Youth and parent survey samples must be identified and handled separately.

All variables must be verified against the official questionnaire and codebook.

### Limitations

The survey does not establish causality and may not directly measure cognitive performance or every aspect of short-form video use.

---

## Dataset 2 — Digital Media Use and Multifaceted Cognitive Control

**Official Title:** A Dataset of Media Multitasking, Digital Media Use, and Multifaceted Cognitive Control in Chinese Adults

**Source:** Scientific Data — Nature (2026)

**Link:**
https://www.nature.com/articles/s41597-026-08437-z

### Research Responsibility

Short-Form Video Consumption & Cognitive Performance

### Purpose

This dataset links digital media habits and short-form video use with behavioral and psychometric assessments of cognitive control.

### Available Research Dimensions

- Media multitasking.
- Short-video consumption.
- Live-streaming and gaming use.
- Working memory.
- Cognitive flexibility.
- Inhibitory control.
- Conflict processing.
- Spatial attention.

### Dataset Characteristics

The study reports:

- 492 valid questionnaire records after quality control.
- 280 participants with valid results from at least one cognitive task.
- 220 participants completing all eight tasks.

### Intended Analysis

- Cognitive performance profiling.
- Digital consumption segmentation.
- Clustering participants based on documented metrics.
- Mining associations between consumption categories and cognitive outcomes.
- Statistical comparison of cognitive performance across consumption profiles.

### Important Requirements

Questionnaire records and cognitive test results must be linked only through their documented participant identifiers.

The team must preserve individual trial-level measurements when available.

Cognitive fatigue, cognitive control, and cognitive decline must not be treated as interchangeable constructs.

### Limitations

This dataset is not sufficient to establish that short videos cause cognitive decline.

It is primarily suitable for studying observed associations and individual differences.

---

## Dataset 3 — Understanding Society (UKHLS)

**Official Title:** Understanding Society: UK Household Longitudinal Study

**Source:** University of Essex / UK Data Service

**Link:**
https://datacatalogue.ukdataservice.ac.uk/studies/study/6614

### Research Responsibility

Social Isolation, Loneliness & Longitudinal Changes

### Purpose

This dataset follows individuals and households across multiple survey waves, allowing investigation of changes in social and psychological indicators over time.

### Intended Analysis

- Loneliness patterns.
- Social relationship indicators.
- Individual changes between survey waves.
- Longitudinal participant profiles.
- Temporal relationships involving social media, where the relevant variables are available.
- Associations between earlier and later measurements.

### Initial Scope

Wave 13 and Wave 14 are proposed as starting points, subject to verification of the required variables.

### Important Requirements

The team must:

- Obtain authorized access.
- Review documentation and licensing conditions.
- Identify the correct longitudinal participant identifiers.
- Verify the availability of loneliness and social media variables within each selected wave.
- Verify that the measures are comparable across waves.
- Account for panel attrition and relevant survey weights.

### Limitations

The existence of repeated interviews does not automatically mean every variable was measured in every wave.

Longitudinal associations do not automatically establish causality.

---

# 6. Scientific Integration Strategy

The three datasets are independent and represent different populations.

They must not be combined into a single individual-level dataset unless documented shared identifiers or a scientifically valid record linkage mechanism exist.

The approved integration strategy is:

**Physical Integration**

Store all three sources within a governed warehouse architecture using shared infrastructure, naming conventions, quality controls, and metadata standards.

**Within-Source Integration**

Join related files belonging to the same dataset using valid identifiers.

**Semantic Harmonization**

Standardize compatible concepts where possible, while preserving source-specific definitions, units, and population context.

**Analytical Integration**

Create separate Gold analytical data marts and compare the resulting patterns and statistical summaries.

**Cross-Study Synthesis**

Evaluate similarities and differences across the findings without treating observations from different studies as observations from the same individuals.

The intended contribution is therefore a unified analytical framework, not a fabricated unified population dataset.

# 7. Proposed Architecture

The project will adopt Medallion Architecture.

### High-Level Flow

```text
DATA SOURCES
│
├── Eurobarometer FL579
│
├── Nature Cognitive Dataset
│
└── Understanding Society UKHLS
         │
         ▼
   BRONZE LAYER
   Raw Data Ingestion
         │
         ▼
   SILVER LAYER
   Cleaning & Validation
         │
         ▼
    GOLD LAYER
   Analytical Data Marts
         │
         ▼
     DATA MINING
         │
         ├── Clustering
         ├── Association Rules
         ├── Longitudinal Analysis
         └── Statistical Evaluation
                  │
                  ▼
          DASHBOARD & REPORT
```

Each source follows its own processing path through the layers. Cross-source comparison occurs at the analytical summary level.

SQL Server is the warehouse database. Team members develop against local SQL Server databases created from the same versioned T-SQL scripts. Approved changes are applied to the shared SQL Server database after they are merged into the repository's main branch. The shared database may be hosted locally or in the cloud; the hosting location is not yet finalized.

The repository reserves `frontend/` and `backend/src/apis/` for a possible future application. No frontend or API is required to complete the warehouse, mining, or reporting phases unless the team later agrees on their scope.

# 8. Bronze Layer — Raw Data Ingestion

## Objective

Preserve the original datasets, establish traceability, and create reliable ingestion pipelines.

## Requirements

1. Download authorized datasets and documentation.
2. Preserve original source files.
3. Detect source file formats and structures.
4. Record file names, versions, and source URLs.
5. Record row counts and column counts.
6. Generate file checksums using SHA-256.
7. Register batch identifiers and ingestion timestamps.
8. Store raw data with minimal necessary technical transformations.
9. Preserve original missing-value codes and variable labels in metadata.
10. Ensure ingestion can be repeated without accidental duplicate loading.
11. Produce source-specific Data Profiling reports.

## Proposed Database Schema

`bronze`

### Example Tables

```text
bronze.eu_youth_raw
bronze.eu_parent_raw

bronze.nature_questionnaire_raw
bronze.nature_trials_raw
bronze.nature_metrics_raw

bronze.ukhls_wave13_raw
bronze.ukhls_wave14_raw

bronze.ingestion_log
```

These are conceptual names and may change after actual file inspection.

## Bronze Deliverables

- Raw data inventory.
- Source documentation.
- Ingestion scripts.
- Bronze database schema.
- Ingestion logs.
- File checksums.
- Data profiling reports.
- Bronze quality validation report.

## Bronze Completion Criteria

Bronze is complete when every required accessible source file has been loaded or registered, ingestion has been tested, source traceability is verified, and raw record integrity is preserved.

# 9. Silver Layer — Cleaning and Standardization

## Objective

Produce validated, consistent, and semantically understandable datasets without losing the original source context.

## Requirements

- Validate column data types.
- Identify documented missing-value codes.
- Handle invalid values using explicit policies.
- Detect and handle unintended duplicates.
- Validate documented identifier uniqueness.
- Standardize compatible data representations.
- Document units and measurement scales.
- Establish valid relationships between tables.
- Preserve source and participant lineage.
- Harmonize wave variables when scientifically appropriate.
- Document excluded records and missing-data decisions.
- Run automated Data Quality tests.

## Proposed Tables

```text
silver.eu_youth_clean
silver.eu_parent_clean

silver.nature_participants
silver.nature_media_usage
silver.nature_cognitive_scores

silver.ukhls_person_wave
silver.ukhls_social_media
silver.ukhls_loneliness

silver.data_quality_results
```

## Silver Deliverables

- Cleaned relational datasets.
- Data Dictionary.
- Transformation scripts.
- Validated relationships.
- Missing-data documentation.
- Data Quality reports.
- Transformation lineage.

## Silver Completion Criteria

All analytical variables must be validated, relevant relationships must be correct, and transformation decisions must be reproducible.

# 10. Gold Layer — Analytical Data Marts

## Objective

Prepare analysis-ready datasets for Data Mining and research reporting.

## Requirements

- Define the grain of every analytical table.
- Select variables relevant to the research questions.
- Engineer documented derived features.
- Generate categorical usage levels when justified.
- Produce interpretable cognitive metrics.
- Calculate loneliness changes across repeated waves.
- Prepare feature matrices for clustering.
- Prepare transactions for Association Rules.
- Apply appropriate statistical weighting where required.
- Preserve the population and provenance of every metric.
- Prevent data leakage in predictive or temporal evaluations.

## Proposed Gold Data Marts

### Gold Mart 1

`gold.digital_wellbeing_mart`

**Source:** Eurobarometer

Purpose: Explore digital media consumption profiles and their relationships with well-being indicators.

### Gold Mart 2

`gold.cognitive_profile_mart`

**Source:** Nature

Purpose: Explore digital usage patterns and differences in cognitive performance.

### Gold Mart 3

`gold.loneliness_trends_mart`

**Source:** UKHLS

Purpose: Analyze changes in loneliness and other documented social variables across survey waves.

### Gold Mart 4

`gold.cross_study_summary`

**Sources:** Derived results from the three studies.

Purpose: Present harmonized, source-aware analytical summaries for comparison.

This table must not imply that individuals have been linked across datasets.

## Gold Deliverables

- Three primary analytical data marts.
- Cross-study summary tables.
- Documented engineered features.
- Feature matrices.
- Reproducible metric definitions.
- Gold validation reports.

# 11. Data Mining Methodology

The Data Mining phase will operate on the validated Gold data marts.

## Experiment 1 — Digital Consumption and Mental Well-being

**Dataset:** Eurobarometer

### Techniques

- Exploratory Data Analysis.
- K-Means or other appropriate clustering methods.
- Association Rule Mining using Apriori or FP-Growth.
- Statistical association tests.

### Expected Outputs

- Identified digital consumption profiles.
- Common combinations of usage and well-being characteristics.
- Association Rules with Support, Confidence, and Lift.
- Cluster descriptions and validation metrics.

## Experiment 2 — Digital Media and Cognitive Performance

**Dataset:** Nature

### Techniques

- Feature scaling and selection.
- Clustering.
- Correlation analysis.
- Group comparison.
- Association Rule Mining where appropriate.

### Expected Outputs

- Behavioral and cognitive clusters.
- Cognitive performance comparisons.
- Associations between short-form video use and cognitive metrics.
- Statistical significance and effect-size reporting where applicable.

## Experiment 3 — Social Isolation Over Time

**Dataset:** UKHLS

### Techniques

- Longitudinal Data Analysis.
- Change-score analysis.
- Lagged regression models when applicable.
- Sensitivity analysis for demographic and other confounding variables.

### Expected Outputs

- Loneliness trends.
- Individual and group-level temporal changes.
- Associations between earlier and later measurements.
- Evaluation of the proposed bidirectional hypothesis, subject to the available variables.

## Cross-Study Analysis

The project will compare the analytical findings from all three experiments.

Similar patterns may provide complementary evidence, but results must be interpreted according to their respective populations, measurement instruments, and limitations.

# 12. Team Structure and Responsibilities

The project will be implemented by five members under a Hybrid Ownership Model.

## Member 1 — Eurobarometer Owner

Primary responsibility: Digital consumption and mental well-being data.

### Bronze Responsibilities

- Obtain youth and parent data files.
- Download supporting documentation.
- Inspect file structures.
- Profile the data.
- Implement the source-specific ingestion pipeline.
- Verify correct loading into Bronze tables.

### Later Responsibilities

- Clean the source in Silver.
- Build the digital well-being Gold mart.
- Assist with behavioral clustering and interpretation.

## Member 2 — Nature Dataset Owner

Primary responsibility: Digital media use and cognitive performance data.

### Bronze Responsibilities

- Obtain research data files.
- Inspect questionnaires and behavioral logs.
- Identify participant and trial identifiers.
- Preserve original experimental observations.
- Implement the source-specific ingestion pipeline.
- Validate ingestion completeness.

### Later Responsibilities

- Prepare cognitive metrics.
- Build the cognitive Gold mart.
- Support cognitive clustering and statistical analysis.

## Member 3 — UKHLS Dataset Owner

Primary responsibility: Longitudinal social isolation data.

### Bronze Responsibilities

- Obtain authorized access.
- Download appropriate wave files.
- Verify loneliness and social media variables.
- Inspect longitudinal identifiers.
- Implement wave-level ingestion.
- Preserve wave and source metadata.

### Later Responsibilities

- Harmonize longitudinal variables.
- Build the loneliness trends Gold mart.
- Support temporal analysis.

## Member 4 — Data Warehouse Engineer

Primary responsibility: Architecture and database integration.

### Bronze Responsibilities

- Configure SQL Server and SQL Server Management Studio (SSMS) access.
- Define shared schemas and conventions.
- Implement ingestion metadata tables.
- Configure local and shared database connections and team access.
- Maintain ordered, versioned T-SQL setup and schema-change scripts.
- Apply reviewed changes to the shared database after merging.
- Review source-specific ingestion pipelines.
- Maintain consistent database standards.

### Later Responsibilities

- Review Silver transformation architecture.
- Validate Gold table design.
- Maintain cross-layer lineage and integration.

## Member 5 — Data Quality & Mining Engineer

Primary responsibility: Validation and analytical readiness.

### Bronze Responsibilities

- Define validation standards.
- Implement ingestion tests.
- Verify source-to-database record counts.
- Test ingestion idempotency.
- Generate consolidated quality reports.
- Document requirements for downstream mining.

### Later Responsibilities

- Lead Data Mining experiments.
- Evaluate clustering and Association Rules.
- Coordinate statistical evaluation.
- Support dashboard and research reporting.

# 13. Team Collaboration Rules

The following rules apply to all team members:

1. Use one shared GitHub repository.
2. Each member develops work on a separate branch.
3. Submit changes through Pull Requests.
4. Require code review before merging significant changes.
5. Do not commit passwords, tokens, or connection strings containing secrets.
6. Do not upload restricted raw datasets to public repositories.
7. Do not alter raw source files.
8. Document important assumptions and transformations.
9. Use agreed naming conventions.
10. Do not introduce schema changes without coordination.
11. Write tests for critical ingestion and transformation operations.
12. Maintain a shared issue tracker.
13. Make all analytical outputs reproducible.
14. Ensure all members understand the end-to-end pipeline.
15. Use the repository's main branch as the authoritative version of database code. Develop and test changes on local SQL Server databases before opening a Pull Request.
16. Create each task branch from the latest main branch, review the Pull Request, and merge it before applying its SQL scripts to the shared database.
17. Record which ordered SQL scripts have been applied to each database. Do not rely on unrecorded changes made directly in SSMS or rerun non-repeatable scripts.
18. Keep credentials and licensed or restricted source files outside Git. A common schema does not imply that every team member has the same source data.

# 14. Technology Stack

## Database

- Microsoft SQL Server for local development and the shared warehouse
- T-SQL scripts for database setup, schema changes, and layer transformations
- SQL Server Management Studio (SSMS) for querying and administration

## Programming and Data Processing

- Python
- Pandas
- SQL Server-compatible database drivers or libraries, selected when ingestion code is implemented

## Data Mining and Statistics

- scikit-learn
- mlxtend
- SciPy
- statsmodels

## Visualization

- Power BI or Streamlit
- Optional frontend and backend API, subject to a later team decision

## Collaboration

- Git
- GitHub
- Markdown Documentation

## Testing

- pytest
- SQL-based validation
- Custom Python validation utilities

The initial implementation will not require Spark or Hadoop unless data profiling demonstrates a clear technical need.

# 15. Repository Structure

```text
brain-Rot/
├── frontend/          # Reserved for a possible frontend
├── backend/
│   └── src/
│       └── apis/      # Reserved for possible APIs
├── sql/
│   ├── setup/         # Shared setup and ordered schema-change scripts
│   ├── bronze/        # Source-specific ingestion SQL
│   ├── silver/        # Cleaning and validation SQL
│   └── gold/          # Analytical marts and views
├── data/              # Local data; contents excluded from Git
├── docs/              # Proposal, source notes, and project documentation
├── .gitignore
└── README.md
```

The reserved directories use `.gitkeep` files until implementation begins. The repository does not require a `notebooks/` directory at this stage. Raw or restricted data, database backups, and credentials must not be committed. Additional folders for tests, dashboards, or analysis code can be added when implementation requires them.

# 16. Project Requirements

## Functional Requirements

**FR-01:** The system shall ingest data from all three approved sources.

**FR-02:** The system shall preserve raw source data and metadata.

**FR-03:** The system shall support repeatable ingestion.

**FR-04:** The system shall provide source-specific cleaning and validation workflows.

**FR-05:** The system shall support within-source relational integration.

**FR-06:** The system shall generate separate analytical Gold marts.

**FR-07:** The system shall support clustering experiments.

**FR-08:** The system shall support Association Rule Mining.

**FR-09:** The system shall support longitudinal analysis where data permits.

**FR-10:** The system shall produce interpretable analytical reports.

## Non-Functional Requirements

- Reproducibility.
- Data integrity.
- Traceability.
- Modularity.
- Maintainability.
- Extensibility.
- Reliable error handling.
- Privacy and licensing compliance.
- Source-specific documentation.
- Appropriate performance for the actual dataset volumes.

# 17. Research Limitations and Scientific Rules

These constraints are mandatory.

**Rule 1 — No Artificial Participant Matching**

Independent participant records must never be linked solely because they share demographic characteristics.

**Rule 2 — No Unjustified Causality**

Associations must not be described as evidence of causation.

**Rule 3 — Brain Rot Is Not a Clinical Label**

The project must operationalize its research concepts using documented measurable variables.

**Rule 4 — Source Populations Must Remain Distinct**

European adolescents, Chinese adults, and UK longitudinal survey participants represent different study populations.

**Rule 5 — Longitudinal Measures Require Verification**

Temporal relationships can be analyzed only where valid repeated variables exist.

**Rule 6 — Source Definitions Take Priority**

No algorithm or AI-generated transformation may redefine an original variable without explicit scientific justification.

**Rule 7 — Missing Data Must Be Documented**

Missing values must not be replaced arbitrarily.

**Rule 8 — Data Access Must Be Authorized**

Restricted survey data must remain within permitted storage and usage environments.

**Rule 9 — Research Findings Must Be Evaluated**

Clusters and association rules must be assessed for validity, stability, and interpretability.

**Rule 10 — Results Must Be Reproducible**

Reported findings must be traceable to source records, transformation code, and analysis configurations.

# 18. Expected Deliverables

The project is expected to deliver:

1. A documented, operational SQL Server Data Warehouse.
2. Three source-specific Bronze ingestion pipelines.
3. Validated Silver datasets.
4. Three primary Gold analytical data marts.
5. Data lineage and quality documentation.
6. Behavioral and cognitive clustering experiments.
7. Association Rule Mining results.
8. Longitudinal loneliness analysis.
9. Cross-study analytical summaries.
10. Data visualization dashboards.
11. Source code and automated tests.
12. Technical documentation.
13. Final academic research report.
14. Final team presentation.

These are target deliverables, not claims of completed work.

# 19. Implementation Roadmap

## Phase 0 — Project Initiation

- Confirm the research scope.
- Assign team responsibilities.
- Review the datasets and licensing.
- Establish shared conventions.
- Initialize the repository and development environment.
- Create the ordered T-SQL setup scripts and use them to initialize each member's local database.
- Configure the shared database and access for the team; local development can proceed while shared access is being finalized.

## Phase 1 — Bronze Layer

- Acquire data.
- Inspect documentation.
- Build raw ingestion pipelines.
- Register metadata.
- Validate loaded records.

## Phase 2 — Silver Layer

- Clean and validate each source.
- Handle missing values.
- Normalize compatible representations.
- Establish documented relationships.
- Perform data quality checks.

## Phase 3 — Gold Layer

- Define analytical marts.
- Engineer features.
- Compute validated metrics.
- Prepare mining datasets.
- Validate analytical outputs.

## Phase 4 — Data Mining

- Conduct exploratory analysis.
- Perform clustering.
- Mine association rules.
- Conduct longitudinal analysis.
- Evaluate and interpret findings.

## Phase 5 — Presentation and Documentation

- Build dashboards.
- Consolidate findings.
- Discuss scientific limitations.
- Prepare the final academic report.
- Deliver the final presentation.

# 20. Current Project Status

As of Version 1.1:

**Agreed Decisions**

- Three primary datasets have been selected.
- The research scope includes digital consumption, cognitive performance, and social isolation.
- Medallion Architecture will be used.
- SQL Server and T-SQL are the selected warehouse database and database language; SSMS is the primary database client.
- Team members develop against local databases initialized from the same repository scripts. Reviewed changes are merged into main before application to the shared database.
- The repository reserves frontend and backend API directories without committing to an application implementation yet.
- A five-member Hybrid Ownership Model has been selected.
- Dataset owners will implement source-specific pipelines.
- Separate Gold marts will be used.
- Cross-source participant matching is prohibited without valid identifiers.

**Pending Verification**

- Final hosting location and network access method for the shared SQL Server database.
- Exact SQL Server edition and version to use consistently across local and shared environments.
- Eurobarometer individual-level microdata availability and format.
- Exact variables and identifiers in all downloaded files.
- Nature repository file organization and data licensing.
- UKHLS access authorization.
- Availability and comparability of social media and loneliness measures in Wave 13 and Wave 14.
- Actual table structures and row counts.
- Final Data Quality thresholds.
- Final analytical feature selection.
- Feasibility of bidirectional temporal analysis.

**Not Yet Implemented**

- Executable database setup and schema-change scripts.
- Shared database deployment and verified team access.
- Ingestion pipelines.
- Silver transformations.
- Gold marts.
- Data Mining experiments.
- Dashboards.

# 21. Instructions for AI Tools and Team Members

This proposal is the authoritative project-context document for planning, implementation, review, and technical assistance.

Any AI assistant or team member working on the project must:

1. Read the project scope and architectural decisions before suggesting implementation changes.
2. Respect the Bronze, Silver, and Gold separation.
3. Preserve source-specific identities and scientific meanings.
4. Never assume undocumented column names or dataset fields.
5. Ask for or inspect actual schemas and codebooks when column-level accuracy is required.
6. Differentiate confirmed requirements from proposed design decisions.
7. Avoid cross-source individual joins without documented linkage.
8. Avoid causal claims from observational associations.
9. Prefer modular, tested, and reproducible code.
10. Explain the effect of proposed code or schema changes on upstream and downstream dependencies.
11. Preserve the order and application history of SQL Server schema-change scripts across local and shared databases.
12. Follow the agreed ownership model.
13. Maintain compatibility with the selected technology stack.
14. Avoid unnecessary technical complexity.
15. Update project documentation when architectural decisions change.

When responding to a project-related question, the assistant should first identify the relevant dataset, layer, component, and team responsibility, then propose a solution consistent with this document.

If a recommendation conflicts with the documented architecture or scientific constraints, the conflict must be clearly explained before suggesting an alternative.

# 22. Project Success Criteria

The project will be considered successful when:

- All accessible approved sources are correctly represented.
- Source-to-warehouse ingestion is verifiable.
- Transformations are reproducible and documented.
- Analytical marts are scientifically valid.
- No artificial participant-level relationships have been introduced.
- Data Mining experiments are evaluated and interpretable.
- Longitudinal claims are supported by actual repeated measurements.
- The system can be explained, tested, and maintained by the team.
- The final report distinguishes observed findings, limitations, and future hypotheses.

# 23. Final Project Vision

The project's intended contribution is a multi-source research-oriented Data Warehouse that connects data engineering practices with Data Mining methods to explore relationships among digital consumption, cognitive performance, and social well-being.

The system will transform heterogeneous research resources into a transparent, governed analytical environment.

Rather than assuming that excessive digital media consumption causes cognitive deterioration or social isolation, the project will investigate measurable associations and temporal patterns, evaluate their consistency, and report findings with clearly defined scientific limitations.

The resulting architecture will also support future expansion with additional longitudinal, behavioral, or cognitive datasets.

---

**End of Master Project Proposal — Version 1.1**
