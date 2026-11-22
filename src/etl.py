"""ETL : extraction (CSV bruts) -> contrôle qualité -> transformation -> chargement (SQLite, modèle en étoile)."""
import json
import sqlite3

import pandas as pd

from .config import get_paths
from .validate import CRITICAL, ORDER_RULES, flag_orders, parse_dates, run_checks, to_markdown

MONTHS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
             "août", "septembre", "octobre", "novembre", "décembre"]


def extract(p):
    orders = pd.read_csv(p.raw / "orders_raw.csv", dtype={"customer_id": "Int64"})
    customers = pd.read_csv(p.raw / "customers.csv")
    products = pd.read_csv(p.raw / "products.csv")
    return orders, customers, products


def transform(orders, customers, products, today=None):
    """Renvoie (fact, dim_customer, dim_product, dim_date, rejected, stats)."""
    flags = flag_orders(orders, customers, products, today)
    critical_cols = [k for k, (_, sev) in ORDER_RULES.items() if sev == CRITICAL]
    dup = flags["duplicate_row"]
    bad = flags[critical_cols].any(axis=1) & ~dup

    reasons = flags[critical_cols].apply(lambda r: ";".join(r.index[r.to_numpy()]), axis=1)
    rejected = orders[bad].assign(reject_reason=reasons[bad])

    clean = orders[~dup & ~bad].copy()
    clean["order_date"] = parse_dates(clean["order_date"])

    cust = customers.drop_duplicates("customer_id").copy()
    cust["city"] = cust["city"].str.strip().str.title()

    fact = pd.DataFrame({
        "order_id": clean["order_id"].astype(int),
        "date_key": clean["order_date"].dt.strftime("%Y%m%d").astype(int),
        "customer_key": clean["customer_id"].astype(int),
        "product_key": clean["product_id"].astype(int),
        "channel": clean["channel"],
        "quantity": clean["quantity"].astype(int),
        "unit_price": clean["unit_price"].round(2),
        "discount": clean["discount"],
    })
    fact["net_revenue"] = (fact["quantity"] * fact["unit_price"] * (1 - fact["discount"])).round(2)

    dim_customer = cust.rename(columns={"customer_id": "customer_key"})
    dim_product = products.rename(columns={"product_id": "product_key"})
    d = pd.date_range(clean["order_date"].min(), clean["order_date"].max())
    dim_date = pd.DataFrame({
        "date_key": d.strftime("%Y%m%d").astype(int),
        "full_date": d.strftime("%Y-%m-%d"),
        "year": d.year, "quarter": d.quarter, "month": d.month,
        "month_name": [MONTHS_FR[m - 1] for m in d.month],
        "day_of_week": d.dayofweek, "is_weekend": (d.dayofweek >= 5).astype(int),
    })
    stats = {"raw_rows": len(orders), "exact_duplicates_removed": int(dup.sum()),
             "rejected_rows": int(bad.sum()), "loaded_rows": len(fact)}
    return fact, dim_customer, dim_product, dim_date, rejected, stats


def load(p, fact, dim_customer, dim_product, dim_date):
    p.db.parent.mkdir(parents=True, exist_ok=True)
    if p.db.exists():
        p.db.unlink()
    con = sqlite3.connect(p.db)
    con.executescript((p.sql / "schema.sql").read_text(encoding="utf-8"))
    for name, df in [("dim_date", dim_date), ("dim_customer", dim_customer),
                     ("dim_product", dim_product), ("fact_sales", fact)]:
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({name})")]
        df[cols].to_sql(name, con, if_exists="append", index=False)
    con.commit()
    con.close()


def run_etl(base=None, today=None):
    p = get_paths(base)
    p.quarantine.mkdir(parents=True, exist_ok=True)
    p.reports.mkdir(parents=True, exist_ok=True)

    orders, customers, products = extract(p)
    checks = run_checks(orders, customers, products, today)
    fact, dcu, dpr, dda, rejected, stats = transform(orders, customers, products, today)

    # rapprochement : aucune ligne ne doit disparaître sans explication
    assert stats["raw_rows"] == (stats["exact_duplicates_removed"]
                                 + stats["rejected_rows"] + stats["loaded_rows"]), "Écart de rapprochement"

    load(p, fact, dcu, dpr, dda)
    rejected.to_csv(p.quarantine / "rejected_orders.csv", index=False)
    checks.to_csv(p.reports / "data_quality_checks.csv", index=False)
    (p.reports / "data_quality_report.md").write_text(to_markdown(checks), encoding="utf-8")
    (p.reports / "reconciliation.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return checks, stats


if __name__ == "__main__":
    _, s = run_etl()
    print(s)
