# Customer Churn Prediction & Retention Strategy Engine

End-to-end churn risk modeling and retention ROI simulation built on the 33-column IBM Telco Customer Churn dataset (`7,043` customers, `26.54%` churn rate).

## Key Findings
| Segment | Churn rate | Comparison |
|---|---|---|
| Month-to-month, first 12 months | 51% | 26.5% overall |
| Electronic check | 45% | 15-19% for other payment methods |
| Fiber optic | 42% | 19% for DSL |
| Internet users without tech support | 42% | 15% with support |

**Recommendation:** test a retention offer on first-year, month-to-month customers, with a control group, before rolling it out. These figures are associations, not proven causes.

## Architecture
1. **Relational MySQL Layer (`sql/01_schema_and_load.sql`, `01_load_to_db.py`)**: Normalized the flat CSV into `customers`, `subscriptions`, and `billing_services`, coerced blank `Total Charges` values to `NULL`, and excluded post-churn leakage fields (`Churn Score`, `Churn Reason`).
2. **SQL Feature Engineering (`sql/02_feature_engineering.sql`)**: A view, read by the notebook, with cohort features using `JOIN`s, CTEs, and window functions (`tenure_bucket`, `charge_drift`, `contract_avg_charge`, and `charge_pct_in_cohort`).
3. **Statistical Testing (`notebooks/01_eda_stats_and_models.ipynb`)**:
   - Chi-square (`contract_type` vs. churn): `chi2 = 1184.60, dof = 2, p = 5.863e-258` (`Month-to-month`: `42.71%`, `One year`: `11.27%`, `Two year`: `2.83%`).
   - Mann-Whitney U (`monthly_charges`): `U = 6003125.5, p = 3.312e-54` (median `79.65` churned vs. `64.43` retained).
4. **Modeling & Explainability (`n = 5,634` train / `1,409` stratified test)**:
   - `LogisticRegression` (deployed scorer): **PR-AUC `0.6700`**, **ROC-AUC `0.8502`**
   - `XGBoost` (SHAP explainer): **PR-AUC `0.6591`**, **ROC-AUC `0.8508`**
   - Top TreeSHAP drivers: contract type (encoded as `contract_avg_charge`, `0.6739`), having no dependents (`0.4840`) and tenure (`0.3600`).
   - `class_weight="balanced"` raises the scores, so they rank risk and are not calibrated probabilities.
5. **Retention Threshold Simulator (`app.py`)**: Backtests a risk-score cutoff, outreach budget cap, offer cost, and assumed save rate against held-out `CLTV`.

> **Modeling note:** Predicted probabilities measure churn *risk*, not causal offer *uplift*; the retention success rate is exposed as an editable assumption slider.
