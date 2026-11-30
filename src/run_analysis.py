"""Uso: python run_analysis.py [--dados ../data/exemplo_sintetico.csv] [--config ../config.json]"""
import argparse, json
from pathlib import Path
import pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import premio_puro as pp

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--dados", default=str(ROOT / "data" / "exemplo_sintetico.csv"))
ap.add_argument("--config", default=str(ROOT / "config.json"))
a = ap.parse_args()
cfg = json.load(open(a.config, encoding="utf-8"))
df = pd.read_csv(a.dados, parse_dates=["data"])
RES = ROOT / "results"; RES.mkdir(exist_ok=True)

inc = pp.incidentes(df, cfg["mao_de_obra_por_reparo"])
res = {"central": pp.simular(inc["custo"], cfg), "ajustes_severidade": pp.ajustes_severidade(inc["custo"]),
       "validacao_fora_do_tempo": pp.validacao_fora_do_tempo(inc, cfg), "dispersao": pp.dispersao(inc, cfg),
       "sensibilidade": pp.sensibilidade(df, cfg)}
json.dump(res, open(RES / "resultados.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

# tabela de premios por franquia
c = res["central"]
tab = pd.DataFrame([{"franquia": int(d), "premio_1000_voltas": c[d]["premio_1000_voltas_media"], "ic95_inf": c[d]["premio_1000_voltas_ic95"][0],
                     "ic95_sup": c[d]["premio_1000_voltas_ic95"][1], "premio_por_bateria": c[d]["premio_por_bateria"], "LER": c[d]["LER"],
                     "incidentes_pagos": c[d]["incidentes_pagos"], "perda_anual_media": c[d]["perda_anual_media"]}
                    for d in map(str, cfg["franquias"])])
tab.round(3).to_csv(RES / "premio_por_franquia.csv", index=False); print(tab.round(2).to_string(index=False))

fig, ax = plt.subplots(1, 2, figsize=(10, 3.9), dpi=150)
ax[0].hist(inc["custo"], bins=12, color="#4C72B0"); ax[0].set_xlabel("Custo do incidente (R$)"); ax[0].set_ylabel("Incidentes")
ax[1].fill_between(tab["franquia"], tab["ic95_inf"], tab["ic95_sup"], alpha=.2, color="#4C72B0"); ax[1].plot(tab["franquia"], tab["premio_1000_voltas"], marker="o", color="#4C72B0")
ax[1].set_xlabel("Franquia por incidente (R$)"); ax[1].set_ylabel("R$ por 1.000 voltas")
for x in ax: x.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(RES / "figura_resultados.png"); print("ok ->", RES)
