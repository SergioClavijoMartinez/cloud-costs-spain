# Google asks for a key to read its price list, so the prices come from an
# open project that publishes them every few days (Apache 2.0 licence)
# https://github.com/Cyclenerd/google-cloud-pricing-cost-calculator

import sys
import urllib.request
from pathlib import Path

import pandas as pd
import yaml

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "data" / "raw"
URL = "https://raw.githubusercontent.com/Cyclenerd/google-cloud-pricing-cost-calculator/master/pricing.yml"

# Google has no region in Ireland, so Belgium goes there as the closest cheap option
REGIONS = {
    "Spain": "europe-southwest1",
    "Germany": "europe-west3",
    "France": "europe-west9",
    "UK": "europe-west2",
    "Belgium": "europe-west1",
    "US East": "us-east4",
}

# use a local copy if there is one
text = open(sys.argv[1], encoding="utf-8").read() if len(sys.argv) > 1 else urllib.request.urlopen(URL).read()
data = yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
print("prices from", data["about"]["generated"])

rows = []
for machine, info in data["compute"]["instance"].items():
    for place, region in REGIONS.items():
        cost = info["cost"].get(region)
        if cost:
            rows.append({"place": place, "region": region, "machine": machine,
                         "vcpu": info.get("cpu"), "memory_gb": info.get("ram"),
                         "usd_hour": cost.get("hour"), "usd_month_1y": cost.get("month_1y"),
                         "usd_month_3y": cost.get("month_3y")})

servers = pd.DataFrame(rows)
OUT.mkdir(parents=True, exist_ok=True)
servers.to_csv(OUT / "google_servers.csv", index=False)
print(servers.groupby("place").size())

# storage, normal class inside one region
disk = data["storage"]["bucket"]["standard"]["cost"]
storage = pd.DataFrame([{"place": p, "usd_gb_month": disk[r]["month"]}
                        for p, r in REGIONS.items() if disk.get(r)])
storage.to_csv(OUT / "google_storage.csv", index=False)
print(storage)
