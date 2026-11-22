"""Génère un jeu de données de ventes SYNTHÉTIQUE avec des erreurs volontaires.

Les anomalies injectées (doublons, valeurs manquantes, dates invalides, clés orphelines...)
servent à démontrer les contrôles qualité du pipeline. Rien ici ne provient d'une vraie entreprise.
"""
import numpy as np
import pandas as pd

from .config import get_paths

CITIES = ["Agadir", "Marrakech", "Casablanca", "Rabat", "Tanger", "Fès"]
CATEGORIES = {"Électronique": (150, 900), "Maison": (20, 200), "Mode": (15, 120),
              "Sport": (25, 250), "Beauté": (8, 80)}


def generate(base=None, n_orders=6000, seed=42):
    p = get_paths(base)
    p.raw.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    # --- clients ---
    n_c = 500
    customers = pd.DataFrame({
        "customer_id": np.arange(1, n_c + 1),
        "customer_name": [f"Client_{i:04d}" for i in range(1, n_c + 1)],
        "city": rng.choice(CITIES, n_c, p=[.15, .2, .3, .15, .1, .1]),
        "signup_date": (pd.Timestamp("2023-01-01")
                        + pd.to_timedelta(rng.integers(0, 700, n_c), unit="D")).strftime("%Y-%m-%d"),
    })
    # villes écrites de façon incohérente (~8 %)
    dirty = rng.choice(n_c, int(n_c * 0.08), replace=False)
    variants = [lambda s: s.upper(), lambda s: s.lower(), lambda s: f" {s} ", lambda s: s + " "]
    for i in dirty:
        f = variants[rng.integers(0, len(variants))]
        customers.loc[i, "city"] = f(customers.loc[i, "city"])

    # --- produits ---
    rows, pid = [], 1
    for cat, (lo, hi) in CATEGORIES.items():
        for _ in range(8):
            rows.append((pid, f"Produit_{pid:03d}", cat, round(float(rng.uniform(lo, hi)), 2)))
            pid += 1
    products = pd.DataFrame(rows, columns=["product_id", "product_name", "category", "list_price"])

    # --- commandes (tendance haussière + pic nov/déc + week-ends) ---
    days = pd.date_range("2024-01-01", "2025-12-31")
    w = ((1 + 0.6 * np.linspace(0, 1, len(days)))
         * np.where(days.month.isin([11, 12]), 1.5, 1.0)
         * np.where(days.dayofweek >= 5, 1.2, 1.0))
    dates = rng.choice(days, n_orders, p=w / w.sum())
    activity = rng.pareto(2.0, n_c) + 1
    cust = rng.choice(customers["customer_id"], n_orders, p=activity / activity.sum())
    prod = rng.choice(products["product_id"], n_orders)
    channel = rng.choice(["web", "store", "mobile"], n_orders, p=[.45, .35, .20])
    discount = rng.choice([0, .05, .10, .20, .30], n_orders, p=[.5, .15, .15, .12, .08])
    qty = 1 + rng.poisson(1.2 + 4 * discount) + rng.binomial(1, np.where(channel == "web", .15, 0))
    list_price = products.set_index("product_id").loc[prod, "list_price"].to_numpy()
    price = np.round(list_price * rng.uniform(0.97, 1.03, n_orders), 2)

    orders = pd.DataFrame({
        "order_id": np.arange(100001, 100001 + n_orders),
        "order_date": pd.to_datetime(dates).strftime("%Y-%m-%d"),
        "customer_id": pd.array(cust, dtype="Int64"),
        "product_id": prod, "channel": channel,
        "quantity": qty.astype(float), "unit_price": price, "discount": discount,
    })

    # --- anomalies injectées (indices disjoints) ---
    perm = rng.permutation(n_orders)
    pos = [0]

    def take(frac):
        n = int(n_orders * frac)
        idx = perm[pos[0]:pos[0] + n]
        pos[0] += n
        return idx

    orders.loc[take(.010), "customer_id"] = pd.NA            # client manquant
    orders.loc[take(.008), "quantity"] = np.nan              # quantité manquante
    orders.loc[take(.005), "quantity"] = -1                  # quantité négative
    orders.loc[take(.004), "discount"] = 15                  # remise en % au lieu de ratio
    orders.loc[take(.003), "order_date"] = "2030-01-15"      # date future
    orders.loc[take(.004), "product_id"] = 999               # produit inexistant
    orders.loc[take(.004), "customer_id"] = 9999             # client inexistant
    fr = take(.10)                                           # format de date jj/mm/aaaa
    orders.loc[fr, "order_date"] = pd.to_datetime(orders.loc[fr, "order_date"]).dt.strftime("%d/%m/%Y")
    dups = orders.sample(frac=.02, random_state=seed)         # doublons exacts
    orders = pd.concat([orders, dups]).sample(frac=1, random_state=seed).reset_index(drop=True)

    orders.to_csv(p.raw / "orders_raw.csv", index=False)
    customers.to_csv(p.raw / "customers.csv", index=False)
    products.to_csv(p.raw / "products.csv", index=False)
    return len(orders), len(customers), len(products)


if __name__ == "__main__":
    print("orders, customers, products =", generate())
