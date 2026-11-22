-- Requêtes analytiques. Chaque bloc commence par "-- name: <nom>".

-- name: monthly_revenue
WITH m AS (
    SELECT d.year, d.month,
           printf('%04d-%02d', d.year, d.month) AS year_month,
           SUM(f.net_revenue) AS revenue,
           COUNT(*)           AS orders
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.date_key
    GROUP BY d.year, d.month
)
SELECT year_month,
       ROUND(revenue, 2) AS revenue,
       orders,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY year_month))
             / LAG(revenue) OVER (ORDER BY year_month), 1) AS mom_growth_pct,
       ROUND(SUM(revenue) OVER (ORDER BY year_month), 2)   AS cumulative_revenue
FROM m
ORDER BY year_month;

-- name: category_performance
SELECT p.category,
       COUNT(*)                           AS orders,
       SUM(f.quantity)                    AS units,
       ROUND(SUM(f.net_revenue), 2)       AS revenue,
       ROUND(100.0 * SUM(f.net_revenue) / SUM(SUM(f.net_revenue)) OVER (), 1) AS revenue_share_pct,
       ROUND(AVG(f.discount) * 100, 1)    AS avg_discount_pct
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.category
ORDER BY revenue DESC;

-- name: channel_performance
SELECT channel,
       COUNT(*)                     AS orders,
       ROUND(SUM(net_revenue), 2)   AS revenue,
       ROUND(AVG(net_revenue), 2)   AS avg_order_value
FROM fact_sales
GROUP BY channel
ORDER BY revenue DESC;

-- name: city_revenue
SELECT c.city,
       COUNT(DISTINCT f.customer_key) AS customers,
       COUNT(*)                       AS orders,
       ROUND(SUM(f.net_revenue), 2)   AS revenue
FROM fact_sales f
JOIN dim_customer c ON c.customer_key = f.customer_key
GROUP BY c.city
ORDER BY revenue DESC;

-- name: top_customers
SELECT RANK() OVER (ORDER BY SUM(f.net_revenue) DESC) AS rank,
       c.customer_name, c.city,
       COUNT(*)                     AS orders,
       ROUND(SUM(f.net_revenue), 2) AS revenue
FROM fact_sales f
JOIN dim_customer c ON c.customer_key = f.customer_key
GROUP BY c.customer_key
ORDER BY rank
LIMIT 10;
