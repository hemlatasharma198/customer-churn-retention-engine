USE churn_db;

CREATE OR REPLACE VIEW vw_churn_features AS
WITH joined_data AS (
    SELECT
        c.customer_id,
        c.gender,
        c.senior_citizen,
        c.partner,
        c.dependents,
        c.city,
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
        COALESCE(b.total_charges, 0.00) AS total_charges_clean,
        CASE
            WHEN s.tenure_months <= 6 THEN '0-6m'
            WHEN s.tenure_months <= 12 THEN '7-12m'
            WHEN s.tenure_months <= 24 THEN '13-24m'
            ELSE '25m+'
        END AS tenure_bucket,
        (
            CASE WHEN b.online_security = 'Yes' THEN 1 ELSE 0 END +
            CASE WHEN b.tech_support = 'Yes' THEN 1 ELSE 0 END +
            CASE WHEN b.internet_service <> 'No' THEN 1 ELSE 0 END
        ) AS active_service_count,
        ROUND(
            b.monthly_charges - (COALESCE(b.total_charges, 0.00) / NULLIF(s.tenure_months, 0)),
            2
        ) AS charge_drift
    FROM customers c
    JOIN subscriptions s ON c.customer_id = s.customer_id
    JOIN billing_services b ON c.customer_id = b.customer_id
),
cohort_features AS (
    SELECT
        *,
        ROUND(
            AVG(monthly_charges) OVER (PARTITION BY contract_type),
            2
        ) AS contract_avg_monthly_charge,
        ROUND(
            monthly_charges - AVG(monthly_charges) OVER (PARTITION BY contract_type),
            2
        ) AS charge_vs_contract_avg,
        ROUND(
            PERCENT_RANK() OVER (
                PARTITION BY tenure_bucket
                ORDER BY monthly_charges
            ),
            4
        ) AS charge_pct_in_tenure_cohort
    FROM joined_data
)
SELECT *
FROM cohort_features;

-- Sanity check: row count + churn rate by contract type
SELECT
    contract_type,
    COUNT(*) AS total_customers,
    SUM(churn_value) AS churned_customers,
    ROUND(100.0 * AVG(churn_value), 2) AS churn_rate_pct
FROM vw_churn_features
GROUP BY contract_type
ORDER BY churn_rate_pct DESC;
