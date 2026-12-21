-- ============================================================================
-- Zippto Night Owl: 12 Business Questions (SQL - DuckDB / PostgreSQL style)
-- Source table: orders_cleaned (created by notebooks/01_pipeline_and_answers.py)
-- Cost assumptions (cost_sheet.json):
--   gross_margin_on_goods = 0.22
--   packaging_cost_per_order = 7.0
--   night_store_cost_per_store_per_night_inr = 2300.0
--   16 night-enabled stores x 56 nights (2026-09-28 to 2026-11-22) = 2,060,800 INR
-- ============================================================================

-- Q1: Delivered orders after cleaning (all 16 weeks)
SELECT COUNT(*) AS delivered_orders_16w
FROM orders_cleaned
WHERE status = 'DELIVERED';
-- Result: 316,981

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked
SELECT
    city_clean,
    ROUND(SUM(gmv), 2) AS net_gmv_inr
FROM orders_cleaned
WHERE since_launch = TRUE
  AND status IN ('DELIVERED', 'REFUNDED')
GROUP BY city_clean
ORDER BY net_gmv_inr DESC;
-- Result: Bengaluru 32,119,888.75 | Mumbai 29,161,024.59 | Gurugram 17,013,914.02 | Hyderabad 16,812,980.89

-- Q3: Share of orders since launch that are night orders (%)
SELECT
    ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_order_share_pct,
    SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders
FROM orders_cleaned
WHERE since_launch = TRUE
  AND status = 'DELIVERED';
-- Result: 16.89% (29,343 / 173,726)

-- Q4: Average Order Value (GMV) for night and day orders since launch
SELECT
    CASE WHEN is_night THEN 'Night (00:00-04:00 IST)' ELSE 'Day (04:00-24:00 IST)' END AS period,
    ROUND(AVG(gmv), 2) AS aov_inr
FROM orders_cleaned
WHERE since_launch = TRUE
  AND status = 'DELIVERED'
GROUP BY is_night;
-- Result: Night 475.08 | Day 575.30

-- Q5: On-time % (delivered within promised minutes) for night and day since launch
SELECT
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
    ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END), 2) AS on_time_pct
FROM orders_cleaned
WHERE since_launch = TRUE
  AND status = 'DELIVERED'
GROUP BY is_night;
-- Result: Night 80.31% | Day 66.58%

-- Q6: Contribution margin per order for night and day since launch
-- (Includes 2,060,800 INR fixed night store cost across 16 stores x 56 nights, incl. 0-order store-nights)
WITH order_margins AS (
    SELECT
        is_night,
        (0.22 * (gmv - discount) + delivery_fee) - rider_cost_per_order - 7.0 AS var_margin
    FROM orders_cleaned
    WHERE since_launch = TRUE
      AND status = 'DELIVERED'
)
SELECT
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
    ROUND(
        CASE
            WHEN is_night THEN (SUM(var_margin) - (16 * 56 * 2300.0)) / COUNT(*)
            ELSE AVG(var_margin)
        END, 2
    ) AS contribution_margin_per_order_inr
FROM order_margins
GROUP BY is_night;
-- Result: Night -21.52 | Day +97.17

-- Q7: City with most negative contribution margin per night order (4 night-enabled stores per city)
WITH night_city_margins AS (
    SELECT
        city_clean,
        COUNT(*) AS night_orders,
        SUM((0.22 * (gmv - discount) + delivery_fee) - rider_cost_per_order - 7.0) AS total_var_margin
    FROM orders_cleaned
    WHERE since_launch = TRUE
      AND status = 'DELIVERED'
      AND is_night = TRUE
    GROUP BY city_clean
)
SELECT
    city_clean,
    night_orders,
    ROUND((total_var_margin - (4 * 56 * 2300.0)) / night_orders, 2) AS night_cm_per_order_inr
FROM night_city_margins
ORDER BY night_cm_per_order_inr ASC;
-- Result: Hyderabad -52.14 | Gurugram -50.65 | Mumbai -9.41 | Bengaluru -1.77

-- Q8: Night repeat rate (% of night customers with 2+ night orders since launch)
WITH customer_night_counts AS (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id) AS night_order_count
    FROM orders_cleaned
    WHERE since_launch = TRUE
      AND status = 'DELIVERED'
      AND is_night = TRUE
    GROUP BY customer_id
)
SELECT
    ROUND(100.0 * AVG(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END), 2) AS night_repeat_rate_pct
FROM customer_night_counts;
-- Result: 85.72%

-- Q9: Refund rate (refunded GMV as % of delivered GMV) for night and day since launch
SELECT
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
    ROUND(
        100.0 * ABS(SUM(CASE WHEN status = 'REFUNDED' THEN gmv ELSE 0 END))
        / NULLIF(SUM(CASE WHEN status = 'DELIVERED' THEN gmv ELSE 0 END), 0),
        2
    ) AS refund_rate_pct
FROM orders_cleaned
WHERE since_launch = TRUE
GROUP BY is_night;
-- Result: Night 3.71% | Day 1.66%

-- Q10: Duplicate order rows removed
-- Computed in M1 audit: 340,249 raw rows - 336,547 after deduplicating on (order_id, status) = 3,702 removed

-- Q11: Raw rows with timestamps stamped in UTC (legacy_pos)
-- Computed on raw orders.csv BEFORE deduplication: WHERE source_system = 'legacy_pos' -> 102,224 rows

-- Q12: Experiment — night orders per assigned user (free_delivery vs control) and % lift
WITH assigned_users AS (
    SELECT experiment_group, COUNT(DISTINCT customer_id) AS users
    FROM experiment_assignment
    GROUP BY experiment_group
),
night_orders_by_group AS (
    SELECT experiment_group, COUNT(DISTINCT order_id) AS night_orders
    FROM orders_cleaned
    WHERE since_launch = TRUE
      AND status = 'DELIVERED'
      AND is_night = TRUE
      AND experiment_group IN ('free_delivery', 'control')
    GROUP BY experiment_group
)
SELECT
    a.experiment_group,
    a.users,
    n.night_orders,
    ROUND(1.0 * n.night_orders / a.users, 4) AS night_orders_per_user
FROM assigned_users a
JOIN night_orders_by_group n USING (experiment_group);
-- Result: free_delivery 0.7467 | control 0.6501 | Lift: +14.85% (Welch t = 6.39, p = 1.66e-10)
