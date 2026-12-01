# diagnosticos.py
"""
Diagnósticos da série de máximas anuais e das curvas IDF:
- valores atípicos pelo teste de Grubbs-Beck (Bulletin 17B);
- tendência pelo teste de Mann-Kendall, com a declividade de Sen;
- consistência entre durações (a chuva não pode diminuir quando a duração aumenta).
"""
import math

import numpy as np
import pandas as pd
from scipy.stats import norm


def grubbs_beck(maximas):
    """
    Teste de Grubbs-Beck para valores atípicos altos e baixos, em escala log10, ao nível de 10%,
    como no Bulletin 17B (INTERAGENCY ADVISORY COMMITTEE ON WATER DATA, 1982):
        K_N = −0,9043 + 3,345·√(log N) − 0,4046·log N   (aproximação válida para 10 ≤ N ≤ 149)
        limite alto  = 10^(média + K_N·s);   limite baixo = 10^(média − K_N·s)
    Retorna dict com K_N, limites (mm) e os anos acima e abaixo deles.
    """
    serie = pd.Series(maximas).dropna()
    serie = serie[serie > 0]
    n = len(serie)
    if n < 10:
        return {"n": n, "valido": False, "motivo": "O teste exige pelo menos 10 anos."}
    logs = np.log10(serie.values)
    m, s = logs.mean(), logs.std(ddof=1)
    kn = -0.9043 + 3.345 * math.sqrt(math.log10(n)) - 0.4046 * math.log10(n)
    alto, baixo = 10 ** (m + kn * s), 10 ** (m - kn * s)
    return {
        "n": n, "valido": True, "K_N": kn, "limite_alto": alto, "limite_baixo": baixo,
        "altos": [(int(a), float(v)) for a, v in serie.items() if v > alto],
        "baixos": [(int(a), float(v)) for a, v in serie.items() if v < baixo],
        "aviso": "Aproximação de K_N fora da faixa de 10 a 149 anos." if n > 149 else None,
    }


def mann_kendall(maximas):
    """
    Teste de Mann-Kendall para tendência monotônica (MANN, 1945; KENDALL, 1975), bilateral,
    com correção para empates e de continuidade, e declividade de Sen (SEN, 1968), em mm/ano.
    A série deve estar indexada por ano.
    """
    serie = pd.Series(maximas).dropna().sort_index()
    x = serie.values.astype(float)
    anos = serie.index.values.astype(float)
    n = len(x)
    if n < 4:
        return {"n": n, "valido": False, "motivo": "O teste exige pelo menos 4 anos."}
    s = 0
    inclinacoes = []
    for i in range(n - 1):
        dif = x[i + 1:] - x[i]
        s += int(np.sign(dif).sum())
        inclinacoes.extend(dif / (anos[i + 1:] - anos[i]))
    _, contagens = np.unique(x, return_counts=True)
    var_s = (n * (n - 1) * (2 * n + 5) - sum(t * (t - 1) * (2 * t + 5) for t in contagens)) / 18.0
    if s > 0:
        z = (s - 1) / math.sqrt(var_s)
    elif s < 0:
        z = (s + 1) / math.sqrt(var_s)
    else:
        z = 0.0
    p = 2 * (1 - norm.cdf(abs(z)))
    return {"n": n, "valido": True, "S": s, "Z": z, "p": p, "sen_mm_ano": float(np.median(inclinacoes))}


def consistencia_entre_duracoes(tabela):
    """
    Pares de durações consecutivas em que a precipitação estimada diminui com a duração,
    para cada TR. tabela: colunas 'Duração (min)', 'TR (anos)' e 'P (mm)' (de tabela_idf).
    """
    problemas = []
    for tr, grupo in tabela.sort_values("Duração (min)").groupby("TR (anos)"):
        d, p = grupo["Duração (min)"].values, grupo["P (mm)"].values
        for k in range(len(d) - 1):
            if p[k] > p[k + 1]:
                problemas.append({"TR (anos)": tr, "Duração menor (min)": d[k], "P menor duração (mm)": p[k],
                                  "Duração maior (min)": d[k + 1], "P maior duração (mm)": p[k + 1]})
    return pd.DataFrame(problemas)
