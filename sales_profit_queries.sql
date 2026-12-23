-- Sales & Profit Analysis — Sample Superstore
-- BigQuery-compatible SQL corresponding to analysis.py.
--
-- Replace `your_project.your_dataset.superstore_order_lines` with the cleaned
-- order-line table after loading the downloaded CSV. Expected columns:
-- row_id, order_id, order_date, ship_date, ship_mode, customer_id,
-- customer_name, segment, country, city, state, postal_code, region,
-- product_id, category, sub_category, product_name, sales, quantity,
-- discount, profit.
--
-- Project directed by Jaziba Luqman. Raw data is not redistributed
-- in the project package because the public mirror licence is unclear.

-- 0) Cleaning view: keep genuine order lines only.
-- The public mirror concatenates Orders + People + Returns; non-order rows
-- have blank sales/order_date/category.
CREATE OR REPLACE VIEW `your_project.your_dataset.superstore_clean` AS
SELECT
  CAST(row_id AS INT64) AS row_id,
  TRIM(order_id) AS order_id,
  DATE(order_date) AS order_date,
  DATE(ship_date) AS ship_date,
  TRIM(ship_mode) AS ship_mode,
  TRIM(customer_id) AS customer_id,
  TRIM(segment) AS segment,
  TRIM(city) AS city,
  TRIM(state) AS state,
  postal_code,
  TRIM(region) AS region,
  TRIM(product_id) AS product_id,
  TRIM(category) AS category,
  TRIM(sub_category) AS sub_category,
  CAST(sales AS FLOAT64) AS sales,
  CAST(quantity AS INT64) AS quantity,
  CAST(discount AS FLOAT64) AS discount,
  CAST(profit AS FLOAT64) AS profit
FROM `your_project.your_dataset.superstore_order_lines`
WHERE sales IS NOT NULL
  AND order_date IS NOT NULL
  AND category IS NOT NULL;

-- 1) Validation block.
SELECT
  COUNT(*) AS order_lines,
  COUNT(DISTINCT order_id) AS distinct_orders,
  COUNT(DISTINCT customer_id) AS distinct_customers,
  MIN(order_date) AS first_order_date,
  MAX(order_date) AS last_order_date,
  COUNTIF(postal_code IS NULL) AS missing_postal_code,
  COUNTIF(sales <= 0) AS sales_le_zero,
  COUNTIF(quantity <= 0) AS quantity_le_zero,
  COUNTIF(discount < 0 OR discount > 1) AS discount_outside_0_1,
  COUNTIF(ship_date < order_date) AS ship_before_order,
  COUNTIF(profit < 0) AS loss_making_lines,
  ROUND(SUM(sales), 2) AS total_sales,
  ROUND(SUM(profit), 2) AS total_profit,
  SAFE_DIVIDE(SUM(profit), SUM(sales)) AS overall_margin
FROM `your_project.your_dataset.superstore_clean`;

-- 2) Exact duplicates and business duplicates excluding row_id.
SELECT
  COUNT(*) - COUNT(DISTINCT TO_JSON_STRING(t)) AS exact_duplicate_rows
FROM `your_project.your_dataset.superstore_clean` AS t;

WITH business_rows AS (
  SELECT * EXCEPT(row_id)
  FROM `your_project.your_dataset.superstore_clean`
)
SELECT
  COUNT(*) - COUNT(DISTINCT TO_JSON_STRING(t)) AS business_duplicate_rows_excl_row_id
FROM business_rows AS t;

-- 3) Reusable summary pattern: category.
SELECT
  category,
  COUNT(*) AS order_lines,
  COUNT(DISTINCT order_id) AS distinct_orders,
  SUM(quantity) AS quantity,
  ROUND(SUM(sales), 2) AS sales,
  ROUND(SUM(profit), 2) AS profit,
  SAFE_DIVIDE(SUM(profit), SUM(sales)) AS profit_margin,
  AVG(discount) AS avg_discount,
  COUNTIF(profit < 0) AS loss_lines,
  SAFE_DIVIDE(COUNTIF(profit < 0), COUNT(*)) AS loss_line_share
FROM `your_project.your_dataset.superstore_clean`
GROUP BY category
ORDER BY profit DESC;

-- 4) Segment summary.
SELECT
  segment,
  COUNT(*) AS order_lines,
  COUNT(DISTINCT order_id) AS distinct_orders,
  ROUND(SUM(sales), 2) AS sales,
  ROUND(SUM(profit), 2) AS profit,
  SAFE_DIVIDE(SUM(profit), SUM(sales)) AS profit_margin,
  AVG(discount) AS avg_discount,
  COUNTIF(profit < 0) AS loss_lines
FROM `your_project.your_dataset.superstore_clean`
GROUP BY segment
ORDER BY profit DESC;

-- 5) Discount-band summary with a CTE.
WITH banded AS (
  SELECT
    *,
    CASE
      WHEN discount = 0 THEN '0%'
      WHEN discount <= 0.10 THEN '1-10%'
      WHEN discount <= 0.20 THEN '11-20%'
      WHEN discount <= 0.30 THEN '21-30%'
      ELSE '31%+'
    END AS discount_band,
    CASE
      WHEN discount = 0 THEN 1
      WHEN discount <= 0.10 THEN 2
      WHEN discount <= 0.20 THEN 3
      WHEN discount <= 0.30 THEN 4
      ELSE 5
    END AS band_order
  FROM `your_project.your_dataset.superstore_clean`
)
SELECT
  discount_band,
  COUNT(*) AS order_lines,
  COUNT(DISTINCT order_id) AS distinct_orders,
  ROUND(SUM(sales), 2) AS sales,
  ROUND(SUM(profit), 2) AS profit,
  SAFE_DIVIDE(SUM(profit), SUM(sales)) AS profit_margin,
  AVG(discount) AS avg_discount,
  COUNTIF(profit < 0) AS loss_lines,
  SAFE_DIVIDE(COUNTIF(profit < 0), COUNT(*)) AS loss_line_share
FROM banded
GROUP BY discount_band, band_order
ORDER BY band_order;

-- 6) Discount threshold check: above 20% vs at most 20%.
SELECT
  CASE WHEN discount > 0.20 THEN 'Above 20%' ELSE '0-20%' END AS discount_group,
  COUNT(*) AS order_lines,
  ROUND(SUM(sales), 2) AS sales,
  ROUND(SUM(profit), 2) AS profit,
  SAFE_DIVIDE(SUM(profit), SUM(sales)) AS profit_margin
FROM `your_project.your_dataset.superstore_clean`
GROUP BY discount_group
ORDER BY discount_group;

-- 7) Sub-category league table, including loss-makers.
SELECT
  category,
  sub_category,
  COUNT(*) AS order_lines,
  COUNT(DISTINCT order_id) AS distinct_orders,
  ROUND(SUM(sales), 2) AS sales,
  ROUND(SUM(profit), 2) AS profit,
  SAFE_DIVIDE(SUM(profit), SUM(sales)) AS profit_margin,
  AVG(discount) AS avg_discount,
  COUNTIF(profit < 0) AS loss_lines,
  SAFE_DIVIDE(COUNTIF(profit < 0), COUNT(*)) AS loss_line_share
FROM `your_project.your_dataset.superstore_clean`
GROUP BY category, sub_category
ORDER BY profit DESC;

-- 8) Loss-making sub-categories only (HAVING).
SELECT
  category,
  sub_category,
  ROUND(SUM(sales), 2) AS sales,
  ROUND(SUM(profit), 2) AS profit,
  SAFE_DIVIDE(SUM(profit), SUM(sales)) AS profit_margin,
  AVG(discount) AS avg_discount
FROM `your_project.your_dataset.superstore_clean`
GROUP BY category, sub_category
HAVING SUM(profit) < 0
ORDER BY profit ASC;

-- 9) Region summary.
SELECT
  region,
  COUNT(*) AS order_lines,
  COUNT(DISTINCT order_id) AS distinct_orders,
  ROUND(SUM(sales), 2) AS sales,
  ROUND(SUM(profit), 2) AS profit,
  SAFE_DIVIDE(SUM(profit), SUM(sales)) AS profit_margin,
  AVG(discount) AS avg_discount,
  COUNTIF(profit < 0) AS loss_lines
FROM `your_project.your_dataset.superstore_clean`
GROUP BY region
ORDER BY profit DESC;

-- 10) Monthly trend with 3-month rolling averages.
WITH monthly AS (
  SELECT
    DATE_TRUNC(order_date, MONTH) AS order_month,
    COUNT(*) AS order_lines,
    COUNT(DISTINCT order_id) AS distinct_orders,
    SUM(sales) AS sales,
    SUM(profit) AS profit,
    AVG(discount) AS avg_discount,
    COUNTIF(profit < 0) AS loss_lines
  FROM `your_project.your_dataset.superstore_clean`
  GROUP BY order_month
)
SELECT
  order_month,
  order_lines,
  distinct_orders,
  ROUND(sales, 2) AS sales,
  ROUND(profit, 2) AS profit,
  SAFE_DIVIDE(profit, sales) AS profit_margin,
  avg_discount,
  loss_lines,
  AVG(sales) OVER (ORDER BY order_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS sales_3m_avg,
  AVG(profit) OVER (ORDER BY order_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS profit_3m_avg
FROM monthly
ORDER BY order_month;

-- 11) Yearly trend and year-on-year change.
WITH yearly AS (
  SELECT
    EXTRACT(YEAR FROM order_date) AS order_year,
    COUNT(*) AS order_lines,
    COUNT(DISTINCT order_id) AS distinct_orders,
    SUM(sales) AS sales,
    SUM(profit) AS profit
  FROM `your_project.your_dataset.superstore_clean`
  GROUP BY order_year
)
SELECT
  order_year,
  order_lines,
  distinct_orders,
  ROUND(sales, 2) AS sales,
  ROUND(profit, 2) AS profit,
  SAFE_DIVIDE(profit, sales) AS profit_margin,
  SAFE_DIVIDE(sales - LAG(sales) OVER (ORDER BY order_year),
              LAG(sales) OVER (ORDER BY order_year)) AS sales_yoy,
  SAFE_DIVIDE(profit - LAG(profit) OVER (ORDER BY order_year),
              LAG(profit) OVER (ORDER BY order_year)) AS profit_yoy
FROM yearly
ORDER BY order_year;

-- 12) Reconciliation: independent groupings must return the same totals.
WITH totals AS (
  SELECT SUM(sales) AS sales, SUM(profit) AS profit
  FROM `your_project.your_dataset.superstore_clean`
),
by_category AS (
  SELECT SUM(sales) AS sales, SUM(profit) AS profit
  FROM (
    SELECT category, SUM(sales) AS sales, SUM(profit) AS profit
    FROM `your_project.your_dataset.superstore_clean`
    GROUP BY category
  )
),
by_discount AS (
  SELECT SUM(sales) AS sales, SUM(profit) AS profit
  FROM (
    SELECT discount, SUM(sales) AS sales, SUM(profit) AS profit
    FROM `your_project.your_dataset.superstore_clean`
    GROUP BY discount
  )
),
by_month AS (
  SELECT SUM(sales) AS sales, SUM(profit) AS profit
  FROM (
    SELECT DATE_TRUNC(order_date, MONTH) AS order_month,
           SUM(sales) AS sales, SUM(profit) AS profit
    FROM `your_project.your_dataset.superstore_clean`
    GROUP BY order_month
  )
)
SELECT
  ROUND(t.sales, 2) AS total_sales,
  ROUND(t.profit, 2) AS total_profit,
  ROUND(c.sales - t.sales, 6) AS category_sales_diff,
  ROUND(c.profit - t.profit, 6) AS category_profit_diff,
  ROUND(d.sales - t.sales, 6) AS discount_sales_diff,
  ROUND(d.profit - t.profit, 6) AS discount_profit_diff,
  ROUND(m.sales - t.sales, 6) AS monthly_sales_diff,
  ROUND(m.profit - t.profit, 6) AS monthly_profit_diff
FROM totals t, by_category c, by_discount d, by_month m;
