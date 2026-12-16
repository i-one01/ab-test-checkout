-- 1. Group sizes (sample ratio check input)
SELECT variant, COUNT(*) AS users FROM assignments GROUP BY variant;

-- 2. Primary metric: conversion among users who reached checkout
SELECT a.variant,
       SUM(o.reached_checkout) AS reached,
       SUM(o.converted)        AS converted,
       ROUND(1.0*SUM(o.converted)/SUM(o.reached_checkout),4) AS conv_rate
FROM assignments a JOIN orders o USING(user_id)
GROUP BY a.variant;

-- 3. Guardrails: order value and checkout time
SELECT a.variant, ROUND(AVG(o.order_value),2) AS avg_order_value,
       ROUND(AVG(o.checkout_seconds),1) AS avg_checkout_seconds
FROM assignments a JOIN orders o USING(user_id) GROUP BY a.variant;

-- 4. Outlier-robust order value (drops the planted extreme orders)
SELECT a.variant, ROUND(AVG(o.order_value),2) AS aov_trimmed
FROM assignments a JOIN orders o USING(user_id)
WHERE o.converted=1 AND o.order_value<200 GROUP BY a.variant;

-- 5. Segment breakdown by device
SELECT u.device, a.variant, SUM(o.reached_checkout) AS reached, SUM(o.converted) AS converted,
       ROUND(1.0*SUM(o.converted)/SUM(o.reached_checkout),4) AS conv_rate
FROM assignments a JOIN orders o USING(user_id) JOIN users u USING(user_id)
GROUP BY u.device, a.variant;

-- 6. Daily trend (novelty effect check)
SELECT u.signup_date AS day, a.variant,
       ROUND(1.0*SUM(o.converted)/SUM(o.reached_checkout),4) AS conv_rate
FROM assignments a JOIN orders o USING(user_id) JOIN users u USING(user_id)
GROUP BY day, a.variant ORDER BY day;
-- The z-test, confidence interval and SRM chi-square are computed in build.py from these counts.
