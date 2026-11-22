import sqlite3

import pytest

from src.analysis import run_analysis
from src.etl import run_etl
from src.generate_data import generate


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    base = tmp_path_factory.mktemp("proj")
    generate(base, n_orders=1500, seed=7)
    checks, stats = run_etl(base)
    return base, checks, stats


def q(base, sql):
    con = sqlite3.connect(base / "data" / "warehouse.db")
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_reconciliation_no_row_lost(project):
    _, _, s = project
    assert s["raw_rows"] == s["exact_duplicates_removed"] + s["rejected_rows"] + s["loaded_rows"]
    assert s["rejected_rows"] > 0 and s["exact_duplicates_removed"] > 0


def test_no_orphan_keys_in_fact(project):
    base, _, _ = project
    for dim, key in [("dim_customer", "customer_key"), ("dim_product", "product_key"), ("dim_date", "date_key")]:
        orphans = q(base, f"SELECT COUNT(*) FROM fact_sales f LEFT JOIN {dim} d ON d.{key}=f.{key} WHERE d.{key} IS NULL")
        assert orphans[0][0] == 0


def test_fact_has_valid_values_and_unique_orders(project):
    base, _, _ = project
    assert q(base, "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM fact_sales")[0][0] == 0
    assert q(base, "SELECT COUNT(*) FROM fact_sales WHERE quantity<=0 OR discount<0 OR discount>1")[0][0] == 0


def test_net_revenue_formula(project):
    base, _, _ = project
    bad = q(base, "SELECT COUNT(*) FROM fact_sales WHERE ABS(net_revenue - ROUND(quantity*unit_price*(1-discount),2)) > 0.011")
    assert bad[0][0] == 0


def test_cities_normalized(project):
    base, _, _ = project
    cities = {r[0] for r in q(base, "SELECT DISTINCT city FROM dim_customer")}
    assert cities == {"Agadir", "Marrakech", "Casablanca", "Rabat", "Tanger", "Fès"}


def test_quarantine_has_reasons(project):
    import pandas as pd
    base, _, _ = project
    rej = pd.read_csv(base / "data" / "quarantine" / "rejected_orders.csv")
    assert rej["reject_reason"].notna().all() and len(rej) > 0


def test_analysis_outputs(project):
    base, _, _ = project
    res = run_analysis(base)
    assert set(res["rfm"]["segment"]) <= {"Champions", "Fidèles", "À réactiver"}
    assert res["rfm"]["customer_key"].is_unique
    assert 0 <= res["channel_test"]["p_value"] <= 1
    assert -1 <= res["correlation"]["pearson_r"] <= 1
