import pandas as pd

from src.validate import flag_orders, parse_dates, run_checks

TODAY = "2026-01-01"
CUSTOMERS = pd.DataFrame({"customer_id": [1, 2], "city": ["Agadir", "Rabat"]})
PRODUCTS = pd.DataFrame({"product_id": [10, 20], "list_price": [50.0, 80.0]})


def make_orders(**overrides):
    base = {"order_id": [1], "order_date": ["2025-03-01"], "customer_id": pd.array([1], dtype="Int64"),
            "product_id": [10], "channel": ["web"], "quantity": [2.0], "unit_price": [50.0], "discount": [0.1]}
    base.update(overrides)
    return pd.DataFrame(base)


def test_valid_row_has_no_flag():
    assert not flag_orders(make_orders(), CUSTOMERS, PRODUCTS, TODAY).any().any()


def test_each_rule_detects_its_anomaly():
    cases = {
        "missing_customer_id": {"customer_id": pd.array([pd.NA], dtype="Int64")},
        "unknown_customer_id": {"customer_id": pd.array([99], dtype="Int64")},
        "unknown_product_id": {"product_id": [999]},
        "missing_quantity": {"quantity": [float("nan")]},
        "invalid_quantity": {"quantity": [-1.0]},
        "invalid_discount": {"discount": [15.0]},
        "invalid_unit_price": {"unit_price": [0.0]},
        "invalid_date": {"order_date": ["2030-01-15"]},
    }
    for rule, override in cases.items():
        flags = flag_orders(make_orders(**override), CUSTOMERS, PRODUCTS, TODAY)
        assert flags.loc[0, rule], f"{rule} non détectée"


def test_exact_duplicate_flagged_once():
    orders = pd.concat([make_orders(), make_orders()], ignore_index=True)
    flags = flag_orders(orders, CUSTOMERS, PRODUCTS, TODAY)
    assert flags["duplicate_row"].tolist() == [False, True]


def test_parse_dates_accepts_two_formats():
    d = parse_dates(pd.Series(["2025-03-01", "01/03/2025", "n'importe quoi"]))
    assert d.iloc[0] == d.iloc[1] == pd.Timestamp("2025-03-01")
    assert pd.isna(d.iloc[2])


def test_run_checks_reports_failures():
    orders = make_orders(quantity=[-1.0])
    checks = run_checks(orders, CUSTOMERS, PRODUCTS, TODAY).set_index("check")
    assert checks.loc["invalid_quantity", "status"] == "ÉCHEC"
    assert checks.loc["missing_quantity", "status"] == "OK"
