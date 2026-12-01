# tests/test_metodos_v11.py
"""Testes de tc_metodos, diagnosticos, scs, detencao, C ponderado e dados de exemplo."""
import math
import os

import numpy as np
import pandas as pd
import pytest

from tc import calcular_tc_kirpich
from tc_metodos import comparar_metodos, METODOS
from diagnosticos import grubbs_beck, mann_kendall, consistencia_entre_duracoes
from scs import armazenamento, escoamento, chuva_efetiva, hu_triangular, hidrograma
from detencao import volume_curva_envelope
from racional import c_ponderado
from data_handler import load_data

PARAM = dict(CN=80, k=3.0, p_mata=0.0, n=0.03, i=35.0, N=0.4, C=0.6, Aimp=0.4)


def test_kirpich_de_silveira_igual_ao_do_modulo_tc():
    tc_silveira = METODOS["Kirpich"]["f"](0.5, 0.8, 0.02, PARAM) * 60
    assert tc_silveira == pytest.approx(calcular_tc_kirpich(800, 0.02), rel=1e-3)


def test_ven_te_chow_valor_de_referencia():
    # Tc (h) = 0,160·L^0,64·S^-0,32 (Silveira, 2005)
    esperado = 0.160 * 2.0**0.64 * 0.01**-0.32 * 60
    assert METODOS["Ven te Chow"]["f"](1, 2.0, 0.01, PARAM) * 60 == pytest.approx(esperado)


def test_comparar_metodos_ordena_e_marca_faixa():
    df = comparar_metodos(0.3, 0.8, 0.05, PARAM)
    assert list(df["Tc (min)"]) == sorted(df["Tc (min)"])
    assert df.loc[df["Método"] == "Kirpich", "Dentro da faixa"].item() == "sim"
    assert df.loc[df["Método"] == "Dooge", "Dentro da faixa"].item() == "não"
    sem_aimp = comparar_metodos(0.3, 0.8, 0.05, PARAM | {"Aimp": 0.0})
    assert "Schaake" not in set(sem_aimp["Método"])


def test_grubbs_beck_kn_tabelado_e_atipico():
    serie = pd.Series([30, 32, 35, 31, 29, 33, 34, 36, 30, 31, 32, 33, 150.0], index=range(2000, 2013))
    gb = grubbs_beck(serie)
    # K_N tabelado no Bulletin 17B para N = 13: 2,175
    assert gb["K_N"] == pytest.approx(2.175, abs=0.002)
    assert [a for a, _ in gb["altos"]] == [2012]


def test_mann_kendall_detecta_tendencia_e_sen():
    anos = range(2000, 2020)
    serie = pd.Series([10 + 2 * k for k in range(20)], index=anos, dtype=float)
    mk = mann_kendall(serie)
    assert mk["S"] == 190
    assert mk["p"] < 0.001
    assert mk["sen_mm_ano"] == pytest.approx(2.0)


def test_consistencia_entre_duracoes():
    tab = pd.DataFrame({"Duração (min)": [60, 120, 180] * 2, "TR (anos)": [10] * 3 + [100] * 3,
                        "P (mm)": [40, 60, 70, 60, 90, 80]})
    prob = consistencia_entre_duracoes(tab)
    assert len(prob) == 1 and prob.iloc[0]["TR (anos)"] == 100


def test_scs_escoamento_e_conservacao_de_volume():
    assert armazenamento(80) == pytest.approx(63.5)
    assert escoamento(100, 80) == pytest.approx((100 - 12.7) ** 2 / (100 - 12.7 + 63.5))
    assert escoamento(10, 80) == 0.0
    alturas = [5, 10, 30, 10, 5]
    assert chuva_efetiva(alturas, 80).sum() == pytest.approx(escoamento(60, 80))
    t, u, tp, qp, tb = hu_triangular(2.0, 1.0, 0.1)
    assert tp == pytest.approx(0.65)
    assert qp == pytest.approx(0.208 * 2.0 / 0.65)
    # volume do HU de 1 mm sobre 2 km² = 2000 m³ (0,208 é arredondado: tolerância de 1%)
    assert np.trapezoid(u, t * 3600) == pytest.approx(2000, rel=0.01)
    hid, res = hidrograma(alturas, 80, 2.0, 1.0, 0.1)
    vol = hid["Vazão (m³/s)"].sum() * 0.1 * 3600
    assert vol == pytest.approx(res["Volume escoado (m³)"], rel=0.01)


def test_curva_envelope_maximo_e_qs_nulo():
    eq = dict(K=1000.0, a=0.15, b=10.0, c=0.8)
    curva, res = volume_curva_envelope(eq, 10, 0.8, 10.0, 0.2)
    assert res["Volume de detenção (m³)"] == pytest.approx(curva["Diferença (m³)"].max())
    assert 1 < res["Duração crítica (min)"] < 1440 and not res["no_limite"]
    _, res0 = volume_curva_envelope(eq, 10, 0.8, 10.0, 0.0)
    assert res0["no_limite"]                      # sem saída, o volume cresce sempre


def test_c_ponderado():
    assert c_ponderado([1, 3], [0.9, 0.1]) == pytest.approx(0.3)
    with pytest.raises(ValueError):
        c_ponderado([0, 0], [0.5, 0.5])


def test_serie_de_exemplo_carrega():
    caminho = os.path.join(os.path.dirname(__file__), "..", "..", "dados", "exemplo_A827_Bage_2007-2025.csv.gz")
    df = load_data(caminho)
    assert df.index.min().year == 2007 and df.index.max().year == 2025
    assert len(df) > 150000
