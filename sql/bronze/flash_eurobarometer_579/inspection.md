# Flash Eurobarometer 579: source inspection

## Bronze catalog and lineage addendum (21 November 2026)

The two CSV exports feed `bronze.eb_fl579_youths` and `bronze.eb_fl579_parents` separately through `load_eb_fl579.sql`; `bronze.load_log.batch_id` records each load. The source-local `uniqid` is the response key; `serialid` is not a cross-sample link. Each file has one response per row. `columns.csv` is the authoritative per-column catalog for original names, embedded labels, answer codes, documented missing codes, and weight scope. The CSV carries readable Stata value labels while the `.dta` holds codes; Silver retains the CSV labels. Parent `sd2` is reported child age, whereas `d1` is parent age. The official questionnaire is still needed for all `partial` rows in `columns.csv`; no battery suffix is interpreted as an item label.

Inspected 15 November 2026. The source inspection below records documentation gaps. Separate table, load, and validation scripts were subsequently requested for local use.

## Source and files

The European Commission's Flash Eurobarometer 579, *Impact of Excessive Screen Time and Social Media on Young People’s Mental Health*, was archived by GESIS as study ZA9166, DOI [10.4232/1.14818](https://doi.org/10.4232/1.14818). GESIS describes a parent survey and an **independently sampled** youth survey, fielded March–April 2026 across the EU 27. The archive release is v1.0.0, dated 7 October 2026. Both inspected files are Stata `.dta` files; their `version` column says `1.0.0 (2026-10-07)`. The [GESIS study entry](https://search.gesis.org/research_data/ZA9166?doi=10.4232/1.14818) and [European Commission survey page](https://europa.eu/eurobarometer/surveys/detail/3686) are the official routes to the codebook/questionnaires. I could not retrieve and verify the actual codebook or questionnaire PDFs from those pages, so the item-level text remains unconfirmed where the Stata labels are incomplete.

GESIS says Eurobarometer data and documentation are available through its catalog, with registration for downloads, and requires a bibliographic citation for published analyses. Its [general access page](https://www.gesis.org/en/data-services/about-the-data-services/standards-and-workflows-data-services/data-access-access) says dataset-specific terms can restrict use or sharing. **The exact license/access category and terms applicable to ZA9166 were not confirmed.** Free download is not a grant to redistribute or load into an unrestricted environment.

| Supplied file | Rows | Actual columns | Size | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| `ZA9166_parents_v1-0-0..dta` | 12,737 | 162 | 4,073,072 bytes | `78250a42349abb8dcb84a2ec3b60cc46f175f0c9ceca466067efb4a3da8a02f2` |
| `ZA9166_youths_v1-0-0..dta` | 26,297 | 168 | 8,347,579 bytes | `e95e74960fed5c2e7b14546889147b6e3a3ed83d4c4bc2266a5fa6876675a960` |

The companion [columns.csv](columns.csv) lists **every actual column in file order**, its embedded Stata variable label, the file's response-value labels, labeled missing codes with observed counts, and any weight scope. A `partial` meaning status means the embedded label only gives a question stem or is truncated, so the exact battery item has not been verified. There are 89 such columns in each file. The CSV does not assign an item meaning from a suffix such as `_1`.

## Unit, identifiers, and joins

One parent row represents one surveyed parent **reporting about a child**; one youth row represents one surveyed young person. Parent responses about a child are not records of youth respondents in the other file. The embedded metadata labels `uniqid` “UNIQUE CASE ID (PROVIDED BY DEMOSCOPY)” and `serialid` “SERIAL CASE ID (PROVIDED BY GESIS).” Both are present and unique within each file, with zero duplicate identifier rows and zero fully duplicate rows. There are no nulls in either ID. Parent and youth `uniqid` sets have **zero overlap**. All 12,737 parent `serialid` values also occur in the youth file, because the serial sequence is reused; joining on it would create false pairs. `studyno`, `doi`, `version`, and `survey` identify the study/release, while `country` and `isocntry` identify geography, not people. No documented cross-file individual linkage identifier was found. No person-level join between these samples is valid on current evidence.

The case IDs could identify rows within their **own** source file if that file is later split into technical parts. This is a potential source-local use, not evidence of longitudinal or parent–child linkage. The official codebook should still be checked for any further identifier restrictions or qualification.

## Missing values and weights

Missingness is **column-specific**. The CSV gives the file's labeled codes and observed counts per column; blank means no missing code is labeled in the embedded value-label table and no Stata system-missing value was observed. Examples include `99 = DK` in screen-time hour/minute fields, `5 = DK` in some opinion items, `9 = Inap.` for routed parent questions, and `998 = DK` / `999 = Refusal` in household-size questions. These numbers are not universal: `9` and `99` may be substantive in other columns. Some youth routed fields use Stata extended missing `.a` / `.b`, with their embedded labels denoting inapplicability or don't know; the CSV preserves those codes and counts. `0 = Not Selected` in multi-select questions is a labeled response, not an assumed missing value. Stata labels with `DK` inside a country name (for Denmark) are not classified as missing.

Both files have the same 12 weight columns. Their embedded labels document scope only: `w1` country results; `w87` EU-27; `w5` EU-6; `w6` EU-9; `w7` EU-10; `w9` EU-12; `w11` EU-15; `w14` EU-25; `w94` NMS-13; `w102` euro zone 21; `w103` non-euro zone 21; and `w100` six largest EU countries. All are populated. `w1` and `w87` are positive for every row; the other scopes contain zeros outside their relevant aggregate. The weighting construction, target populations, and the intended use of each historical aggregate were **not verified** against the methodological documentation. Do not treat the weight names as a basis to pool the independent samples.

## CSV export and local loading

The separately supplied `ZA9166_youths_v1-0-0.csv` and `ZA9166_parents_v1-0-0.csv` were parsed as CSV and checked against the table definitions in `table_eb_fl579.sql`. Their 168 and 162 headers match the table columns exactly, in order. They contain 26,297 and 12,737 data rows respectively, with one unquoted header row, comma delimiters, double-quote quoting, CRLF line endings, and UTF-8 encoding without a BOM. Every row has the header's number of fields, and the longest parsed field is 118 characters, within the existing `VARCHAR(255)` columns. The CSV exports contain **value-label text** for many coded Stata variables (for example `q1_1 = Not Selected`), not the numeric codes in the `.dta` files. Empty CSV fields also occur; no generic numeric missing-code rewrite should be applied to these text exports.

The local scripts create separate parent and youth Bronze tables and load each independently. This does not resolve the earlier documentation gaps: confirm the ZA9166-specific license/access terms, official item wording and routing, weight methodology, and identifier guidance before treating the data as analysis-ready. Do not create a cross-sample foreign key or join.

## Official sources

- [GESIS Flash Eurobarometer release history](https://www.gesis.org/en/eurobarometer-data-service/data-and-documentation/flash-eb)
- [GESIS study overview, ZA9166 row](https://www.gesis.org/en/eurobarometer-data-service/data-and-documentation/flash-eb/study-overview)
- [GESIS ZA9166 study entry / documentation access](https://search.gesis.org/research_data/ZA9166?doi=10.4232/1.14818)
- [European Commission survey page / questionnaire access](https://europa.eu/eurobarometer/surveys/detail/3686)
- [GESIS general data access terms](https://www.gesis.org/en/data-services/about-the-data-services/standards-and-workflows-data-services/data-access-access)
