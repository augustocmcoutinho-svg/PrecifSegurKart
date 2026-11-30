"""Metodos do artigo: premio puro de seguro de danos a karts de aluguel (modelo coletivo bayesiano).

Dados de entrada (DataFrame): colunas kart, data (datetime), custo_peca (R$; 0 se so mao de obra).
Registros do mesmo kart e dia formam UM incidente (custo = soma dos registros).
"""
import numpy as np, pandas as pd
from scipy import stats


def incidentes(df, mao_de_obra):
    """Agrega registros em incidentes (kart-dia). Retorna DataFrame com custo do incidente."""
    d = df.copy()
    d["custo_registro"] = d["custo_peca"].fillna(0).astype(float) + mao_de_obra
    g = d.groupby(["kart", "data"], as_index=False)["custo_registro"].sum()
    return g.rename(columns={"custo_registro": "custo"})


def exposicao(cfg, baterias_por_semana=None, semanas=None):
    bps = cfg["baterias_por_semana"] if baterias_por_semana is None else baterias_por_semana
    sem = cfg["semanas_observadas"] if semanas is None else semanas
    vpb = cfg["karts_por_bateria"] * cfg["voltas_por_kart"]
    return bps * sem, vpb          # baterias na janela, voltas por bateria


def simular(custos, cfg, mao_de_obra=None, cv=None, baterias_por_semana=None, semanas=None, R=None, seed=None):
    """Monte Carlo: B lognormal (erro na exposicao), lambda ~ Gama posteriori (Jeffreys), X por bootstrap.
    Retorna dict por franquia: premio por 1.000 voltas (media, IC 95%), LER, % incidentes pagos,
    perda anual (media e quantis)."""
    R = R or cfg["iteracoes"]; seed = cfg["semente"] if seed is None else seed
    cv = cfg["cv_erro_exposicao"] if cv is None else cv
    rng = np.random.default_rng(seed)
    x = np.asarray(custos, float); n = len(x)
    Bmed, vpb = exposicao(cfg, baterias_por_semana, semanas)
    sem = cfg["semanas_observadas"] if semanas is None else semanas
    if cv > 0:
        s = np.sqrt(np.log(1 + cv ** 2)); B = Bmed * np.exp(rng.normal(-0.5 * s * s, s, R))
    else:
        B = np.full(R, float(Bmed))
    V = B * vpb
    lam = rng.gamma(n + cfg["prior_gama_forma"], 1.0 / V)            # posteriori Gama(N+a, V)
    X = x[rng.integers(0, n, (R, n))]                                # bootstrap do custo do incidente
    Vy = 52.0 * B / sem * vpb; Ny = rng.poisson(lam * Vy)           # volume e incidentes anuais
    out = {"n_incidentes": n, "custo_medio_incidente": float(x.mean())}
    for d in cfg["franquias"]:
        e = np.maximum(X - d, 0).mean(1); prem = 1000 * lam * e
        S = np.array([np.maximum(x[rng.integers(0, n, k)] - d, 0).sum() if k else 0.0 for k in Ny])
        out[str(d)] = {
            "premio_1000_voltas_media": float(prem.mean()),
            "premio_1000_voltas_ic95": np.percentile(prem, [2.5, 97.5]).tolist(),
            "premio_por_bateria": float((prem / 1000 * vpb).mean()),
            "LER": float(1 - e.mean() / X.mean()),
            "incidentes_pagos": float((X > d).mean()),
            "perda_anual_media": float(S.mean()),
            "perda_anual_quantis_2.5_50_95_97.5_99": np.percentile(S, [2.5, 50, 95, 97.5, 99]).tolist(),
        }
    return out


def sensibilidade(df, cfg):
    """Cenarios: mao de obra, preco das pecas, exposicao e erro na exposicao."""
    mo = cfg["mao_de_obra_por_reparo"]; res = {}
    def rodar(nome, dfx=df, **kw):
        inc = incidentes(dfx, kw.pop("mo", mo))
        r = simular(inc["custo"], cfg, **kw)
        res[nome] = {"n": r["n_incidentes"], "custo_medio": r["custo_medio_incidente"],
                     **{f"premio_d{d}": r[str(d)]["premio_1000_voltas_media"] for d in cfg["franquias"] if d in (0, 100, 300)}}
    rodar("central")
    rodar("mao de obra -50%", mo=mo * 0.5); rodar("mao de obra +50%", mo=mo * 1.5)
    for f in (0.8, 1.2):
        d2 = df.copy(); d2["custo_peca"] = d2["custo_peca"].fillna(0) * f; rodar(f"precos de pecas x{f}", dfx=d2)
    b = cfg["baterias_por_semana"]
    rodar("baterias/semana -20%", baterias_por_semana=b * 0.8); rodar("baterias/semana +20%", baterias_por_semana=b * 1.2)
    rodar("exposicao sem erro (CV 0%)", cv=0.0); rodar("exposicao com erro de 40%", cv=0.4)
    return res


def ajustes_severidade(custos):
    """Lognormal, gama e Weibull (location 0): AIC e teste de Kolmogorov-Smirnov."""
    x = np.asarray(custos, float); out = {}
    for nome, dist in (("lognormal", stats.lognorm), ("gama", stats.gamma), ("weibull", stats.weibull_min)):
        p = dist.fit(x, floc=0); ll = dist.logpdf(x, *p).sum()
        out[nome] = {"AIC": float(2 * (len(p) - 1) - 2 * ll), "ks_p": float(stats.kstest(x, dist.cdf, args=p).pvalue)}
    return out


def validacao_fora_do_tempo(inc, cfg):
    """Treina ate a data de corte e preve o periodo seguinte pela preditiva Gama-Poisson (Binomial Negativa)."""
    ini, fim, cut = (pd.Timestamp(cfg[k]) for k in ("inicio_observacao", "fim_observacao", "data_corte_validacao"))
    tr = int((inc["data"] < cut).sum()); te = int((inc["data"] >= cut).sum())
    wtr = (cut - ini).days / 7; wte = (fim - cut).days / 7
    r = tr + cfg["prior_gama_forma"]; p = wtr / (wtr + wte); nb = stats.nbinom(r, p)
    return {"treino": tr, "teste": te, "semanas_treino": wtr, "semanas_teste": wte,
            "previsto_medio": float(r * (1 - p) / p), "pi95": [int(nb.ppf(.025)), int(nb.ppf(.975))],
            "P(obs<=teste)": float(nb.cdf(te)), "P(obs>=teste)": float(1 - nb.cdf(te - 1))}


def dispersao(inc, cfg):
    """Indice de dispersao (variancia/media) e qui-quadrado por kart e por semana.
    Por kart: usa cfg["numero_karts"] (karts sem incidente contam como zero).
    Por semana: semanas ISO entre o primeiro e o ultimo incidente."""
    out = {}
    k = np.zeros(int(cfg["numero_karts"])); pk = inc.groupby("kart").size().values; k[:len(pk)] = pk
    wk = inc.groupby(inc["data"].dt.isocalendar().week).size()
    w = pd.Series(0, index=range(int(wk.index.min()), int(wk.index.max()) + 1)); w.loc[wk.index] = wk.values
    for nome, s in (("por_kart", pd.Series(k)), ("por_semana", w)):
        m = s.mean(); chi = ((s - m) ** 2).sum() / m; gl = len(s) - 1
        out[nome] = {"media": float(m), "indice": float(s.var(ddof=1) / m), "qui2": float(chi), "gl": gl, "p": float(1 - stats.chi2.cdf(chi, gl))}
    return out
