# Pipeline ETL & contrôle de qualité des données e-commerce

Pipeline de bout en bout en **Python + SQL** : génération de données brutes volontairement imparfaites,
contrôles de qualité, ETL vers un **modèle en étoile**, analyses statistiques, dashboard et exports Power BI.

> **Données synthétiques** : générées par `src/generate_data.py` (graine fixe, reproductible).
> Les anomalies (doublons, valeurs manquantes, dates futures, clés orphelines...) sont injectées exprès
> pour démontrer les contrôles. Aucune donnée réelle d'entreprise.

## Architecture

```
data/raw/*.csv ──> validate.py (13 contrôles) ──> etl.py ──> data/warehouse.db (SQLite, modèle en étoile)
                          │                          │
                          └─ reports/                └─ data/quarantine/rejected_orders.csv (lignes rejetées + raison)
warehouse.db ──> sql/analysis.sql + analysis.py ──> outputs/*.csv, dashboard.html, outputs/powerbi/*.csv
```

## Lancer

```bash
pip install -r requirements.txt
python run_pipeline.py     # génération, ETL, analyses, dashboard
pytest -q                  # 12 tests
```

Ouvrir `outputs/dashboard.html` dans un navigateur.

## Ce que fait le pipeline

- **Qualité des données** : doublons exacts, valeurs manquantes, quantités/remises/prix invalides, dates illisibles ou futures,
  clés orphelines (client/produit), unicité des identifiants, normalisation des villes. Chaque règle est un drapeau par ligne,
  réutilisé par l'ETL (même logique pour le rapport et le rejet).
- **Réconciliation** : `lignes brutes = doublons retirés + lignes rejetées + lignes chargées` (vérifié par `assert` et par test).
  Sur la dernière exécution : 6 120 = 120 + 228 + 5 772.
- **Modèle en étoile** (`sql/schema.sql`) : `fact_sales` + `dim_date`, `dim_customer`, `dim_product`, avec clés étrangères et contraintes `CHECK`.
- **SQL analytique** (`sql/analysis.sql`) : jointures, `GROUP BY`, fonctions de fenêtrage (`LAG`, `SUM() OVER`, `RANK`), croissance mensuelle.
- **Statistiques** : descriptives, corrélation remise/quantité (Pearson r = 0,284 ; Spearman ρ = 0,24), test de Welch web vs magasin
  (p = 0,025), segmentation RFM par quartiles, moyenne mobile 3 mois.
- **Power BI** : `outputs/powerbi/` contient la table de faits et les dimensions en CSV, à importer pour construire le rapport.

## Limites assumées

- Base **SQLite** (aucun serveur requis). Le SQL est standard ; pour PostgreSQL, adapter les types (`REAL` -> `NUMERIC`) et `printf` -> `to_char`.
- La segmentation RFM repose sur des règles par quartiles, pas sur du machine learning.
- Données synthétiques : les résultats statistiques illustrent la méthode, pas un marché réel.

## Tests

`pytest` vérifie chaque règle de qualité, la réconciliation, l'absence de clés orphelines, la formule du chiffre d'affaires net,
la normalisation des villes, la quarantaine et la cohérence des analyses. L'intégration continue GitHub Actions est dans `.github/workflows/ci.yml`.
