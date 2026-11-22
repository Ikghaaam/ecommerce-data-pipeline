"""Contrôles de qualité des données (data validation).

Chaque règle est un drapeau booléen par ligne : le même résultat sert au rapport qualité
ET à l'ETL (rejet / correction), ce qui garantit la cohérence entre les deux.
"""
import pandas as pd

CRITICAL = "critique"          # ligne rejetée (mise en quarantaine)
FIXED = "corrigé"              # ligne corrigée automatiquement

ORDER_RULES = {
    "duplicate_row":        ("Doublon exact de ligne", FIXED),
    "missing_customer_id":  ("customer_id manquant", CRITICAL),
    "unknown_customer_id":  ("customer_id absent de la table clients", CRITICAL),
    "unknown_product_id":   ("product_id absent de la table produits", CRITICAL),
    "missing_quantity":     ("quantity manquante", CRITICAL),
    "invalid_quantity":     ("quantity <= 0", CRITICAL),
    "invalid_discount":     ("discount hors de [0, 1]", CRITICAL),
    "invalid_unit_price":   ("unit_price <= 0 ou manquant", CRITICAL),
    "invalid_date":         ("date illisible, future ou < 2020", CRITICAL),
}


def parse_dates(s):
    """Accepte AAAA-MM-JJ et JJ/MM/AAAA ; renvoie NaT si illisible."""
    s = s.astype("string").str.strip()
    iso = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    fr = pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
    return iso.fillna(fr)


def flag_orders(orders, customers, products, today=None):
    today = pd.Timestamp(today) if today is not None else pd.Timestamp.today().normalize()
    date = parse_dates(orders["order_date"])
    f = pd.DataFrame(index=orders.index)
    f["duplicate_row"] = orders.duplicated(keep="first")
    f["missing_customer_id"] = orders["customer_id"].isna()
    f["unknown_customer_id"] = orders["customer_id"].notna() & ~orders["customer_id"].isin(customers["customer_id"])
    f["unknown_product_id"] = ~orders["product_id"].isin(products["product_id"])
    f["missing_quantity"] = orders["quantity"].isna()
    f["invalid_quantity"] = orders["quantity"].notna() & (orders["quantity"] <= 0)
    f["invalid_discount"] = orders["discount"].isna() | (orders["discount"] < 0) | (orders["discount"] > 1)
    f["invalid_unit_price"] = orders["unit_price"].isna() | (orders["unit_price"] <= 0)
    f["invalid_date"] = date.isna() | (date > today) | (date < pd.Timestamp("2020-01-01"))
    return f.fillna(False).astype(bool)


def run_checks(orders, customers, products, today=None):
    flags = flag_orders(orders, customers, products, today)
    n = len(orders)
    rows = [{"table": "orders", "check": k, "description": d, "severity": sev,
             "failed_rows": int(flags[k].sum()), "total_rows": n}
            for k, (d, sev) in ORDER_RULES.items()]
    dedup = orders[~flags["duplicate_row"]]
    rows.append({"table": "orders", "check": "duplicate_order_id",
                 "description": "order_id dupliqué (hors doublons exacts)", "severity": CRITICAL,
                 "failed_rows": int(dedup["order_id"].duplicated().sum()), "total_rows": len(dedup)})
    city = customers["city"].astype("string")
    rows.append({"table": "customers", "check": "city_not_normalized",
                 "description": "ville avec espaces/casse incohérents", "severity": FIXED,
                 "failed_rows": int((city != city.str.strip().str.title()).sum()), "total_rows": len(customers)})
    rows.append({"table": "customers", "check": "duplicate_customer_id",
                 "description": "customer_id dupliqué", "severity": CRITICAL,
                 "failed_rows": int(customers["customer_id"].duplicated().sum()), "total_rows": len(customers)})
    rows.append({"table": "products", "check": "invalid_list_price",
                 "description": "list_price <= 0", "severity": CRITICAL,
                 "failed_rows": int((products["list_price"] <= 0).sum()), "total_rows": len(products)})
    out = pd.DataFrame(rows)
    out["pass_rate_pct"] = (100 * (1 - out["failed_rows"] / out["total_rows"])).round(2)
    out["status"] = out["failed_rows"].map(lambda x: "OK" if x == 0 else "ÉCHEC")
    return out


def to_markdown(checks):
    lines = ["# Rapport qualité des données", "",
             "| Table | Contrôle | Gravité | Lignes en échec | Taux de réussite | Statut |",
             "|---|---|---|---:|---:|---|"]
    for r in checks.itertuples():
        lines.append(f"| {r.table} | {r.description} | {r.severity} | {r.failed_rows} / {r.total_rows} "
                     f"| {r.pass_rate_pct} % | {r.status} |")
    return "\n".join(lines) + "\n"
