"""Gera dados FICTICIOS com o mesmo formato dos dados reais (apenas para demonstrar o codigo).
Nenhum valor corresponde a um kartodromo real."""
import numpy as np, pandas as pd
from pathlib import Path
rng = np.random.default_rng(2026)
ini = pd.Timestamp("2026-05-26"); fim = pd.Timestamp("2026-10-07")
dias = pd.date_range(ini, fim - pd.Timedelta(days=1))
n = 40; rows = []
tipos = [("Ajuste", 0.0, 0.45), ("Peca de baixo valor", 40.0, 0.2), ("Peca de valor medio", 190.0, 0.3), ("Peca de alto valor", 1100.0, 0.05)]
p = [t[2] for t in tipos]
for _ in range(n):
    t = tipos[rng.choice(len(tipos), p=p)]
    rows.append(dict(kart=int(rng.integers(1, 40)), data=str(pd.Timestamp(dias[rng.integers(0, len(dias))]).date()), descricao=t[0],
                     custo_peca=round(t[1] * float(rng.uniform(0.8, 1.2)), 2) if t[1] else 0.0))
df = pd.DataFrame(rows).sort_values("data")
out = Path(__file__).resolve().parent.parent / "data" / "exemplo_sintetico.csv"
df.to_csv(out, index=False); print(len(df), "registros ->", out)
