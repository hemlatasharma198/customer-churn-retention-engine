USE churn_db;

CREATE OR REPLACE VIEW vw_churn_features AS
WITH base_features AS (
    SELECT
        c.customer_id,
        c.gender,
        c.senior_citizen,
        c.partner,
        c.dependents,
        s.tenure_months,
        s.contract_type,
        s.paperless_billing,
        s.payment_method,
        s.churn_value,
        s.cltv,
        b.internet_service,
        b.online_security,
        b.tech_support,
        b.monthly_charges,
        b.total_charges,
        CASE
            WHEN s.tenure_months <= 6 THEN '0-6m'
            WHEN s.tenure_months <= 24 THEN '7-24m'
            ELSE '25m+'
        END AS tenure_bucket,
        ROUND(
            b.monthly_charges - (b.total_charges / NULLIF(s.tenure_months, 0)),
            2
        ) AS charge_drift
    FROM customers c
    JOIN subscriptions s ON c.customer_id = s.customer_id
    JOIN billing_services b ON c.customer_id = b.customer_id
)
SELECT
    *,
    AVG(monthly_charges) OVER (PARTITION BY contract_type) AS contract_avg_charge,
    PERCENT_RANK() OVER (
        PARTITION BY tenure_bucket
        ORDER BY monthly_charges
    ) AS charge_pct_in_cohort
FROM base_features;

-- Sanity check: row count and churn rate by contract type
SELECT
    contract_type,
    COUNT(*) AS total_customers,
    SUM(churn_value) AS churned_customers,
    ROUND(100.0 * AVG(churn_value), 2) AS churn_rate_pct
FROM vw_churn_features
GROUP BY contract_type
ORDER BY churn_rate_pct DESC;
