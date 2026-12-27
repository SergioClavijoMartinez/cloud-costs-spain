-- Tables on top of the csv files in S3
-- Change YOUR-BUCKET for the name of your bucket
-- Athena runs one statement at a time

CREATE DATABASE IF NOT EXISTS cloud_costs;

CREATE EXTERNAL TABLE IF NOT EXISTS cloud_costs.aws_servers (
    place string, machine string, vcpu int, memory_gb double,
    price_type string, term string, payment string, unit string, price double
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
LOCATION 's3://YOUR-BUCKET/cloud-costs/aws_servers/'
TBLPROPERTIES ('skip.header.line.count' = '1');

CREATE EXTERNAL TABLE IF NOT EXISTS cloud_costs.azure_servers (
    place string, machine string, price_type string, term string, price double
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
LOCATION 's3://YOUR-BUCKET/cloud-costs/azure_servers/'
TBLPROPERTIES ('skip.header.line.count' = '1');

CREATE EXTERNAL TABLE IF NOT EXISTS cloud_costs.google_servers (
    place string, region string, machine string, vcpu double, memory_gb double,
    usd_hour double, usd_month_1y double, usd_month_3y double
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
LOCATION 's3://YOUR-BUCKET/cloud-costs/google_servers/'
TBLPROPERTIES ('skip.header.line.count' = '1');

CREATE EXTERNAL TABLE IF NOT EXISTS cloud_costs.storage (
    cloud string, place string, usd_gb_month double
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
LOCATION 's3://YOUR-BUCKET/cloud-costs/storage/'
TBLPROPERTIES ('skip.header.line.count' = '1');

CREATE EXTERNAL TABLE IF NOT EXISTS cloud_costs.machine_match (
    use_case string, chip string, vcpu int, memory_gb int, cloud string, machine string
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
LOCATION 's3://YOUR-BUCKET/cloud-costs/machine_match/'
TBLPROPERTIES ('skip.header.line.count' = '1');

CREATE EXTERNAL TABLE IF NOT EXISTS cloud_costs.company (
    workload string, use_case string, vcpu int, servers int, hours_needed int
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
LOCATION 's3://YOUR-BUCKET/cloud-costs/company/'
TBLPROPERTIES ('skip.header.line.count' = '1');
