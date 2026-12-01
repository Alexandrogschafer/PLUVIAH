# chuvas_intensas.py
"""
Equação de chuvas intensas, desagregação de chuvas diárias e hietograma de projeto.

A equação usada é a forma mais comum no Brasil:
    i = K · TR^a / (t + b)^c
com i em mm/h, TR em anos e t (duração) em minutos.
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

from config import (COEF_24H_1DIA, COEF_SOBRE_24H, COEF_30MIN_1H, DURACOES_SERIE_HORARIA_H,
                    DURACOES_DESAGREGACAO_H, TRS_PADRAO, CORRIGIR_INTERVALO_FIXO)
from idf import _passo_horas, calculate_annual_maxima, cobertura_anual, selecionar_anos, ajustar_distribuicao, quantil
from data_handler import serie_diaria


# -----------------------------------------------------------------------------
# Desagregação de chuvas diárias
# -----------------------------------------------------------------------------
def coeficiente_desagregacao(duracao_h):
    """
    Razão entre a chuva de duracao_h horas e a chuva de 1 dia (DAEE/CETESB, 1980).
    Ex.: 1 h -> 0,42 × 1,14; 30 min -> 0,74 × 0,42 × 1,14.
    """
    if duracao_h == 24:
        return COEF_24H_1DIA
    if duracao_h in COEF_SOBRE_24H:
        return COEF_SOBRE_24H[duracao_h] * COEF_24H_1DIA
    if duracao_h == 0.5:
        return COEF_30MIN_1H * COEF_SOBRE_24H[1] * COEF_24H_1DIA
    raise ValueError(f"Não há coeficiente de desagregação para {duracao_h} h.")


def duracoes_disponiveis(df):
    """Durações (h) que podem ser analisadas: as da série horária ou as da desagregação."""
    return DURACOES_DESAGREGACAO_H if serie_diaria(df) else DURACOES_SERIE_HORARIA_H


def fator_intervalo_fixo(n_intervalos):
    """
    Fator de Weiss (1964), n/(n − 1/8): razão esperada entre a máxima em janela contínua e a
    máxima obtida de n intervalos fixos de registro (1,143 para n = 1; 1,005 para n = 24).
    """
    return n_intervalos / (n_intervalos - 0.125)


def fator_da_serie(df, duracao_h, corrigir_intervalo=CORRIGIR_INTERVALO_FIXO):
    """Fator de intervalo fixo aplicado às máximas de duracao_h de uma série horária (1 se desligado)."""
    if not corrigir_intervalo or serie_diaria(df):
        return 1.0
    n = max(1, int(round(duracao_h / _passo_horas(df.index))))
    return fator_intervalo_fixo(n)


def maximas_anuais(df, duracao_h, corrigir_intervalo=CORRIGIR_INTERVALO_FIXO):
    """
    Máximas anuais para a duração.
    - Série diária: máxima de 1 dia multiplicada pelo coeficiente de desagregação (DAEE/CETESB, 1980).
    - Série horária: soma móvel, multiplicada pelo fator de intervalo fixo de Weiss (1964) quando
      corrigir_intervalo é True. Durações menores que o passo da série (30 min numa série horária)
      vêm da máxima de 1 h multiplicada por COEF_30MIN_1H.
    """
    if serie_diaria(df):
        max_1dia = calculate_annual_maxima(df, 24)
        return max_1dia * coeficiente_desagregacao(duracao_h)
    if duracao_h < _passo_horas(df.index):
        if duracao_h != 0.5:
            raise ValueError(f"Não há coeficiente para obter {duracao_h} h de uma série com este passo.")
        return maximas_anuais(df, 1, corrigir_intervalo) * COEF_30MIN_1H
    return calculate_annual_maxima(df, duracao_h) * fator_da_serie(df, duracao_h, corrigir_intervalo)


def selecionar_maximas(df, duracao_h, cobertura_minima, corrigir_intervalo=CORRIGIR_INTERVALO_FIXO):
    """Máximas anuais usadas e excluídas pelo critério de cobertura (%)."""
    return selecionar_anos(maximas_anuais(df, duracao_h, corrigir_intervalo), cobertura_anual(df), cobertura_minima)


# -----------------------------------------------------------------------------
# Tabela IDF de todas as durações e ajuste da equação
# -----------------------------------------------------------------------------
def tabela_idf(df, distribuicao, cobertura_minima, trs=TRS_PADRAO, duracoes=None,
               corrigir_intervalo=CORRIGIR_INTERVALO_FIXO):
    """
    Intensidades (mm/h) estimadas pela distribuição escolhida, para cada duração e TR.
    Só o ajuste (sem testes de aderência), para ser rápido. Devolve um DataFrame com
    as colunas 'Duração (min)', 'TR (anos)', 'P (mm)', 'i (mm/h)' e o número de anos usados.
    """
    duracoes = duracoes or duracoes_disponiveis(df)
    linhas, n_anos = [], {}
    for d in duracoes:
        usadas, _ = selecionar_maximas(df, d, cobertura_minima, corrigir_intervalo)
        n_anos[d] = len(usadas)
        if len(usadas) < 5:
            continue
        params = ajustar_distribuicao(distribuicao, usadas.values)
        for tr in trs:
            p = quantil(distribuicao, params, tr)
            linhas.append({"Duração (min)": d * 60, "TR (anos)": tr, "P (mm)": p, "i (mm/h)": p / d})
    return pd.DataFrame(linhas), n_anos


def _regressao_para_b(t_min, tr, i, b):
    """Para b fixo, ln i = ln K + a ln TR − c ln(t + b) é linear: mínimos quadrados."""
    X = np.column_stack([np.ones_like(t_min), np.log(tr), -np.log(t_min + b)])
    y = np.log(i)
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    residuo = y - X @ coef
    return coef, float(residuo @ residuo)


def ajustar_equacao_idf(tabela, b_max=120.0):
    """
    Ajusta i = K·TR^a/(t+b)^c às intensidades da tabela IDF (colunas 'Duração (min)',
    'TR (anos)', 'i (mm/h)'), por mínimos quadrados em escala logarítmica. Para cada b a
    regressão é linear; b é escolhido no intervalo [0, b_max] minutos pelo menor resíduo.
    Retorna dict com K, a, b, c, R² (em ln i), erro relativo máximo e faixa de validade.
    """
    t = tabela["Duração (min)"].to_numpy(float)
    tr = tabela["TR (anos)"].to_numpy(float)
    i = tabela["i (mm/h)"].to_numpy(float)
    res = minimize_scalar(lambda b: _regressao_para_b(t, tr, i, b)[1], bounds=(0.0, b_max), method="bounded")
    b = float(res.x)
    # o mínimo pode estar na borda: compara com b = 0
    if _regressao_para_b(t, tr, i, 0.0)[1] <= _regressao_para_b(t, tr, i, b)[1]:
        b = 0.0
    (lnK, a, c), sse = _regressao_para_b(t, tr, i, b)
    K = float(np.exp(lnK))
    estimado = intensidade_equacao(K, a, b, c, tr, t)
    y = np.log(i)
    r2 = 1 - sse / float(((y - y.mean()) ** 2).sum())
    return {
        "K": K, "a": float(a), "b": b, "c": float(c), "R2": float(r2),
        "erro_rel_max": float(np.max(np.abs(estimado - i) / i)),
        "t_min": float(t.min()), "t_max": float(t.max()),
        "tr_min": float(tr.min()), "tr_max": float(tr.max()),
    }


def intensidade_equacao(K, a, b, c, tr, t_min):
    """Intensidade (mm/h) pela equação de chuvas intensas, com t em minutos e TR em anos."""
    return K * np.power(tr, a) / np.power(np.asarray(t_min, dtype=float) + b, c)


# -----------------------------------------------------------------------------
# Hietograma de projeto pelo método dos blocos alternados
# -----------------------------------------------------------------------------
def hietograma_blocos_alternados(K, a, b, c, tr, duracao_total_min, intervalo_min):
    """
    Hietograma de projeto pelo método dos blocos alternados (CHOW; MAIDMENT; MAYS, 1988):
    a altura acumulada para cada múltiplo do intervalo vem da equação de chuvas intensas;
    os incrementos são ordenados com o maior no bloco central e os demais, em ordem
    decrescente, alternadamente à direita e à esquerda dele.
    Retorna DataFrame com o início e o fim de cada intervalo (min) e a altura (mm).
    """
    n = int(round(duracao_total_min / intervalo_min))
    if n < 1:
        raise ValueError("A duração total deve ser maior ou igual ao intervalo.")
    tempos = intervalo_min * np.arange(1, n + 1)
    acumulada = intensidade_equacao(K, a, b, c, tr, tempos) * tempos / 60.0
    incrementos = np.diff(np.concatenate([[0.0], acumulada]))
    ordem = np.sort(incrementos)[::-1]

    posicoes = []
    centro = (n - 1) // 2
    posicoes.append(centro)
    k = 1
    while len(posicoes) < n:
        for p in (centro + k, centro - k):   # direita, depois esquerda
            if 0 <= p < n and len(posicoes) < n:
                posicoes.append(p)
        k += 1
    blocos = np.zeros(n)
    for valor, p in zip(ordem, posicoes):
        blocos[p] = valor

    inicio = intervalo_min * np.arange(n)
    return pd.DataFrame({
        "Início (min)": inicio,
        "Fim (min)": inicio + intervalo_min,
        "Altura (mm)": blocos,
        "Intensidade (mm/h)": blocos * 60.0 / intervalo_min,
        "Acumulada (mm)": np.cumsum(blocos),
    })
