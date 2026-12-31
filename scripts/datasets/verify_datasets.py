"""Validate the sample company/invoice pairs without modifying them."""
import csv
from pathlib import Path

DATASETS = Path(__file__).resolve().parents[2] / "datasets"


def row_count(filename, required_columns):
    with (DATASETS / filename).open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        missing = required_columns.difference(next(rows))
        if missing:
            raise ValueError(f"{filename} is missing {sorted(missing)}")
        count = sum(1 for row in rows if row)
        if not count:
            raise ValueError(f"Empty dataset {filename}")
        return count


if __name__ == "__main__":
    for number in range(11):
        prefix = f"dataset_{number:02d}_" if number else ""
        companies = prefix + ("companies_complete.csv" if number else "companies.csv")
        invoices = prefix + "invoices.csv"
        n = row_count(companies, {"company_id"})
        m = row_count(invoices, {"seller_id", "buyer_id"})
        print(f"{prefix or 'sample'}  {n} companies, {m} invoices")
