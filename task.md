# Current Brain Rot delivery

Work on `factor`. Preserve unrelated team edits, source files, references and
the verified current V2 run. Current requirements and remaining acceptance gates
are in [the delivery matrix](sql/docs/DELIVERABLES.md); source documentation is
indexed by [WAREHOUSE_INDEX.md](docs/WAREHOUSE_INDEX.md).

## Scope and analytical contract

- Five independent sources: FL579 youth, FL579 parents, UKHLS, Mendeley cognition,
  and the interruption experiment. No verified cross-source person key exists.
- SQL uses `[main-db]`. Bronze/Silver/Gold source contracts, code mappings,
  semantic definitions and lineage stay beside each dataset's layer scripts.
- Complete V2 export: 62 columns, 23,553 scenario rows and 10,047 youths.
- Seven additions cover study, messaging, video, gaming, school-day/weekend
  total screen time and their signed difference. Original source fields remain.
- Binary Q7: positive original 1/2, negative 4/5; neutral/missing excluded from
  supervised fitting but visible in descriptive EDA. This is perception, not a
  clinical outcome or evidence of causation.
- Eligible population: 6,579 youths / 15,161 scenarios. All three representations
  include complete/incomplete linkage and share the same train/test/CV IDs.

## Completed workflow

- [x] Validate complete V2 source order, ranges, source-key consistency, match flags and screen-time difference.
- [x] Generate source-aware V2 EDA, CSV tables, PNG charts and a runnable notebook.
- [x] Compare all scenarios, distinct-unit group means, and one intact scenario per youth selected by a target-independent fixed-seed hash.
- [x] Use three feature sets (3/35/42), fold-local median/encoding, and ordinal-only scaling/spline.
- [x] Retain all 27 fitted comparisons across Ordinal Logistic, XGBoost and CatBoost; select parameters inside training CV.
- [x] Verify all saved model predictions/metrics, prepared datasets, shared assignments and unchanged source fingerprint.
- [x] Connect all four Streamlit pages and local-model evidence to current V2 artifacts.
- [x] Support all new activity inputs and derive weekend difference consistently for hypothetical inference.
- [x] Remove superseded model/EDA/preprocessing archives, old fitted outputs, duplicate report/loader entry points and unused placeholders.
- [x] Isolate the identical estimator builders/grids in `training/estimators.py`; keep existing fitted results unchanged.
- [x] Complete 16 current-workflow tests and verify all 27 saved predictions/metrics; documentation links checked after cleanup.

## Reproduce

```powershell
python backend/src/eda/final_mart_v2_eda.py
python backend/src/model/final_mart_prediction/training/train_final_mart_v2.py --catboost-cpu
python backend/src/model/final_mart_prediction/testing_evaluation/verify_v2_run.py
python scripts/check_warehouse_docs.py
.\frontend\run.ps1
```

Canonical model results: [FINAL_ANALYSIS_V2.md](docs/FINAL_ANALYSIS_V2.md).
Source paths can be passed explicitly; private exports and fitted artifacts remain
local. The frontend reads saved pipelines and never fits preprocessing or models.

## Current delivery evidence

- [x] Keep only the approved 3/35/42 feature blocks and their 27 saved comparisons.
- [x] Remove retired experiment weights, predictions, audit entries and documentation.
- [x] Save actual execution outputs in the EDA and evaluation notebooks.
- [x] Generate PNG comparisons, ROC/PR, feature/target catalogs, full metrics and paired uncertainty tables from saved predictions without fitting.
- [x] Link reports/figures/CSVs/notebooks from EDA and Machine Learning pages.
- [x] Display highest observed positive recall beside the headline counts, label its model/block, and omit negative recall from the visible comparison table.
- [x] Finish 16 current-workflow tests, 27-model verification, executed notebook/output checks and documentation integrity.

## Remaining external checks

- [ ] Archive live SQL deployment/validation evidence; a verified CSV is separate from live database reconciliation.
- [ ] Resolve incomplete battery labels and Mendeley source/coding assumptions before stronger interpretations.
- [ ] Verify a live local-model answer on the user's runtime; tool-side loopback requests timed out, so no successful live response is claimed.
- [ ] Complete device/browser presentation checks. The four-page AppTest/inference suite is separate from a full device review.
- [ ] Supply literal full raw Sparse Union and end-to-end Colab orchestration if required by the professor; do not claim these are completed.

The research manuscript and original academic references are preserved as source
materials. No AI-authored manuscript text is part of this implementation cleanup.
