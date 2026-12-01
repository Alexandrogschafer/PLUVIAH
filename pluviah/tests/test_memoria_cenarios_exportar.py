# tests/test_memoria_cenarios_exportar.py
import math

import pandas as pd
import pytest

from memoria import (num, para_pdf, memoria_kirpich, memoria_giandotti, memoria_racional,
                     memoria_quantil, memoria_equacao, memoria_conduto)
from tc import calcular_tc_kirpich, calcular_tc_giandotti
from idf import quantil
from cenarios import tabela_cenarios
from exportar import csv_ptbr, excel


def test_numero_no_formato_brasileiro():
    assert num(1234.5678, 2) == "1.234,57"
    assert num(0.013, 3) == "0,013"


def test_memorias_mostram_o_resultado_calculado():
    tc = calcular_tc_kirpich(500, 0.05)
    assert num(tc) in memoria_kirpich(500, 0.05, tc)[-1]
    tg = calcular_tc_giandotti(10, 5, 100)
    assert "151,12 min" in memoria_giandotti(10, 5, 100, tg)[-1]
    assert "0,376 m³/s" in memoria_racional(0.6, 45.08, 5.0, 0.6 * 45.08 * 5 / 360)[-1]


@pytest.mark.parametrize("dist,params", [
    ("Gumbel", (31.69, 5.95)), ("Log-Pearson III", (1.537, 0.092, 0.185)), ("GEV", (0.1, 31.7, 5.96)),
])
def test_memoria_do_quantil_confere_com_a_funcao(dist, params):
    p = quantil(dist, params, 10)
    linhas = memoria_quantil(dist, params, 10, 1.0, p)
    assert num(p) in " ".join(linhas)


def test_memoria_vai_para_o_pdf_sem_simbolos_fora_do_latin1():
    linhas = (memoria_giandotti(10, 5, 100, 151.12) + memoria_quantil("GEV", (0.1, 31.7, 5.96), 10, 1, 45.0)
              + memoria_conduto(0.3, 0.013, 0.01, 0.459, 500, 0.378, 0.67, 0.15, 2.0)
              + memoria_equacao(1000, 0.15, 10, 0.8, 10, 60, 47.21))
    for linha in linhas:
        para_pdf(linha).encode("latin-1")   # não pode levantar erro
    assert "raiz" in para_pdf("√A")


def test_cenarios_tr_maior_da_vazao_e_diametro_maiores():
    eq = {"K": 1000.0, "a": 0.15, "b": 10.0, "c": 0.8}
    base = {"TR": 10, "C": 0.6, "A_ha": 20.0, "n": 0.013, "S": 0.01}
    tab = tabela_cenarios(eq, 15.0, base, "TR", [2, 10, 50])
    assert tab["Q (m³/s)"].is_monotonic_increasing
    dn = [int(x.split()[1]) for x in tab["DN adotado"]]
    assert dn == sorted(dn)
    tab_s = tabela_cenarios(eq, 15.0, base, "S", [0.005, 0.02])
    assert tab_s["Q (m³/s)"].nunique() == 1            # S não muda a vazão
    assert int(tab_s["DN adotado"].iloc[0].split()[1]) >= int(tab_s["DN adotado"].iloc[1].split()[1])


def test_exportacao_csv_e_excel():
    df = pd.DataFrame({"TR (anos)": [2, 10], "i (mm/h)": [33.9, 45.1]})
    texto = csv_ptbr(df).decode("utf-8-sig")
    assert "TR (anos);i (mm/h)" in texto and "45,1" in texto
    assert excel(df)[:2] == b"PK"
