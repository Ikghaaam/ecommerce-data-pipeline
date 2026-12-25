# E-Commerce Data Quality & ETL Pipeline

Un pipeline ETL robuste de bout en bout en **Python** et **SQL** conçu pour fiabiliser, nettoyer et modéliser des flux de transactions e-commerce vers un entrepôt de données analytique.

---

##  Problématique & Objectifs

Dans un contexte e-commerce multi-canal, les données transactionnelles brutes arrivent souvent incomplètes ou corrompues (doublons, prix négatifs, clés orphelines, dates futures). 

Ce projet met en place une chaîne automatisée qui :
1. **Valide** les données à l'entrée via une batterie de contrôles de qualité (Data Quality checks).
2. **Isole** les enregistrements non conformes dans un sas de quarantaine avec traçabilité du motif de rejet.
3. **Transforme et charge** les données saines dans un **Data Warehouse en étoile** (`fact_sales`, `dim_customer`, `dim_product`, `dim_date`).
4. **Génère** des métriques business clés (CA net, segmentation RFM, analyses de canaux) et un tableau de bord de restitution.

## Aperçu du rapport Power BI

![Vue d'ensemble des ventes](images/powerbi-vue-ensemble.png)

![Contrôles de qualité des données](images/powerbi-qualite.png)

---

##  Architecture du Pipeline

```
[ Données Brutes (CSV) ]
         │
         ▼
[ Contrôle Qualité (validate.py) ] ──▶ [ Rapports & Logs (reports/) ]
         │
         ├───▶ Données invalides ──▶ [ Quarantaine (data/quarantine/) ]
         │
         ▼ (Données saines)
[ Pipeline ETL (etl.py) ]
         │
         ▼
[ Data Warehouse (SQLite) ]
   ├── dim_customer
   ├── dim_product
   ├── dim_date
   └── fact_sales
         │
         ├───▶ [ SQL Analytics (sql/analysis.sql) ]
         ├───▶ [ Dashboard de Restitution (outputs/) ]
         └───▶ [ Rapport Power BI (powerbi/) ]
```

---

##  Démarrage Rapide

### 1. Prérequis et installation

```bash
git clone https://github.com/Ikghaaam/ecommerce-data-pipeline.git
cd ecommerce-data-pipeline
pip install -r requirements.txt
```

### 2. Exécuter le pipeline

```bash
python run_pipeline.py
```

Le script exécute successivement :
- La préparation du jeu de test (données transactionnelles représentatives)
- L'audit qualité et l'isolation des rejets
- Le chargement dans l'entrepôt SQLite
- Le calcul des métriques et la génération du tableau de bord (`outputs/dashboard.html`)
- La configuration du rapport Power BI (`powerbi/EcommerceSales.pbip`)

### 3. Ouvrir le rapport Power BI

Prérequis : Power BI Desktop (Windows), version récente.

1. Exécuter `python run_pipeline.py` : le script crée les CSV et enregistre le chemin du projet dans le rapport.
2. Ouvrir `powerbi/EcommerceSales.pbip`.
3. Cliquer sur **Actualiser** pour charger les données.

Le rapport contient 4 pages : vue d'ensemble, clients (RFM), produits et canaux, qualité des données.

Si les fichiers sont introuvables, corriger le paramètre `DossierProjet` dans *Transformer les données > Modifier les paramètres*.

### 4. Lancer les tests unitaires

```bash
pytest -v
```

---

##  Fonctionnalités Clés

* **Data Quality Framework** :
  * Détection des doublons exacts et gestion de la déduplication.
  * Validation des plages de valeurs (quantités > 0, remises valides, prix catalogue).
  * Contrôle d'intégrité référentielle (aucun client ou produit orphelin dans la table de faits).
  * Normalisation automatique des attributs textuels (villes, formats de dates).

* **Modélisation Dimensionnelle** :
  * Schéma en étoile garantissant des jointures rapides et une compatibilité directe avec les outils de BI (Power BI, Tableau).
  * Séparation claire des dimensions lentement évolutives et de la table des faits.

* **Analytique & Business Intelligence** :
  * Analyse RFM (Récence, Fréquence, Montant) pour segmenter la base client.
  * Analyse de performance par canal de vente (Web vs Magasin).
  * Visualisation globale générée dans `outputs/dashboard.html`.
  * Rapport Power BI interactif : modèle en étoile, 20 mesures DAX, filtres par année, canal et catégorie.

---

##  Structure du Projet

```text
├── .github/workflows/ci.yml   # Intégration continue (tests automatiques)
├── data/                      # Données brutes, base SQLite et quarantaine (ignoré par Git)
├── outputs/                   # Tableaux de bord et exports analytiques (ignoré par Git)
├── powerbi/                   # Rapport Power BI (projet .pbip : modèle et 4 pages)
├── reports/                   # Rapports de qualité des données (ignoré par Git)
├── sql/
│   ├── schema.sql             # Définition DDL du schéma en étoile
│   └── analysis.sql           # Requêtes d'agrégation et fenêtrage (LAG, RANK)
├── src/
│   ├── config.py              # Configuration et gestion des chemins
│   ├── generate_data.py       # Génération de données représentatives
│   ├── validate.py            # Règles d'intégrité et validation
│   ├── etl.py                 # Extraction, transformation et chargement
│   ├── analysis.py            # Calculs statistiques et segmentation RFM
│   ├── dashboard.py           # Assemblage du rapport de bord
│   └── powerbi.py             # Chemin du projet dans le rapport Power BI
├── tests/                     # Tests unitaires pytest
├── requirements.txt           # Dépendances Python
└── run_pipeline.py            # Point d'entrée principal
```

