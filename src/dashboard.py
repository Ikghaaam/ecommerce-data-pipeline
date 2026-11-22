"""Dashboard HTML autonome (graphiques intégrés) + exports CSV prêts pour Power BI."""
import base64
import io
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .config import get_paths

COLORS = ["#2f6f9f", "#e08a1e", "#3a9a6b", "#b44a6a", "#7a6bb0"]


def _b64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def _img(fig, alt):
    return f'<img alt="{alt}" src="data:image/png;base64,{_b64(fig)}">'


def _bar(labels, values, title, ylabel, horizontal=False):
    fig, ax = plt.subplots(figsize=(5.4, 3.2))
    (ax.barh if horizontal else ax.bar)(labels, values, color=COLORS[0])
    ax.set_title(title, fontsize=11, loc="left")
    (ax.set_xlabel if horizontal else ax.set_ylabel)(ylabel)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    if not horizontal:
        plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    return fig


def export_powerbi(p):
    out = p.out / "powerbi"
    out.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(p.db)
    for t in ("fact_sales", "dim_date", "dim_customer", "dim_product"):
        pd.read_sql_query(f"SELECT * FROM {t}", con).to_csv(out / f"{t}.csv", index=False)
    con.close()


def build_dashboard(res, checks, stats, base=None):
    p = get_paths(base)
    q, df = res["queries"], res["fact"]
    tr = res["trend"]

    fig, ax = plt.subplots(figsize=(11, 3.4))
    ax.plot(tr["year_month"], tr["revenue"], color=COLORS[0], marker="o", ms=3, label="Chiffre d'affaires")
    ax.plot(tr["year_month"], tr["moving_avg"], color=COLORS[1], lw=2, label="Moyenne mobile 3 mois")
    ax.set_title("Chiffre d'affaires mensuel (net de remises)", fontsize=11, loc="left")
    ax.set_xticks(range(0, len(tr), 2))
    ax.set_xticklabels(tr["year_month"].iloc[::2], rotation=45, ha="right", fontsize=8)
    ax.legend(frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    trend_img = _img(fig, "Tendance mensuelle")

    cat = q["category_performance"]
    ch = q["channel_performance"]
    seg = res["rfm"].groupby("segment").agg(clients=("customer_key", "count"), ca=("monetary", "sum")).reset_index()
    imgs = [_img(_bar(cat.category, cat.revenue, "CA par catégorie", "CA"), "Catégories"),
            _img(_bar(ch.channel, ch.avg_order_value, "Panier moyen par canal", "Panier moyen"), "Canaux"),
            _img(_bar(seg.segment, seg.clients, "Clients par segment RFM", "Clients"), "RFM")]

    total = float(df.net_revenue.sum())
    kpis = [("CA net", f"{total:,.0f}".replace(",", " ")), ("Commandes", f"{len(df):,}".replace(",", " ")),
            ("Clients actifs", f"{df.customer_key.nunique()}"), ("Panier moyen", f"{df.net_revenue.mean():,.1f}"),
            ("Lignes rejetées", f"{stats['rejected_rows']}"), ("Doublons retirés", f"{stats['exact_duplicates_removed']}")]
    kpi_html = "".join(f'<div class="kpi"><span>{k}</span><b>{v}</b></div>' for k, v in kpis)

    c, t = res["correlation"], res["channel_test"]
    tests = (f"<li>Remise vs quantité : Pearson r = {c['pearson_r']} (p = {c['pearson_p']:.2g}), "
             f"Spearman ρ = {c['spearman_rho']} (n = {c['n']}).</li>"
             f"<li>Panier moyen {t['channel_a']} ({t['mean_a']}) vs {t['channel_b']} ({t['mean_b']}) : "
             f"test de Welch t = {t['t']}, p = {t['p_value']:.2g}.</li>")
    dq = checks[["description", "failed_rows", "total_rows", "pass_rate_pct", "status"]]
    rows = "".join(f"<tr><td>{r.description}</td><td>{r.failed_rows}/{r.total_rows}</td>"
                   f"<td>{r.pass_rate_pct} %</td><td class=\"{'ok' if r.status == 'OK' else 'ko'}\">{r.status}</td></tr>"
                   for r in dq.itertuples())

    html = f"""<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dashboard ventes &amp; qualité des données</title>
<style>
body{{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#f4f6f8;color:#1d2733}}
main{{max-width:1150px;margin:auto;padding:20px}}
h1{{font-size:22px;margin:0 0 4px}} .sub{{color:#5b6b7a;margin-bottom:16px;font-size:13px}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:16px}}
.kpi{{background:#fff;border-radius:10px;padding:12px;box-shadow:0 1px 3px #0001}}
.kpi span{{display:block;font-size:12px;color:#5b6b7a}} .kpi b{{font-size:22px}}
.card{{background:#fff;border-radius:10px;padding:12px;box-shadow:0 1px 3px #0001;margin-bottom:12px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}}
img{{max-width:100%}} table{{border-collapse:collapse;width:100%;font-size:13px}}
td,th{{padding:6px 8px;border-bottom:1px solid #e3e8ee;text-align:left}} .ok{{color:#1b8a4b;font-weight:600}}
.ko{{color:#c0392b;font-weight:600}} h2{{font-size:15px;margin:0 0 8px}}
</style></head><body><main>
<h1>Ventes &amp; qualité des données</h1>
<div class="sub">Données synthétiques générées pour la démonstration du pipeline (2024-2025).</div>
<div class="kpis">{kpi_html}</div>
<div class="card">{trend_img}</div>
<div class="grid">{''.join(f'<div class="card">{i}</div>' for i in imgs)}</div>
<div class="card"><h2>Tests statistiques</h2><ul>{tests}</ul></div>
<div class="card"><h2>Contrôles qualité (données brutes)</h2>
<table><tr><th>Contrôle</th><th>Échecs</th><th>Réussite</th><th>Statut</th></tr>{rows}</table></div>
</main></body></html>"""
    p.out.mkdir(parents=True, exist_ok=True)
    (p.out / "dashboard.html").write_text(html, encoding="utf-8")
    export_powerbi(p)
    return p.out / "dashboard.html"
