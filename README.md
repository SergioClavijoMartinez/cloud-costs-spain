# What does the cloud cost in Spain, and how much can a company save?

A personal project, done outside university. AWS, Azure and Google have data centres in Spain, so I took their public price lists (more than 70,000 prices, December 2026) to answer three questions with real numbers:

1. Which cloud is cheaper for the same server?
2. Is it more expensive to keep the servers in Spain?
3. When is it worth signing for 1 or 3 years?

## What I found

**1. No cloud is always the cheapest, it depends on the commitment.** Price per month in Spain of a normal Intel server (4 cores, 16 GB):

| | No commitment | 1 year | 3 years |
|---|---|---|---|
| AWS | $164 | $109 | $74 |
| Azure | $164 | $102 | **$64** |
| Google | **$156** | **$98** | $70 |

With Arm chips Azure wins in every case: the same size costs $115 without commitment, against $146 in AWS and $155 in Google.

**2. Being in Spain is not a luxury.** In AWS and Azure it costs about the same as Ireland and 6-7% less than Germany. In Google it costs the same as Germany and 7% more than Belgium. The United States is still cheaper.

![Spain against other regions](figures/spain_vs_others.png)

**3. A commitment only pays off if the server is almost always on.** One year saves between 34% and 41%, but you pay every hour, used or not. With 1 year, a server that is on less than about 100 hours a week (of 168) is cheaper without commitment and switched off the rest of the time. With 3 years the limit is between 65 and 75 hours, but you are tied for longer.

The Power BI dashboard lets you change the region, the type of server, the size and the chip:

![Power BI dashboard](figures/dashboard.png)

## In a real bill

I made up a medium company with 30 servers: web, databases, night processes and development. This is what happens if it improves step by step:

![Bill of the company](figures/company_bill.png)

The company can pay less than half, and **the biggest saving is free: switching off what nobody is using**. Arm chips are not always the answer: they save money in Azure and AWS, but not in Google.

These numbers depend on the company, so there is a calculator to try others: [cloud_cost_calculator.xlsx](excel/cloud_cost_calculator.xlsx).

## How it is done

```
prices of AWS, Azure and Google  ->  Python  ->  S3 + Athena (SQL)  ->  Excel and Power BI
```

```
├── src/         download and prepare the prices
├── sql/         one file per question
├── excel/       the calculator
├── powerbi/     dashboard, data model and measures
├── data/        tables ready to upload to S3
└── results/     what each query returns
```

The last question, run in Athena:

![Query in Athena](figures/athena.png)

The hard part was making the three clouds comparable. AWS gives the commitments per hour, Azure as the total of the whole period and Google per month. And each one has its own server names, so I matched 30 sizes with the same cores, the same memory and a similar chip.

## How to run it

```bash
pip install -r requirements.txt
python src/04_run_sql.py                  # runs the queries in your computer
```

To use AWS, upload the folders of `data/tables` to S3 and run the files of `sql/` in Athena, in order. To update the prices, run the files of `src/` from 01 to 05.

## Limitations

- They are list prices in dollars, without taxes. Big companies negotiate discounts.
- Only servers and storage. Disks, network traffic and support are not included, and they can weigh a lot.
- Same cores and memory does not mean exactly the same speed.
- The company is invented, so the total saving is an example and not an average.

## Where the data comes from

- [AWS Price List](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/price-changes.html) and [Azure Retail Prices](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices), downloaded on 27 December 2026
- Google prices from the open project [gcosts](https://github.com/Cyclenerd/google-cloud-pricing-cost-calculator) (Apache 2.0), 17 December 2026
