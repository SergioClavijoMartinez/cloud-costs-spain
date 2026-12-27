# Downloads the public price lists of AWS and Azure
# No account or key needed, just run it and wait
#
# It keeps only Linux servers and object storage, in 6 regions,
# and leaves the result in data/raw

import csv
import io
import json
import shutil
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent if HERE.name == "src" else HERE
OUT = BASE / "data" / "raw"

AWS_URL = "https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws"
AZURE_URL = "https://prices.azure.com/api/retail/prices"

# same places in both clouds
REGIONS = {
    "Spain": ("eu-south-2", "spaincentral"),
    "Germany": ("eu-central-1", "germanywestcentral"),
    "France": ("eu-west-3", "francecentral"),
    "UK": ("eu-west-2", "uksouth"),
    "Ireland": ("eu-west-1", "northeurope"),
    "US East": ("us-east-1", "eastus"),
}

# columns we keep from the AWS files
AWS_COLS = [
    "SKU", "TermType", "Unit", "PricePerUnit", "Currency", "StartingRange", "EndingRange",
    "LeaseContractLength", "PurchaseOption", "OfferingClass", "Instance Type",
    "Current Generation", "Instance Family", "vCPU", "Memory", "Physical Processor",
    "Processor Architecture", "Storage", "Volume Type", "Storage Class", "usageType",
    "PriceDescription", "EffectiveDate",
]

AZURE_COLS = [
    "armSkuName", "skuName", "productName", "meterName", "type", "reservationTerm",
    "retailPrice", "unitOfMeasure", "currencyCode", "tierMinimumUnits",
    "isPrimaryMeterRegion", "effectiveStartDate", "savings_plan_1y", "savings_plan_3y",
]


def open_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=120)


def save(path, header, rows):
    # first a temporary file, so a half download never looks finished
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    tmp.replace(path)


# ---------- AWS ----------

def keep_server(r):
    # plain Linux, shared machine, nothing pre installed
    return (
        r("Operating System") == "Linux"
        and r("Tenancy") == "Shared"
        and r("CapacityStatus") == "Used"
        and r("Pre Installed S/W") in ("NA", "")
        and r("License Model") in ("No License required", "NA", "")
        and r("MarketOption") in ("OnDemand", "")
        and (r("TermType") == "OnDemand" or r("OfferingClass") == "standard")
    )


def keep_storage(r):
    return r("Product Family") == "Storage" and r("TermType") == "OnDemand"


def aws(service, region, keep, needed):
    # the file is big, so it is read line by line and not stored
    rows, seen, last = [], 0, time.time()
    url = f"{AWS_URL}/{service}/current/{region}/index.csv"
    with open_url(url) as resp:
        size = int(resp.headers.get("Content-Length") or 0)
        reader = csv.reader(io.TextIOWrapper(resp, encoding="utf-8", newline=""))
        header = None
        for line in reader:
            if header is None:
                # the first lines are only information about the file
                if line and line[0] == "SKU":
                    header = {c.lower(): i for i, c in enumerate(line)}
                    missing = [c for c in needed if c.lower() not in header]
                    if missing:
                        raise ValueError(f"AWS changed the file, missing columns {missing}. It has {line}")
                continue
            seen += 1

            def r(col):
                i = header.get(col.lower())
                return line[i] if i is not None and i < len(line) else ""

            if keep(r):
                rows.append([r(c) for c in AWS_COLS])
            if time.time() - last > 5:
                last = time.time()
                total = f" (file of {size / 1e6:.0f} MB)" if size else ""
                print(f"      {seen:,} lines read, {len(rows):,} kept{total}")
        # a cut connection can look like the end of the file
        if size and resp.length:
            raise ConnectionError("the download was cut")
    if not rows:
        raise ValueError(f"nothing left after filtering {seen:,} lines")
    return rows


# ---------- Azure ----------

def azure(filter_text):
    rows, skip = [], 0
    while True:
        q = urllib.parse.urlencode(
            {"api-version": "2023-01-01-preview", "$filter": filter_text, "$skip": skip},
            quote_via=urllib.parse.quote,
        )
        for attempt in range(6):
            try:
                with open_url(f"{AZURE_URL}?{q}") as resp:
                    items = json.load(resp)["Items"]
                break
            except Exception as e:
                # too many requests, wait a bit and try again
                if attempt == 5:
                    raise
                print(f"      waiting ({e})")
                time.sleep(5 * (attempt + 1))
        if not items:
            break
        for it in items:
            name = f"{it.get('productName', '')} {it.get('skuName', '')}"
            if any(x in name for x in ("Windows", "Spot", "Low Priority")):
                continue
            if it.get("type") not in ("Consumption", "Reservation"):
                continue
            plan = {p["term"]: p["retailPrice"] for p in it.get("savingsPlan") or []}
            it["savings_plan_1y"] = plan.get("1 Year", "")
            it["savings_plan_3y"] = plan.get("3 Years", "")
            rows.append([it.get(c, "") for c in AZURE_COLS])
        skip += len(items)
    if not rows:
        raise ValueError("nothing found")
    return rows


# ---------- all together ----------

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = []
    for place, (aws_r, az_r) in REGIONS.items():
        tag = place.lower().replace(" ", "_")
        jobs += [
            (f"azure_servers_{tag}", AZURE_COLS,
             lambda z=az_r: azure(f"serviceName eq 'Virtual Machines' and armRegionName eq '{z}'")),
            (f"azure_storage_{tag}", AZURE_COLS,
             lambda z=az_r: azure(f"serviceName eq 'Storage' and armRegionName eq '{z}' and skuName eq 'Hot LRS'")),
            (f"aws_storage_{tag}", AWS_COLS,
             lambda a=aws_r: aws("AmazonS3", a, keep_storage, ["Product Family", "TermType", "PricePerUnit"])),
            (f"aws_servers_{tag}", AWS_COLS,
             lambda a=aws_r: aws("AmazonEC2", a, keep_server,
                                 ["Operating System", "Tenancy", "CapacityStatus", "Pre Installed S/W",
                                  "Instance Type", "vCPU", "Memory", "PricePerUnit", "OfferingClass"])),
        ]
    # the big ones at the end
    jobs.sort(key=lambda j: (j[0].startswith("aws_servers"), "us_east" in j[0]))

    failed = []
    for n, (name, header, job) in enumerate(jobs, 1):
        path = OUT / f"{name}.csv"
        print(f"[{n}/{len(jobs)}] {name}")
        if path.exists():
            print("      already done")
            continue
        for attempt in range(3):
            try:
                rows = job()
                save(path, header, rows)
                print(f"      ok, {len(rows):,} prices")
                break
            except Exception as e:
                print(f"      problem: {e}")
                time.sleep(3)
        else:
            failed.append(name)

    (OUT / "download_date.txt").write_text(time.strftime("%Y-%m-%d"), encoding="utf-8")
    print()
    if failed:
        print("Not downloaded:", ", ".join(failed))
        print("Run it again, it only repeats what is missing")
    else:
        # everything in one small file, easier to move around
        shutil.make_archive(str(BASE / "prices"), "zip", OUT)
        print("All done, the result is in", BASE / "prices.zip")


if __name__ == "__main__":
    main()
