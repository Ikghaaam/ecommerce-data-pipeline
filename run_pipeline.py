"""Exécute tout le pipeline : génération -> ETL + contrôles -> analyses -> dashboard -> Power BI."""
from src.analysis import run_analysis
from src.dashboard import build_dashboard
from src.etl import run_etl
from src.generate_data import generate
from src.powerbi import configure_powerbi

if __name__ == "__main__":
    print("1/5 Génération des données brutes (synthétiques)...", generate())
    checks, stats = run_etl()
    print("2/5 ETL + contrôles qualité :", stats)
    res = run_analysis()
    print("3/5 Analyses terminées. Corrélation remise/quantité :", res["correlation"]["pearson_r"])
    print("4/5 Dashboard :", build_dashboard(res, checks, stats))
    print("5/5 Rapport Power BI :", configure_powerbi())
