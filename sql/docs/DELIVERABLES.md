# Professor deliverables and completion matrix

**Version:** 2026-12-12. **Status labels:** implemented / local_verified / historical / pending_live / missing. This matrix does not convert a missing execution into PASS.

| Required output | Current implementation and evidence | Status / remaining work |
|---|---|---|
| Bronze | Five source-scoped contracts, original field/code catalogs, loaders and validators | implemented; live loads/checks not rerun |
| Silver / curated | Five uniform contracts, transformation catalogs, rejected/NULL policies, age-cohort views | implemented; source identity and uncertain mappings remain explicit |
| Gold | Facts/dimensions/source views and 62-column final mart SQL | implemented; pending_live current deployment and reconciliation |
| Raw: all tables Sparse Union as Data Lake | Source-specific raw tables and UKHLS raw-line preservation | literal full raw Sparse Union missing; age-only UNION is not equivalent |
| Curated CSV | Local Silver source exports | present locally; not raw-to-live proof |
| Lineage | Per-source LINEAGE.md and all-field final lineage CSV | documented; unresolved source/codebook assumptions flagged |
| Gold feature description | All 62 final fields plus physical column/constraint and SQL object inventories | complete documentation of implemented meanings; unverified items labeled |
| Reports sources→Gold, semantic layer, joins/rules | ARCHITECTURE, INTEGRATION, FINAL_MART and per-source eight-section documents | documented in one canonical format |
| Final flat dataset | 62-column SQL view with unchanged V1 prefix and row grain; user export pending | pending_live; no new CSV generated |
| EDA | Source/combined EDA code, report, local notebook, charts and interactive page | implemented / historical outputs; current executed Notebook bundle pending |
| ML / DL / AI model | Three supervised model families and K-Means; V1 reports/artifacts | existing outputs retained; no new-feature training or accuracy claim |
| Interactive BI | Streamlit pages and local LLM integration | implemented; fresh visual/device checks pending |
| Python, SQL, CSV | SQL extension and distributed documentation; no Python enrichment | SQL implemented; execution pending |
| Complete Google Colab script/notebook | EDA notebooks exist, not end-to-end warehouse orchestration | missing as a complete raw-to-model Colab deliverable |
| Paper Draft | New paper exists externally; prior repo draft preserved | not edited; professor announcement excludes draft from final project grading |
| Zotero / IEEE / research literature | Supplied research package includes bibliography exports and manuscript | separate paper checks; no claim of complete compliance |

## Documentation locations

The [navigation index](../../docs/WAREHOUSE_INDEX.md) points to each dataset's docs folder inside Bronze, Silver and Gold. Shared pipeline references live here; source contracts are not duplicated in a centralized bundle. Original source code/rule CSVs remain beside the relevant SQL. Old generated archives and irrelevant duplicate docs were removed.

## Remaining acceptance gates

1. Execute and archive current source and Gold validation outputs on main-db, including new Gold 009 checks and pre/post scenario reconciliation.
2. Verify Mendeley source/publication/license, gender coding and CRT meaning; justify CRT-to-RT group matching or revise the analysis design separately.
3. Resolve partial battery wording/routing before interpreting those selected answers.
4. Validate and capture a named 62-column SQL export after the user runs the warehouse.
5. Provide a truly end-to-end Colab deliverable if required literally; provide full raw Sparse Union or obtain an accepted alternative.
6. Execute final EDA notebooks and frontend checks; any expanded-feature model comparison needs a new leakage-aware training protocol and independent evidence.

No Deep Learning model is mandatory when the required alternative Machine Learning model exists. A score above 90% is not a stated acceptance condition.
