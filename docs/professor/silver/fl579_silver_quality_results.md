# FL579 Silver quality results

## Verified against supplied CSVs

| Check | Youth | Parent |
| --- | ---: | ---: |
| Source rows | 26,297 | 12,737 |
| Distinct nonblank `uniqid` | 26,297 | 12,737 |
| Blank IDs | 0 | 0 |
| Duplicate-ID rows within sample | 0 | 0 |
| Expected accepted / rejected under stated policy | 26,297 / 0 | 12,737 / 0 |
| Non-numeric `DK` screen-time fields to log | 2,111 | 974 |
| `d3a_2` invalid labels observed | 0 | 0 |
| Derived other-nationality `1` / `0` | 1,153 / 25,144 | 485 / 12,252 |

All 330 source columns have a row in [the column rules](fl579_silver_column_rules.csv): 268 project to a Silver column and 62 nationality-detail columns remain only in Bronze. The source CSVs have 168 youth and 162 parent columns, matching the Bronze DDL. The SQL validation script has separate result sets for reconciliation, ID uniqueness, data types and conversion issues, missing answers, and nationality.

## Database execution status

The Silver SQL was **not executed** against a live SQL Server database. `sqlcmd -S localhost -E` could not connect to a SQL Server instance. Consequently, the expected accepted/rejected counts above are source-file predictions, not measured Silver table counts. The transaction, logging, and SQL result sets require execution in the project's SQL Server database.

## Rules awaiting official questionnaire/codebook confirmation

- Exact text, item labels, and routing for source columns with `partial` meaning status in the source catalog.
- Whether each `Selected` / `Not Selected` item may safely become a binary flag; the current Silver retains its label.
- Exact wording and routing of `d3a_2` (other nationality) and treatment of any future unknown labels.
- Weight construction and intended analysis scopes. Weights are typed and preserved, not normalized or pooled.

Run `sql/setup/001_initialize_warehouse.sql`, the existing Bronze table/load scripts, then the three scripts in `sql/silver/flash_eurobarometer_579/` in numeric order in a local SQL Server database. Review `003_validate_silver_fl579.sql` results before using Silver for analysis. Gold is outside this work.
