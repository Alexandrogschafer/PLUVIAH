# tests/test_microdrenagem_referencias.py
import pytest

from microdrenagem import capacidade_sarjeta, largura_para_vazao, fator_reducao_sarjeta, boca_de_lobo_guia
from referencias import CN_SUDERHSA, NORMAS, TR_RECOMENDADO, V_MAX_REVESTIMENTO, C_SUDERHSA


def test_sarjeta_hec22_e_inversao():
    q = capacidade_sarjeta(0.016, 0.02, 0.01, 2.5)
    assert q == pytest.approx(0.376 / 0.016 * 0.02 ** (5 / 3) * 0.01 ** 0.5 * 2.5 ** (8 / 3))
    assert largura_para_vazao(q, 0.016, 0.02, 0.01) == pytest.approx(2.5)
    with pytest.raises(ValueError):
        capacidade_sarjeta(0.016, 0.02, 0.0, 2.5)


@pytest.mark.parametrize("sl, esperado", [(0.004, 0.50), (0.02, 0.80), (0.05, 0.50), (0.07, 0.335), (0.10, 0.20),
                                           (0.002, 0.50), (0.15, 0.20)])
def test_fator_de_reducao_da_sarjeta(sl, esperado):
    assert fator_reducao_sarjeta(sl) == pytest.approx(esperado)


def test_boca_de_lobo_de_guia():
    assert boca_de_lobo_guia(1.0, 0.10) == pytest.approx(1.7 * 0.1 ** 1.5)


def test_tabelas_de_referencia_coerentes():
    for col in "ABCD":
        assert CN_SUDERHSA[col].between(25, 98).all()
    # CN cresce do grupo A para o D em cada uso
    assert (CN_SUDERHSA[["A", "B", "C", "D"]].diff(axis=1).iloc[:, 1:] >= 0).all().all()
    assert all(lo <= rec <= hi for _, rec, lo, hi in C_SUDERHSA)
    assert all(a <= b for a, b in V_MAX_REVESTIMENTO.values())
    assert {"Legislação federal", "Norma ABNT", "Especificação DNIT", "Manual técnico", "Norma internacional",
            "Guia internacional"} == set(NORMAS["Tipo"])
    assert NORMAS["Documento"].is_unique
    assert not TR_RECOMENDADO["Fonte"].eq("").any()
