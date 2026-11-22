-- Modèle dimensionnel en étoile (compatible SQLite ; adaptable à PostgreSQL : INTEGER->INT, REAL->NUMERIC)
PRAGMA foreign_keys = ON;

CREATE TABLE dim_date (
    date_key     INTEGER PRIMARY KEY,           -- AAAAMMJJ
    full_date    TEXT    NOT NULL,
    year         INTEGER NOT NULL,
    quarter      INTEGER NOT NULL,
    month        INTEGER NOT NULL,
    month_name   TEXT    NOT NULL,
    day_of_week  INTEGER NOT NULL,              -- 0 = lundi
    is_weekend   INTEGER NOT NULL CHECK (is_weekend IN (0, 1))
);

CREATE TABLE dim_customer (
    customer_key  INTEGER PRIMARY KEY,
    customer_name TEXT NOT NULL,
    city          TEXT NOT NULL,
    signup_date   TEXT
);

CREATE TABLE dim_product (
    product_key  INTEGER PRIMARY KEY,
    product_name TEXT NOT NULL,
    category     TEXT NOT NULL,
    list_price   REAL NOT NULL CHECK (list_price > 0)
);

CREATE TABLE fact_sales (
    order_id     INTEGER PRIMARY KEY,
    date_key     INTEGER NOT NULL REFERENCES dim_date(date_key),
    customer_key INTEGER NOT NULL REFERENCES dim_customer(customer_key),
    product_key  INTEGER NOT NULL REFERENCES dim_product(product_key),
    channel      TEXT    NOT NULL CHECK (channel IN ('web', 'store', 'mobile')),
    quantity     INTEGER NOT NULL CHECK (quantity > 0),
    unit_price   REAL    NOT NULL CHECK (unit_price > 0),
    discount     REAL    NOT NULL CHECK (discount BETWEEN 0 AND 1),
    net_revenue  REAL    NOT NULL               -- quantity * unit_price * (1 - discount)
);

CREATE INDEX idx_fact_date     ON fact_sales(date_key);
CREATE INDEX idx_fact_customer ON fact_sales(customer_key);
CREATE INDEX idx_fact_product  ON fact_sales(product_key);
