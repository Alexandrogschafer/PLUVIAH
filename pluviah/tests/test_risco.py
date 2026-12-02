import pytest

from risco import risco_falha, tr_para_risco, tabela_risco


def test_risco_um_ano_igual_a_1_sobre_tr():
    assert risco_falha(10, 1) == pytest.approx(0.10)


def test_risco_tr10_em_10_anos():
    # 1 − 0,9^10 = 0,6513
    assert risco_falha(10, 10) == pytest.approx(0.6513, abs=1e-4)


def test_risco_tr100_em_50_anos():
    # 1 − 0,99^50 = 0,3950
    assert risco_falha(100, 50) == pytest.approx(0.3950, abs=1e-4)


def test_tr_para_risco_e_inverso():
    for tr, n in [(10, 10), (25, 50), (100, 30)]:
        assert tr_para_risco(risco_falha(tr, n), n) == pytest.approx(tr)


def test_tr_para_risco_valor_conhecido():
    # risco de 10% em 50 anos exige TR ≈ 475 anos
    assert tr_para_risco(0.10, 50) == pytest.approx(475.06, abs=0.01)


def test_tabela_cresce_com_vida_util_e_cai_com_tr():
    t = tabela_risco()
    assert (t.diff(axis=1).iloc[:, 1:] > 0).all().all()
    assert (t.diff().iloc[1:] < 0).all().all()


def test_valores_invalidos():
    with pytest.raises(ValueError):
        risco_falha(0.5, 10)
    with pytest.raises(ValueError):
        tr_para_risco(1.0, 10)
