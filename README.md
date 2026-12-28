# What does the cloud cost in Spain, and how much can a company save?

A personal project, done outside university. AWS, Azure and Google have data centres in Spain, so I took their public price lists (more than 70,000 prices, December 2026) to answer four questions with real numbers:

1. Which cloud is cheaper for the same server?
2. Is it more expensive to keep the servers in Spain?
3. When is it worth signing for 1 or 3 years?
4. How much can a company save, and does it depend on the company?

## What I found

**1. No cloud is always the cheapest, it depends on the commitment.** Price per month in Spain of a normal Intel server (4 vCPU, 16 GB):

| | No commitment | 1 year | 3 years |
|---|---|---|---|
| AWS | $164 | $109 | $74 |
| Azure | $164 | $102 | **$64** |
| Google | **$156** | **$98** | $70 |

With Arm chips Azure wins in every case: the same size costs $115 without commitment, against $146 in AWS and $155 in Google. And in Arm each vCPU is a full core, while in Intel it is usually half of one, so the difference is even bigger than it looks.

I compare Intel and Arm. There are also AMD servers and the "flex" ones of AWS, so I checked if the answer changes with the cheapest of each cloud:

| | No commitment | 1 year | 3 years |
|---|---|---|---|
| AWS | $156 | $103 | $71 |
| Azure | $155 | $92 | **$59** |
| Google | **$136** | **$86** | $61 |

The winners are the same, but Google wins by more without commitment and with 1 year.

**2. Being in Spain is not a luxury.** In AWS and Azure it costs about the same as Ireland and 6-7% less than Germany. In Google it costs the same as Germany and 7% more than Belgium. The United States is still cheaper.

![Spain against other regions](figures/spain_vs_others.png)

In France, Google only has the 15 Intel servers in the list, not the 15 Arm ones.

**3. A commitment only pays off if the server is almost always on.** One year saves between 34% and 41%, but you pay every hour, used or not. With 1 year, it pays off if the server is on more than 99-111 hours a week (of 168), depending on the cloud and the chip. Below that it is cheaper without commitment, and switching the server off the rest of the time. With 3 years the limit is between 64 and 76 hours, but you are tied for longer.

The Power BI dashboard lets you change the region, the type of server, the size and the chip:

![Power BI dashboard](figures/dashboard.png)

## How much can a company save

I made up a medium company with 30 servers: web, databases, night processes and development. This is what happens if it improves step by step:

![Bill of the company](figures/company_bill.png)

This company can pay less than half. Only switching off what nobody is using already saves 38%, and it is free. Arm chips are not always the answer: they save money in Azure and AWS, but in Google the bill goes up by $35 a month, so there I would skip that step.

**But my company is a good case.** I chose the hours, so I tested the result in two ways: changing those hours, and inventing 5,000 random companies.

![Saving of other companies](figures/other_companies.png)

- **The company in the middle saves between 42% and 45%**, depending on the cloud, not 55%. In 9 of every 10 cases it is between 35% and 53%.
- It depends on how I invent them: between 20% and 90% of their servers are always on. In the ones with more than 80% always on, the saving is between 36% and 40%.
- Even if nothing can be switched off, signing for 1 year already saves between 34% and 38% with Intel servers.

To try your own numbers there is a calculator: [cloud_cost_calculator.xlsx](excel/cloud_cost_calculator.xlsx). It has the prices of December 2026 and it does not update alone.

## How it is done

```
prices of AWS, Azure and Google  ->  Python  ->  S3 + Athena (SQL)  ->  Excel and Power BI
```

```
├── src/         download and prepare the prices
├── sql/         one file per question
├── excel/       the calculator
├── powerbi/     dashboard, data model and measures
├── data/        tables ready to upload to S3, and the prices of each month
├── results/     what each query returns
└── tests/       checks of the results, some calculated again in another way
```

The bill of the company, run in Athena:

![Query in Athena](figures/athena.png)

The hard part was making the three clouds comparable. AWS gives the commitments per hour, Azure as the total of the whole period and Google per month. And each one has its own server names, so I matched 30 sizes with the same vCPU, the same memory and a similar chip.

## How to run it

```bash
pip install -r requirements.txt
python src/04_run_sql.py                  # runs the queries in your computer
```

To use AWS, upload the folders of `data/tables` to S3 and run the files of `sql/` in Athena, in order. To update the prices, run the files of `src/` from 01 to 06.

Prices change, so GitHub downloads them again every month and saves them in [data/history](data/history). The numbers of this page are the ones of December 2026.

## Limitations

- They are list prices in dollars, without taxes. Big companies negotiate discounts.
- Only servers and storage. Disks, network traffic and support are not included, and they can weigh a lot.
- Same vCPU and memory does not mean the same speed, above all between Intel and Arm. The Intel server of AWS (m7i) is also one generation older: the new one (m8i) has no price with commitment in the list.
- The 30 servers are really 6 types in 5 sizes. The price per vCPU is almost the same in all the sizes, so they are not 30 different tests.
- The companies are invented, also the random ones. They are compared with paying for everything all day, and many real companies already switch some things off.

## Where the data comes from

- [AWS Price List](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/price-changes.html) and [Azure Retail Prices](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices), downloaded on 27 December 2026
- Google prices from the open project [gcosts](https://github.com/Cyclenerd/google-cloud-pricing-cost-calculator) (Apache 2.0), 17 December 2026
