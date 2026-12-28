-- Question 5: does the saving depend on the hours I made up
-- The servers that are not always on are used from 10% to 100% of the month
-- and each group pays the cheapest option: by the hour or signed for 1 year

WITH usage_levels AS (
    SELECT used_pct
    FROM (VALUES (10), (20), (30), (40), (50), (60), (70), (80), (90), (100)) AS t (used_pct)
),
prices AS (
    SELECT cloud, use_case, vcpu,
           MAX(CASE WHEN commitment = 'No commitment' THEN usd_hour END) AS free_price,
           MAX(CASE WHEN commitment = '1 year' THEN usd_hour END) AS year_1
    FROM cloud_costs.equal_servers
    WHERE place = 'Spain' AND chip = 'Intel'
    GROUP BY cloud, use_case, vcpu
),
bill AS (
    SELECT p.cloud, u.used_pct,
           SUM(c.servers * 730 * p.free_price) AS today,
           SUM(c.servers * CASE WHEN c.hours_needed = 730 THEN 730 * p.year_1
                                ELSE LEAST(730 * p.year_1, 7.3 * u.used_pct * p.free_price) END) AS best
    FROM cloud_costs.company c
    JOIN prices p ON p.use_case = c.use_case AND p.vcpu = c.vcpu
    CROSS JOIN usage_levels u
    GROUP BY p.cloud, u.used_pct
)
SELECT cloud, used_pct,
       ROUND(today, 0) AS today_usd_month,
       ROUND(best, 0) AS best_usd_month,
       ROUND(100 * (1 - best / today), 1) AS saving_pct
FROM bill
ORDER BY cloud, used_pct;
