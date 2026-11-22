"""Chemins du projet. Tous les dossiers sont relatifs à la racine (ou à un dossier de test)."""
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]


def get_paths(base=None):
    base = Path(base) if base else ROOT
    return SimpleNamespace(
        base=base,
        raw=base / "data" / "raw",
        quarantine=base / "data" / "quarantine",
        db=base / "data" / "warehouse.db",
        reports=base / "reports",
        out=base / "outputs",
        sql=ROOT / "sql",
    )
