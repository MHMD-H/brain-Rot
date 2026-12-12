# Current V2 Q7 classification

The canonical results are in [FINAL_ANALYSIS_V2.md](../../../../docs/FINAL_ANALYSIS_V2.md).
The model workflow uses the complete 62-column V2 export, binary Q7 and three
representations of the same eligible youth population.

| Representation | Rows | Youths | Meaning |
|---|---:|---:|---|
| `all_scenarios` | 15,161 | 6,579 | All eligible source scenarios |
| `all_youth` | 6,579 | 6,579 | Stable youth fields plus distinct-unit external means |
| `all_youth_single_scenario` | 6,579 | 6,579 | One intact fixed-seed source scenario per youth |

Three feature sets contain 3, 35 and 42 input fields. Ordinal Logistic,
XGBoost and CatBoost produce 27 comparisons. All share the same 5,262 training
and 1,317 test youths. CV selects parameters by youth-level accuracy, with Macro-F1
as tie-break; the maximum observed test score is not a selection rule.

## Reproduce

```powershell
python backend/src/model/final_mart_prediction/training/train_final_mart_v2.py --catboost-cpu
python backend/src/model/final_mart_prediction/testing_evaluation/verify_v2_run.py
```

The default input is `C:\Users\moham_f78sqay\Desktop\converted\final-mart-V2.csv`;
override it with `--input`. XGBoost requests CUDA; CatBoost uses CPU in the
recorded configuration. `--cpu` uses CPU for both. `--resume` continues matching
input/configuration results. Restrict `--cohorts`, `--algorithms` or `--feature-sets`
only with a separate `--output` directory for partial exploratory runs.

## Files

| Location | Responsibility |
|---|---|
| `config.py` | Shared keys, source-column prefix, numeric context fields and seed |
| `data.py` | Read-only input validation and audit |
| `ordinal.py` | Saved-pipeline-compatible cumulative-logit estimator |
| `preprocessing/` | V2 schema, cohort, aggregation/selection, split, feature blocks and fold-local transformers |
| `training/estimators.py` | Current estimator builders, target encoding and frozen grids |
| `training/train_final_mart_v2.py` | CV, fitting, artifact saving and evaluation |
| `testing_evaluation/v2_evaluation.py` | Per-youth probability aggregation, metrics and reports |
| `testing_evaluation/verify_v2_run.py` | Saved-model and prepared-dataset acceptance checks |
| `tests/` | Current split, aggregation, selection and preprocessing regressions |

Only `testing_evaluation/v2_run/` is the active generated model output. It contains
the audit, shared assignments, three private prepared CSVs, 27 fitted pipelines,
27 prediction files, comparison CSV and reports. Keep these outside Git. The
frontend reads these exact files and never retrains them. Historical model folders,
duplicate preprocessing and older trainer/report entry points have been removed.

The original 55-column **prefix definition** remains in `feature_contract.py`
because it defines the order of the current 62-column export. It is schema
metadata, not an obsolete executable workflow.

See [the exact preprocessing protocol](preprocessing/V2_PROTOCOL.md) for missing
values, row selection and limitations. Q7 is perceived impact, not diagnosis;
external group summaries are not observations of the same individual.

Delivery evidence, figures, metrics and executed notebooks are documented in
[the evaluation guide](testing_evaluation/README.md).
