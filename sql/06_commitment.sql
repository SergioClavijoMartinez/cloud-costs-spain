-- Question 3: when is it worth signing for 1 or 3 years
-- With a commitment you pay every hour, used or not
-- So it only pays off if the server is on more than this many hours a week

WITH prices AS (
    SELECT cloud, chip, machine,
           MAX(CASE WHEN commitment = 'No commitment' THEN usd_hour END) AS free_price,
           MAX(CASE WHEN commitment = '1 year' THEN usd_hour END) AS year_1,
           MAX(CASE WHEN commitment = '3 years' THEN usd_hour END) AS year_3
    FROM cloud_costs.equal_servers
    WHERE place = 'Spain'
    GROUP BY cloud, chip, machine
)
SELECT cloud, chip,
       ROUND(100 * (1 - AVG(year_1 / free_price)), 1) AS saving_1y_pct,
       ROUND(100 * (1 - AVG(year_3 / free_price)), 1) AS saving_3y_pct,
       ROUND(168 * AVG(year_1 / free_price), 0) AS min_hours_week_1y,
       ROUND(168 * AVG(year_3 / free_price), 0) AS min_hours_week_3y
FROM prices
GROUP BY cloud, chip
ORDER BY cloud, chip;
