"""Relie le rapport Power BI (powerbi/EcommerceSales.pbip) au dossier du projet sur ce PC."""
import re

from .config import get_paths

MODEL = "powerbi/EcommerceSales.SemanticModel/definition/expressions.tmdl"
PATTERN = re.compile(r'(expression DossierProjet\s*=\s*)"[^"]*"')


def configure_powerbi(base=None):
    """Écrit le chemin du projet dans le paramètre DossierProjet. Fermer Power BI avant l'appel."""
    p = get_paths(base)
    path = p.base / MODEL
    if not path.exists():
        return "projet Power BI introuvable"
    text = path.read_bytes().decode("utf-8")
    new, n = PATTERN.subn(lambda m: f'{m.group(1)}"{p.base}"', text, count=1)
    if n == 0:
        return "paramètre DossierProjet introuvable : à modifier dans Power BI (Modifier les paramètres)"
    if new != text:
        path.write_bytes(new.encode("utf-8"))
    return p.base / "powerbi" / "EcommerceSales.pbip"
