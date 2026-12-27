-- One single list of prices, always in dollars per hour
-- Each cloud publishes them in a different way:
--   AWS     price per hour, in on demand and in the plans without upfront payment
--   Azure   the plans come as the total for the whole period
--   Google  the plans come as a price per month (730 hours)

CREATE OR REPLACE VIEW cloud_costs.all_prices AS

SELECT 'AWS' AS cloud, place, machine,
       CASE WHEN price_type = 'OnDemand' THEN 'No commitment'
            WHEN term = '1yr' THEN '1 year'
            ELSE '3 years' END AS commitment,
       price AS usd_hour
FROM cloud_costs.aws_servers
WHERE unit = 'Hrs'
  AND (price_type = 'OnDemand' OR payment = 'No Upfront')
  AND price > 0

UNION ALL

SELECT 'Azure', place, machine,
       CASE WHEN price_type = 'Consumption' THEN 'No commitment'
            WHEN term = '1 Year' THEN '1 year'
            ELSE '3 years' END,
       CASE WHEN price_type = 'Consumption' THEN price
            WHEN term = '1 Year' THEN price / 8760
            ELSE price / 26280 END
FROM cloud_costs.azure_servers
WHERE price > 0

UNION ALL

SELECT 'Google', place, machine, 'No commitment', usd_hour
FROM cloud_costs.google_servers
WHERE usd_hour > 0

UNION ALL

SELECT 'Google', place, machine, '1 year', usd_month_1y / 730
FROM cloud_costs.google_servers
WHERE usd_month_1y > 0

UNION ALL

SELECT 'Google', place, machine, '3 years', usd_month_3y / 730
FROM cloud_costs.google_servers
WHERE usd_month_3y > 0;
