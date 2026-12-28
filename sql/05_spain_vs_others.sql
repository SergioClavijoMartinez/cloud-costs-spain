-- Question 2: is it more expensive to keep the servers in Spain
-- Each server is compared with itself in the other places
-- The + 0.0 at the end only avoids a "-0.0" after rounding

WITH spain AS (
    SELECT cloud, machine, usd_hour AS usd_spain
    FROM cloud_costs.equal_servers
    WHERE place = 'Spain' AND commitment = 'No commitment'
)
SELECT o.cloud, o.place,
       COUNT(*) AS servers_compared,
       ROUND(100 * (AVG(s.usd_spain / o.usd_hour) - 1), 1) + 0.0 AS spain_pct_more
FROM cloud_costs.equal_servers o
JOIN spain s ON s.cloud = o.cloud AND s.machine = o.machine
WHERE o.place <> 'Spain' AND o.commitment = 'No commitment'
GROUP BY o.cloud, o.place
ORDER BY o.cloud, spain_pct_more;
