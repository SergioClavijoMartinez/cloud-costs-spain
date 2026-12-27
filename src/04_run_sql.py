# Runs the same SQL as in Athena but in this computer, with DuckDB
# Useful to check the results without an AWS account
# It leaves one csv per question in results/ and the price table for Excel and Power BI

from pathlib import Path

import duckdb

BASE = Path(__file__).resolve().parent.parent
TABLES = BASE / "data" / "tables"
RESULTS = BASE / "results"
RESULTS.mkdir(exist_ok=True)

db = duckdb.connect()
db.sql("CREATE SCHEMA cloud_costs")
for folder in sorted(TABLES.iterdir()):
    db.sql(f"CREATE TABLE cloud_costs.{folder.name} AS "
           f"SELECT * FROM read_csv('{(folder / (folder.name + '.csv')).as_posix()}')")

for path in sorted((BASE / "sql").glob("*.sql")):
    if path.name.startswith("01"):
        continue  # that one is only for Athena
    query = path.read_text(encoding="utf-8")
    if "CREATE OR REPLACE VIEW" in query:
        db.execute(query)
        continue
    result = db.sql(query)
    print("\n" + path.stem)
    print(result.df().to_string(index=False))
    result.df().to_csv(RESULTS / f"{path.stem}.csv", index=False, lineterminator="\n")

prices = db.sql("SELECT * FROM cloud_costs.equal_servers "
                "ORDER BY use_case, chip, vcpu, cloud, place, commitment").df()
prices.to_csv(RESULTS / "equal_servers.csv", index=False, lineterminator="\n")
print(f"\nequal_servers: {len(prices):,} prices")
