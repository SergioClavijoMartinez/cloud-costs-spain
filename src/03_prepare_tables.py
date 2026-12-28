# Turns the raw downloads into small tables, the ones that go to S3
# Here we only select and rename, the analysis is done in SQL

from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"
OUT = BASE / "data" / "tables"

PLACES = {"spain": "Spain", "germany": "Germany", "france": "France",
          "uk": "UK", "ireland": "Ireland", "us_east": "US East"}


def read(prefix):
    # one file per place, the place is only in the name of the file
    parts = []
    for tag, place in PLACES.items():
        d = pd.read_csv(RAW / f"{prefix}_{tag}.csv", low_memory=False)
        d.insert(0, "place", place)
        parts.append(d)
    return pd.concat(parts, ignore_index=True)


def save(d, name):
    # Athena reads folders, so each table has its own
    (OUT / name).mkdir(parents=True, exist_ok=True)
    # Windows line endings break the last column in Athena, so they are fixed here
    d.to_csv(OUT / name / f"{name}.csv", index=False, lineterminator="\n")
    print(f"{name}: {len(d):,} rows")


# AWS servers
a = read("aws_servers")
a = a.rename(columns={"Instance Type": "machine", "vCPU": "vcpu", "TermType": "price_type",
                      "LeaseContractLength": "term", "PurchaseOption": "payment",
                      "Unit": "unit", "PricePerUnit": "price"})
a["memory_gb"] = a["Memory"].str.replace(",", "").str.extract(r"([\d.]+)", expand=False).astype(float)
a = a[["place", "machine", "vcpu", "memory_gb", "price_type", "term", "payment", "unit", "price"]]
save(a, "aws_servers")

# Azure servers
# "Cloud Services" is another product that uses the same machine names, so it goes out
z = read("azure_servers")
z = z[~z["productName"].str.contains("Cloud Services")]
z = z[z["armSkuName"].notna() & z["reservationTerm"].fillna("").isin(["", "1 Year", "3 Years"])]
# and if a price has two meters, the main one stays
z = z.sort_values("isPrimaryMeterRegion", ascending=False)
z = z.drop_duplicates(["place", "armSkuName", "type", "reservationTerm"])
z = z.rename(columns={"armSkuName": "machine", "type": "price_type",
                      "reservationTerm": "term", "retailPrice": "price"})
z = z[["place", "machine", "price_type", "term", "price"]].sort_values(["place", "machine", "price_type", "term"])
save(z, "azure_servers")

# Google servers
save(pd.read_csv(RAW / "google_servers.csv"), "google_servers")

# storage, price of the first 50 TB
s3 = read("aws_storage")
s3 = s3[(s3["Volume Type"] == "Standard") & (s3["StartingRange"] == 0)]
blob = read("azure_storage")
blob = blob[(blob["productName"] == "General Block Blob v2") & (blob["meterName"] == "Hot LRS Data Stored")
            & (blob["tierMinimumUnits"] == 0)]
gcs = pd.read_csv(RAW / "google_storage.csv")
storage = pd.concat([
    s3.assign(cloud="AWS", usd_gb_month=s3["PricePerUnit"])[["cloud", "place", "usd_gb_month"]],
    blob.assign(cloud="Azure", usd_gb_month=blob["retailPrice"])[["cloud", "place", "usd_gb_month"]],
    gcs.assign(cloud="Google")[["cloud", "place", "usd_gb_month"]],
]).drop_duplicates()
save(storage, "storage")

# Which server of each cloud is the same as the others
# same vCPU, same memory and a chip of a similar age
# careful: in Intel one vCPU is half a core, in Arm it is a full core
FAMILIES = [
    # use, chip, memory per vCPU, AWS, Azure, Google
    ("General", "Intel", 4, "m7i", "Standard_D{n}s_v6", "n4-standard-{n}"),
    ("Memory", "Intel", 8, "r7i", "Standard_E{n}s_v6", "n4-highmem-{n}"),
    ("Compute", "Intel", 2, "c7i", "Standard_D{n}ls_v6", "n4-highcpu-{n}"),
    ("General", "Arm", 4, "m8g", "Standard_D{n}ps_v6", "c4a-standard-{n}"),
    ("Memory", "Arm", 8, "r8g", "Standard_E{n}ps_v6", "c4a-highmem-{n}"),
    ("Compute", "Arm", 2, "c8g", "Standard_D{n}pls_v6", "c4a-highcpu-{n}"),
]
AWS_SIZE = {2: "large", 4: "xlarge", 8: "2xlarge", 16: "4xlarge", 32: "8xlarge"}

rows = []
for use, chip, ratio, aws, azure, google in FAMILIES:
    for n, size in AWS_SIZE.items():
        for cloud, machine in (("AWS", f"{aws}.{size}"), ("Azure", azure.format(n=n)), ("Google", google.format(n=n))):
            rows.append((use, chip, n, n * ratio, cloud, machine))
save(pd.DataFrame(rows, columns=["use_case", "chip", "vcpu", "memory_gb", "cloud", "machine"]), "machine_match")

# A made up company, medium size, to see the prices in a real bill
# hours_needed is how many hours a month each group is really used (730 is always on)
company = pd.DataFrame([
    ("Web and apps", "General", 4, 10, 730),
    ("Databases", "Memory", 8, 4, 730),
    ("Night processes", "Compute", 16, 4, 240),
    ("Development and tests", "General", 4, 12, 220),
], columns=["workload", "use_case", "vcpu", "servers", "hours_needed"])
save(company, "company")
