# Classification delivery evidence

The current design contains **27 comparisons**: three all-youth representations,
three feature blocks (3 / 35 / 42 inputs), and three algorithms. The 62-column
source schema is unchanged; shared youth-answer columns remain necessary in the
expanded and integrated feature blocks.

## Generate and verify

Install the combined project environment once with `python -m pip install -r requirements.txt`.

```powershell
python backend/src/model/final_mart_prediction/testing_evaluation/verify_v2_run.py
python backend/src/model/final_mart_prediction/testing_evaluation/deliverables.py
python scripts/execute_delivery_notebooks.py
```

The evidence builder reads saved per-youth predictions and the verified audit.
It does not fit a model, retune a threshold or replace the held-out split.
The notebook executor runs actual code cells and captures their outputs using
IPython in-process, so a local Jupyter socket service is not required.

## Deliverables

| Item | File/location |
|---|---|
| Input grain, split sizes, class definitions | `v2_run/evidence/dataset_summary.csv`, `target_catalog.csv` |
| Feature meanings, source, unit, missing rule | `v2_run/evidence/model_feature_catalog.csv` |
| All recorded scores and probability metrics | `v2_run/evidence/model_scores.csv` |
| Full per-class precision, recall, F1 and support | `v2_run/evidence/per_class_metrics.csv` |
| Candidate chosen by CV in each representation | `v2_run/evidence/cv_selected_models.csv` |
| Model/feature comparisons | `v2_run/evidence/model_comparison.png` |
| ROC and precision-recall curves | `v2_run/evidence/roc_curves.png`, `pr_curves.png` |
| Paired external-context differences and 95% intervals | `v2_run/evidence/paired_feature_comparisons.csv` |
| Method, rationale, metrics, results and limitations | `v2_run/evidence/report.md`, `report.html` |
| Source and artifact fingerprints | `v2_run/evidence/manifest.json` |
| Executed EDA notebook | `backend/src/eda/final_mart_backup_eda.ipynb` |
| Executed evaluation notebook | `testing_evaluation/model_evaluation.ipynb` |

The frontend links the report, figures, aggregate CSVs and executed notebooks.
ROC-AUC is explicit in the main run report, selected-model evidence table,
comparison CSV and notebook outputs, using a 0-1 scale and the recorded negative
impact event. Reporting it does not change selection by training CV accuracy.
It displays highest observed positive recall within the selected representation
as a descriptive headline, with the associated model/block. CV accuracy remains
the selection criterion. Full class metrics remain in the evaluation artifacts.

Bootstrap intervals use 2,000 paired respondent resamples, seed 42, and compare
integrated minus expanded-youth accuracy. They quantify sampling uncertainty
conditional on the fixed models/test participants, not fresh external validation.
Repeated historical test inspection and independent-source matching remain
limitations. Small differences do not establish a consistent integration benefit.

Numeric literature comparison is explicitly **pending** a verified primary paper
with compatible target/population/split/metrics. The readiness CSV does not invent
paper results. End-to-end raw-to-model Google Colab orchestration and a research
manuscript are separate deliverables; these notebooks document actual EDA and
saved-model evaluation rather than claiming a complete warehouse Colab workflow.
