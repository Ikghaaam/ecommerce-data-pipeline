"""Analyses : SQL (jointures, fenêtres), statistiques descriptives, corrélation,
test d'hypothèse (Welch), segmentation RFM, tendance (moyenne mobile)."""
import json
import re
import sqlite3

import numpy as np
import pandas as pd
from scipy import stats

from .config import get_paths


def load_queries(path):
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^-- name:\s*(\w+)\s*$", text, flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def run_queries(con, sql_path):
    return {name: pd.read_sql_query(q, con) for name, q in load_queries(sql_path).items()}


def fact_frame(con):
    return pd.read_sql_query(
        """SELECT f.*, d.full_date, d.year, d.month, d.is_weekend, c.city, c.customer_name, p.category
           FROM fact_sales f
           JOIN dim_date d ON d.date_key = f.date_key
           JOIN dim_customer c ON c.customer_key = f.customer_key
           JOIN dim_product p ON p.product_key = f.product_key""", con, parse_dates=["full_date"])


def descriptive(df):
    desc = df[["quantity", "unit_price", "discount", "net_revenue"]].describe().T
    desc["median"] = df[["quantity", "unit_price", "discount", "net_revenue"]].median()
    return desc.round(3)


def correlation_discount_quantity(df):
    pr, pp = stats.pearsonr(df["discount"], df["quantity"])
    sr, sp = stats.spearmanr(df["discount"], df["quantity"])
    return {"pearson_r": round(float(pr), 3), "pearson_p": float(pp),
            "spearman_rho": round(float(sr), 3), "spearman_p": float(sp), "n": int(len(df))}


def channel_test(df, a="web", b="store"):
    """Test de Welch : la valeur moyenne des commandes diffère-t-elle entre deux canaux ?"""
    x = df.loc[df.channel == a, "net_revenue"]
    y = df.loc[df.channel == b, "net_revenue"]
    t, pval = stats.ttest_ind(x, y, equal_var=False)
    return {"channel_a": a, "channel_b": b, "mean_a": round(float(x.mean()), 2),
            "mean_b": round(float(y.mean()), 2), "t": round(float(t), 3), "p_value": float(pval)}


def rfm_segmentation(df):
    """Segmentation RFM par quartiles (règles métier, pas du machine learning)."""
    ref = df["full_date"].max() + pd.Timedelta(days=1)
    g = df.groupby("customer_key").agg(
        recency=("full_date", lambda s: (ref - s.max()).days),
        frequency=("order_id", "count"), monetary=("net_revenue", "sum")).reset_index()
    g["R"] = pd.qcut(g["recency"].rank(method="first", ascending=False), 4, labels=False) + 1
    g["F"] = pd.qcut(g["frequency"].rank(method="first"), 4, labels=False) + 1
    g["M"] = pd.qcut(g["monetary"].rank(method="first"), 4, labels=False) + 1
    score = g["R"] + g["F"] + g["M"]
    g["segment"] = np.select([score >= 10, score >= 7], ["Champions", "Fidèles"], default="À réactiver")
    g["monetary"] = g["monetary"].round(2)
    return g


def trend(monthly, window=3):
    m = monthly.copy()
    m["moving_avg"] = m["revenue"].rolling(window).mean().round(2)
    return m


def run_analysis(base=None):
    p = get_paths(base)
    p.out.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(p.db)
    q = run_queries(con, p.sql / "analysis.sql")
    df = fact_frame(con)
    con.close()

    res = {"queries": q, "descriptive": descriptive(df), "rfm": rfm_segmentation(df),
           "trend": trend(q["monthly_revenue"]), "correlation": correlation_discount_quantity(df),
           "channel_test": channel_test(df), "fact": df}
    for name, frame in q.items():
        frame.to_csv(p.out / f"{name}.csv", index=False)
    res["descriptive"].to_csv(p.out / "descriptive_stats.csv")
    res["rfm"].to_csv(p.out / "rfm_segments.csv", index=False)
    (p.out / "statistical_tests.json").write_text(
        json.dumps({"correlation": res["correlation"], "channel_test": res["channel_test"]}, indent=2),
        encoding="utf-8")
    return res
