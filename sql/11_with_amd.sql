-- Extra check: does the answer to question 1 change with other chips
-- The comparison uses normal Intel servers, but there are also AMD ones and
-- the "flex" of AWS (cheaper, they do not give all the power all the time)
-- Servers of 4 vCPU and 16 GB in Spain

WITH options AS (
    SELECT cloud, machine, commitment, usd_hour * 730 AS usd_month,
           ROW_NUMBER() OVER (PARTITION BY cloud, commitment ORDER BY usd_hour) AS pos
    FROM cloud_costs.all_prices
    WHERE place = 'Spain'
      AND machine IN ('m7i.xlarge', 'm7i-flex.xlarge', 'm7a.xlarge',
                      'Standard_D4s_v6', 'Standard_D4as_v6',
                      'n4-standard-4', 'n4d-standard-4')
)
SELECT commitment, cloud, machine AS cheapest_machine, ROUND(usd_month, 1) AS usd_month
FROM options
WHERE pos = 1
ORDER BY commitment, usd_month;
