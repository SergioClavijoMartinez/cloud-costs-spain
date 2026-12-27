-- Question 1: which cloud is cheaper in Spain for the same server
-- Servers of 4 cores, the other sizes cost the same per core

WITH ranking AS (
    SELECT use_case, chip, commitment, cloud, machine, usd_hour * 730 AS usd_month,
           ROW_NUMBER() OVER (PARTITION BY use_case, chip, commitment ORDER BY usd_hour) AS pos,
           usd_hour / MIN(usd_hour) OVER (PARTITION BY use_case, chip, commitment) - 1 AS extra
    FROM cloud_costs.equal_servers
    WHERE place = 'Spain' AND vcpu = 4
)
SELECT use_case, chip, commitment, pos, cloud, machine,
       ROUND(usd_month, 1) AS usd_month,
       ROUND(100 * extra, 1) AS pct_over_cheapest
FROM ranking
ORDER BY use_case, chip, commitment, pos;
