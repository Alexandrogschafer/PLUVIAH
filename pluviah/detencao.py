# detencao.py
"""
Pré-dimensionamento do volume de um reservatório de detenção pelo método da curva envelope
(SILVEIRA; GOLDENFUM, 2007): o volume é a maior diferença entre o volume afluente,
calculado com a equação de chuvas intensas e o Método Racional, e o volume efluente,
com a vazão de saída constante.
"""
import numpy as np
import pandas as pd

from chuvas_intensas import intensidade_equacao


def volume_curva_envelope(equacao, TR, C, A_ha, Q_saida_m3s, t_max_min=1440.0, passo_min=1.0):
    """
    V(t) = [C·i(TR, t)·A/360 − Qs]·60·t  (m³), com t em minutos, i em mm/h, A em ha, Qs em m³/s.
    Retorna (DataFrame com as curvas, resumo com o volume máximo e a duração crítica).
    """
    t = np.arange(passo_min, t_max_min + passo_min, passo_min)
    i = intensidade_equacao(equacao["K"], equacao["a"], equacao["b"], equacao["c"], TR, t)
    v_entrada = C * i * A_ha / 360.0 * 60.0 * t
    v_saida = Q_saida_m3s * 60.0 * t
    dif = v_entrada - v_saida
    k = int(np.argmax(dif))
    df = pd.DataFrame({"Duração (min)": t, "Volume afluente (m³)": v_entrada,
                       "Volume efluente (m³)": v_saida, "Diferença (m³)": dif})
    resumo = {
        "Volume de detenção (m³)": float(max(dif[k], 0.0)),
        "Duração crítica (min)": float(t[k]),
        "Intensidade na duração crítica (mm/h)": float(i[k]),
        "no_limite": k == len(t) - 1,
    }
    return df, resumo
