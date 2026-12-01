# tc_metodos.py
"""
Comparação de fórmulas de tempo de concentração.

Fórmulas, unidades e bacias de origem conforme Silveira (2005), Tabelas 1, 2, 4, 7 e 11:
SILVEIRA, A. L. L. Desempenho de fórmulas de tempo de concentração em bacias urbanas e
rurais. RBRH, v. 10, n. 1, p. 5-23, 2005.

Todas as fórmulas estão na forma uniformizada pelo autor: Tc em horas, A em km²,
L em km e S em m/m. As funções abaixo devolvem Tc em minutos.
"""
import math

import pandas as pd

# Fator k do DNOS (Silveira, 2005, Tabela 2, a partir de Mello, 1973)
K_DNOS = {
    "Areno-argiloso, vegetação intensa, elevada absorção": 2.0,
    "Comum, coberto de vegetação, absorção apreciável": 3.0,
    "Argiloso, coberto de vegetação, absorção média": 4.0,
    "Com vegetação média, pouca absorção": 4.5,
    "Em rocha, escassa vegetação, baixa absorção": 5.0,
    "Rochoso, vegetação rala, reduzida absorção": 5.5,
}

# Retardância N de Kerby-Hathaway (Silveira, 2005, Tabela 4, a partir de Wanielista et al., 1997)
N_KERBY = {
    "Pavimento alisado": 0.02,
    "Cobertura com grama rala": 0.3,
    "Cobertura com grama média": 0.4,
    "Cobertura com grama espessa": 0.8,
}


def _h_para_min(tc_h):
    return tc_h * 60.0


# Cada método: função de (A, L, S, p) -> Tc (h), origem e faixa da bacia de origem
# (Silveira, 2005, Tabela 7; None = sem informação na fonte). Faixas: área (km²),
# declividade (m/m), comprimento (km).
METODOS = {
    "Kirpich": dict(
        f=lambda A, L, S, p: 0.0663 * L**0.77 * S**-0.385, origem="Rural",
        area=(0, 0.45), decl=(0.03, 0.10), comp=(0, 1.2), usa=()),
    "Ven te Chow": dict(
        f=lambda A, L, S, p: 0.160 * L**0.64 * S**-0.32, origem="Rural",
        area=(1.1, 19), decl=None, comp=None, usa=()),
    "Corps of Engineers": dict(
        f=lambda A, L, S, p: 0.191 * L**0.76 * S**-0.19, origem="Rural",
        area=(0, 12000), decl=(0, 0.14), comp=(0, 257), usa=()),
    "Dooge": dict(
        f=lambda A, L, S, p: 0.365 * A**0.41 * S**-0.17, origem="Rural",
        area=(140, 930), decl=None, comp=None, usa=()),
    "Johnstone": dict(
        f=lambda A, L, S, p: 0.462 * L**0.5 * S**-0.25, origem="Rural",
        area=(65, 4200), decl=None, comp=None, usa=()),
    "Giandotti": dict(
        f=lambda A, L, S, p: 0.0559 * (4.0 * A**0.5 + 1.5 * L) * L**-0.5 * S**-0.5, origem="Rural",
        area=None, decl=None, comp=None, usa=()),
    "Pasini": dict(
        f=lambda A, L, S, p: 0.107 * A**0.333 * L**0.333 * S**-0.5, origem="Rural",
        area=None, decl=None, comp=None, usa=()),
    "Ventura": dict(
        f=lambda A, L, S, p: 0.127 * A**0.5 * S**-0.5, origem="Rural",
        area=None, decl=None, comp=None, usa=()),
    "Picking": dict(
        f=lambda A, L, S, p: 0.0883 * L**0.667 * S**-0.333, origem="Rural",
        area=None, decl=None, comp=None, usa=()),
    "SCS Lag": dict(
        f=lambda A, L, S, p: 0.057 * (1000.0 / p["CN"] - 9) ** 0.7 * L**0.8 * S**-0.5, origem="Rural",
        area=(0, 8.1), decl=None, comp=None, usa=("CN",)),
    "DNOS": dict(
        f=lambda A, L, S, p: 0.419 / p["k"] * A**0.3 * L**0.2 * S**-0.4, origem="Rural",
        area=(0, 0.45), decl=(0.03, 0.10), comp=(0, 1.2), usa=("k",)),
    "George Ribeiro": dict(
        f=lambda A, L, S, p: 0.222 / (1.05 - 0.2 * p["p_mata"]) * L * S**-0.04, origem="Rural",
        area=(0, 19000), decl=(0.01, 0.10), comp=(0, 250), usa=("p_mata",)),
    "Onda Cinemática": dict(
        f=lambda A, L, S, p: 7.35 * p["n"]**0.6 * p["i"]**-0.4 * L**0.6 * S**-0.3, origem="Parcela",
        area=None, decl=None, comp=(0, 0.03), usa=("n", "i")),
    "Kerby-Hathaway": dict(
        f=lambda A, L, S, p: 0.619 * p["N"]**0.47 * L**0.47 * S**-0.235, origem="Parcela",
        area=(0, 0.05), decl=(0, 0.01), comp=(0, 0.37), usa=("N",)),
    "FAA": dict(
        f=lambda A, L, S, p: 0.37 * (1.1 - p["C"]) * L**0.5 * S**-0.333, origem="Parcela",
        area=None, decl=None, comp=None, usa=("C",)),
    "Schaake": dict(
        f=lambda A, L, S, p: 0.0828 * L**0.24 * S**-0.16 * p["Aimp"]**-0.26, origem="Urbana",
        area=(0, 0.7), decl=(0, 0.07), comp=(0, 1.8), usa=("Aimp",)),
    "Carter": dict(
        f=lambda A, L, S, p: 0.0977 * L**0.6 * S**-0.3, origem="Urbana",
        area=(0, 21), decl=(0, 0.005), comp=(0, 12), usa=()),
    "Desbordes": dict(
        f=lambda A, L, S, p: 0.0869 * A**0.3039 * S**-0.3832 * p["Aimp"]**-0.4523, origem="Urbana",
        area=(0, 51), decl=(0, 0.07), comp=(0, 18), usa=("Aimp",)),
}

# Recomendações de Silveira (2005, Tabela 11): ordem de preferência e área com bons resultados
RECOMENDACOES = {
    "Corps of Engineers": "1ª para bacias rurais (até 12.000 km²)",
    "Ven te Chow": "2ª para bacias rurais (até 12.000 km²)",
    "Onda Cinemática": "3ª para bacias rurais (até 12.000 km²)",
    "Kirpich": "4ª para bacias rurais (até 12.000 km²); 3ª para urbanas (até 2.700 ha)",
    "Carter": "1ª para bacias urbanas (até 1.100 ha)",
    "Schaake": "2ª para bacias urbanas (até 62 ha)",
    "Desbordes": "4ª para bacias urbanas (até 5.100 ha)",
}


def _faixa_txt(faixa, unidade, escala=1.0):
    if faixa is None:
        return None
    lo, hi = faixa
    return f"< {hi * escala:g} {unidade}" if lo == 0 else f"{lo * escala:g}–{hi * escala:g} {unidade}"


def _dentro(valor, faixa):
    return faixa is None or faixa[0] <= valor <= faixa[1]


def comparar_metodos(A_km2, L_km, S_m_m, parametros):
    """
    Tc (min) por todas as fórmulas, com a origem, a faixa das bacias de origem e se a bacia
    informada está dentro dela. parametros: dict com CN, k, p_mata, n, i (mm/h), N, C e Aimp.
    Fórmulas com Aimp ficam de fora quando Aimp = 0 (a fórmula não admite área impermeável nula).
    """
    if A_km2 <= 0 or L_km <= 0 or S_m_m <= 0:
        raise ValueError("Área, comprimento e declividade devem ser positivos.")
    linhas = []
    for nome, m in METODOS.items():
        if "Aimp" in m["usa"] and not parametros.get("Aimp"):
            continue
        tc = _h_para_min(m["f"](A_km2, L_km, S_m_m, parametros))
        faixas = [_faixa_txt(m["area"], "km²"), _faixa_txt(m["decl"], "%", 100), _faixa_txt(m["comp"], "km")]
        tem_info = any(faixas)
        dentro = _dentro(A_km2, m["area"]) and _dentro(S_m_m, m["decl"]) and _dentro(L_km, m["comp"])
        linhas.append({
            "Método": nome,
            "Tc (min)": tc,
            "Origem": m["origem"],
            "Bacias de origem": "; ".join(f for f in faixas if f) or "sem informação",
            "Dentro da faixa": ("sim" if dentro else "não") if tem_info else "—",
            "Recomendação (Silveira, 2005)": RECOMENDACOES.get(nome, ""),
        })
    return pd.DataFrame(linhas).sort_values("Tc (min)").reset_index(drop=True)
