-- Only the servers that are the same in the three clouds
-- This is the table used by the questions, the Excel file and Power BI

CREATE OR REPLACE VIEW cloud_costs.equal_servers AS
SELECT m.use_case, m.chip, m.vcpu, m.memory_gb,
       p.cloud, p.place, p.machine, p.commitment, p.usd_hour
FROM cloud_costs.machine_match m
JOIN cloud_costs.all_prices p
  ON p.cloud = m.cloud AND p.machine = m.machine;
