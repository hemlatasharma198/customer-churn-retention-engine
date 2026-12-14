CREATE DATABASE IF NOT EXISTS churn_db;
USE churn_db;

CREATE TABLE IF NOT EXISTS customers (
    customer_id    VARCHAR(20) PRIMARY KEY,
    gender         VARCHAR(10),
    senior_citizen VARCHAR(5),
    partner        VARCHAR(5),
    dependents     VARCHAR(5),
    city           VARCHAR(100),
    zip_code       INT
);

CREATE TABLE IF NOT EXISTS subscriptions (
    customer_id       VARCHAR(20) PRIMARY KEY,
    tenure_months     INT,
    contract_type     VARCHAR(20),
    paperless_billing VARCHAR(5),
    payment_method    VARCHAR(40),
    churn_value       TINYINT,
    cltv              INT,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE IF NOT EXISTS billing_services (
    customer_id      VARCHAR(20) PRIMARY KEY,
    internet_service VARCHAR(20),
    online_security  VARCHAR(30),
    tech_support     VARCHAR(30),
    monthly_charges  DOUBLE,
    total_charges    DOUBLE,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);
