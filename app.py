import pandas as pd
import streamlit as st

st.set_page_config(page_title="Customer Churn & Retention Simulator", layout="wide")

st.title("Customer Churn Prediction & Retention Strategy Simulator")
st.caption(
    "Backtest on the held-out test split (n = 1,409), using actual outcomes and an assumed save rate. "
    "Logistic Regression PR-AUC 0.6700 vs. "
    "XGBoost PR-AUC 0.6591. "
    "Risk scores rank customers; they are not calibrated probabilities or causal offer uplift."
)

@st.cache_data
def load_scored_data() -> pd.DataFrame:
    return pd.read_csv("artifacts/test_scored.csv")

df = load_scored_data()

st.sidebar.header("Retention Strategy Controls")
threshold = st.sidebar.slider(
    "Churn risk score cutoff", min_value=0.10, max_value=0.90, value=0.50, step=0.05
)
max_capacity = st.sidebar.slider(
    "Max customers contacted (budget cap)",
    min_value=50,
    max_value=len(df),
    value=len(df),
    step=25,
)
offer_cost = st.sidebar.number_input(
    "Retention offer cost per customer (units matching CLTV)",
    min_value=10,
    max_value=2000,
    value=150,
    step=10,
)
save_rate = st.sidebar.slider(
    "Assumed retention success rate among true churners (%)",
    min_value=5,
    max_value=80,
    value=30,
    step=5,
) / 100.0

eligible = df[df["churn_prob"] >= threshold].sort_values("churn_prob", ascending=False)
targeted = eligible.head(max_capacity)

true_churners_targeted = int(targeted["actual_churn"].sum())
saved_cltv = float(
    targeted.loc[targeted["actual_churn"] == 1, "cltv"].sum() * save_rate
)
total_offer_spend = float(len(targeted) * offer_cost)
net_value = saved_cltv - total_offer_spend

tab_sim, tab_drivers, tab_targets = st.tabs(
    ["ROI Simulator", "Model & SHAP Drivers", "Target Segment"]
)

with tab_sim:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Customers Targeted", f"{len(targeted):,}", f"{len(eligible):,} above cutoff")
    c2.metric("Projected CLTV Saved", f"{saved_cltv:,.0f}")
    c3.metric("Total Offer Cost", f"{total_offer_spend:,.0f}")
    c4.metric("Net Value Retained", f"{net_value:,.0f}")

    st.subheader("Threshold Sweep (Under Current Budget Cap)")
    rows = []
    for t in [round(x * 0.05, 2) for x in range(2, 19)]:
        sub = df[df["churn_prob"] >= t].sort_values("churn_prob", ascending=False).head(max_capacity)
        s_cltv = float(sub.loc[sub["actual_churn"] == 1, "cltv"].sum() * save_rate)
        cost = float(len(sub) * offer_cost)
        rows.append({"threshold": t, "net_value": s_cltv - cost, "targeted": len(sub)})
    sweep_df = pd.DataFrame(rows).set_index("threshold")
    st.line_chart(sweep_df["net_value"])
    best_t = sweep_df["net_value"].idxmax()
    st.info(
        f"Best cutoff under current assumptions: **{best_t:.2f}** "
        f"(projected net value: **{sweep_df.loc[best_t, 'net_value']:,.0f}**, "
        f"true churners reached at your slider: **{true_churners_targeted}**)."
    )

with tab_drivers:
    st.subheader("Benchmark Comparison (Held-Out Test Set)")
    st.dataframe(
        pd.DataFrame(
            [
                {"Model": "Logistic Regression (deployed)", "PR-AUC": 0.6700, "ROC-AUC": 0.8502},
                {"Model": "XGBoost (SHAP explainer)", "PR-AUC": 0.6591, "ROC-AUC": 0.8508},
            ]
        ),
        hide_index=True,
        use_container_width=True,
    )
    st.subheader("Top Global Churn Drivers (XGBoost TreeSHAP)")
    st.image("artifacts/shap_summary.png", use_container_width=True)

with tab_targets:
    st.subheader("Highest-Risk Customers Selected for Outreach")
    display_cols = [
        "churn_prob",
        "cltv",
        "contract_type",
        "tenure_months",
        "monthly_charges",
        "charge_drift",
        "payment_method",
        "actual_churn",
    ]
    st.dataframe(
        targeted[display_cols].reset_index(drop=True),
        use_container_width=True,
    )
    st.download_button(
        "Download target list (CSV)",
        data=targeted[display_cols].to_csv(index=False).encode("utf-8"),
        file_name="retention_target_list.csv",
        mime="text/csv",
    )
