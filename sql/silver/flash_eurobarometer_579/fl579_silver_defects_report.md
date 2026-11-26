# FL579 Bronze defects and Silver decisions

Inspected 15 November 2026. Evidence: the two supplied UTF-8 CSV exports, `sql/bronze/flash_eurobarometer_579/table_eb_fl579.sql`, the source column catalog, and the linked Drive folder. The folder displayed country-volume spreadsheets, but no questionnaire or codebook at its top level. The official [European Commission survey entry](https://europa.eu/eurobarometer/surveys/detail/3686) and [GESIS study entry](https://search.gesis.org/research_data/ZA9166?doi=10.4232/1.14818) identify the study; the item-level questionnaire was not retrievable in this environment. Item meanings marked partial in the column rules remain unverified.

## Defects actually observed

| Observation | Youth | Parent | Silver handling |
| --- | ---: | ---: | --- |
| CSV rows / source columns | 26,297 / 168 | 12,737 / 162 | Separate sample tables. |
| Bronze columns defined as nullable `VARCHAR(255)` | 168 | 162 | Typed Silver weights, screen-time quantities, and nationality indicator; retain Bronze. |
| Blank or null `uniqid` | 0 | 0 | Reject if encountered on later loads. |
| Rows in duplicate `uniqid` groups within sample | 0 | 0 | Reject every row in the duplicate group if encountered. |
| Text `DK` in `q2_1_hr`, `q2_2_hr`, `q2_1_min`, `q2_2_min` | 255 / 275 / 726 / 855 | 122 / 120 / 316 / 416 | `TRY_CONVERT` gives `NULL`; log each affected field and raw value. |
| Blank answers (routing still to verify for youth items) | `q6a` and `q7` each 2,702 | `d6e` 11,846; `d6d` 11,582; `d6b` 10,989 | Keep as `NULL`; never reject the row for this reason. |
| `d3a_2` source labels | 1,153 `Mentioned`; 25,144 `Not mentioned` | 485 / 12,252 | Derive one nullable `BIT`; detailed nationality columns stay in Bronze. |

The CSVs export response **labels**, including `Selected` and `Not Selected`, rather than the Stata numeric codes. The questionnaire has not confirmed every item and routing path. The Silver script retains these labels as text for unresolved batteries; it does not apply a blanket binary conversion. The `d3a_2` derivation is supported by the embedded variable label `NATIONALITY: OTHER` and its two documented labels, but its precise questionnaire wording still needs confirmation.

`serialid` is reused across the independent youth and parent samples; it is not a linking identifier. The samples must not be joined at person level. The Bronze DDL contains no persistent source row ordinal, so rejection records include a run-local ordinal plus the full Bronze row as JSON. Run-local ordinals can change on a refresh.

The source CSVs and Bronze DDL were inspected. A live SQL Server Bronze database was not available at `localhost`, so actual loaded Bronze row counts and the Silver execution could not be checked here. Run the validation SQL against the target database after loading Bronze.
