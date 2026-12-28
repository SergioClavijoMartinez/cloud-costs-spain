-- Question 4: how much can a company save, step by step, in Spain
--   0  everything on all day, Intel servers, no commitment
--   1  switch off what is not being used
--   2  sign 1 year for what is always on
--   3  move the web servers to Arm chips (in Google the bill goes up a bit,
--      it is kept to see the difference between the clouds)

WITH prices AS (
    SELECT cloud, use_case, vcpu,
           MAX(CASE WHEN chip = 'Intel' AND commitment = 'No commitment' THEN usd_hour END) AS intel_free,
           MAX(CASE WHEN chip = 'Intel' AND commitment = '1 year' THEN usd_hour END) AS intel_1y,
           MAX(CASE WHEN chip = 'Arm' AND commitment = '1 year' THEN usd_hour END) AS arm_1y
    FROM cloud_costs.equal_servers
    WHERE place = 'Spain'
    GROUP BY cloud, use_case, vcpu
),
steps AS (
    SELECT p.cloud, c.workload,
           c.servers * 730 * p.intel_free AS step_0,
           c.servers * c.hours_needed * p.intel_free AS step_1,
           c.servers * CASE WHEN c.hours_needed = 730 THEN 730 * p.intel_1y
                            ELSE c.hours_needed * p.intel_free END AS step_2,
           c.servers * CASE WHEN c.workload = 'Web and apps' THEN 730 * p.arm_1y
                            WHEN c.hours_needed = 730 THEN 730 * p.intel_1y
                            ELSE c.hours_needed * p.intel_free END AS step_3
    FROM cloud_costs.company c
    JOIN prices p ON p.use_case = c.use_case AND p.vcpu = c.vcpu
)
SELECT cloud,
       ROUND(SUM(step_0), 0) AS start_usd_month,
       ROUND(SUM(step_1), 0) AS switch_off,
       ROUND(SUM(step_2), 0) AS plus_1_year,
       ROUND(SUM(step_3), 0) AS plus_arm,
       ROUND(100 * (1 - SUM(step_3) / SUM(step_0)), 1) AS total_saving_pct
FROM steps
GROUP BY cloud
ORDER BY cloud;
