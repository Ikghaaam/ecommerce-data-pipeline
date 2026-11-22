"""Exécute tout le pipeline : génération -> ETL + contrôles -> analyses -> dashboard."""
from src.analysis import run_analysis
from src.dashboard import build_dashboard
from src.etl import run_etl
from src.generate_data import generate

if __name__ == "__main__":
    print("1/4 Génération des données brutes (synthétiques)...", generate())
    checks, stats = run_etl()
    print("2/4 ETL + contrôles qualité :", stats)
    res = run_analysis()
    print("3/4 Analyses terminées. Corrélation remise/quantité :", res["correlation"]["pearson_r"])
    print("4/4 Dashboard :", build_dashboard(res, checks, stats))
