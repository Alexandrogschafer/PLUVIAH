# cenarios.py
"""Comparação de cenários: efeito de TR, C, n e S sobre intensidade, vazão e diâmetro."""
import pandas as pd

from chuvas_intensas import intensidade_equacao
from racional import calcular_vazao_racional
from manning import dimensionar_conduto_circular, razao_enchimento_conduto_circular

PARAMETROS = {
    "TR": "Período de retorno TR (anos)",
    "C": "Coeficiente de escoamento C",
    "n": "Coeficiente de Manning n",
    "S": "Declividade do conduto S (m/m)",
}


def calcular_cenario(equacao, tc_min, TR, C, A_ha, n, S, d_min_mm=300, criterio_yD=0.85):
    """Um cenário completo: i (equação, t = tc) → Q (Racional) → DN e y/D (Manning)."""
    i = float(intensidade_equacao(equacao["K"], equacao["a"], equacao["b"], equacao["c"], TR, tc_min))
    Q = calcular_vazao_racional(C, i, A_ha)
    dn, _ = dimensionar_conduto_circular(Q, n, S, d_min_mm=d_min_mm, criterio_yD=criterio_yD)
    yD = razao_enchimento_conduto_circular(Q, dn / 1000.0, n, S, criterio_max=criterio_yD)[0] if dn else None
    return {"i (mm/h)": i, "Q (m³/s)": Q, "DN adotado": f"DN {dn}" if dn else "nenhum DN da série atende",
            "y/D": yD}


def tabela_cenarios(equacao, tc_min, base, parametro, valores, d_min_mm=300, criterio_yD=0.85):
    """
    Varia um parâmetro (TR, C, n ou S) mantendo os demais no caso-base e devolve uma linha
    por valor. base: dict com TR, C, A_ha, n e S.
    """
    linhas = []
    for v in valores:
        caso = dict(base)
        caso[parametro] = v
        r = calcular_cenario(equacao, tc_min, caso["TR"], caso["C"], caso["A_ha"], caso["n"], caso["S"],
                             d_min_mm, criterio_yD)
        linhas.append({PARAMETROS[parametro]: v, **r})
    return pd.DataFrame(linhas)
