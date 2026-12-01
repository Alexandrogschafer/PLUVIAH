# tests/test_chuvas_intensas.py
import numpy as np
import pandas as pd
import pytest

from chuvas_intensas import (coeficiente_desagregacao, maximas_anuais, ajustar_equacao_idf,
                             intensidade_equacao, hietograma_blocos_alternados, tabela_idf)


def test_coeficientes_de_desagregacao():
    """DAEE/CETESB (1980): 24h/1dia = 1,14; 1h/24h = 0,42; 30min/1h = 0,74."""
    assert coeficiente_desagregacao(24) == pytest.approx(1.14)
    assert coeficiente_desagregacao(1) == pytest.approx(0.42 * 1.14)
    assert coeficiente_desagregacao(0.5) == pytest.approx(0.74 * 0.42 * 1.14)
    with pytest.raises(ValueError):
        coeficiente_desagregacao(2)


def test_maximas_de_serie_diaria_sao_desagregadas():
    datas = pd.date_range("2000-01-01", "2001-12-31", freq="D")
    chuva = np.zeros(len(datas)); chuva[10] = 80.0; chuva[400] = 50.0
    df = pd.DataFrame({"precipitacao": chuva}, index=datas)
    m24 = maximas_anuais(df, 24)
    assert m24.loc[2000] == pytest.approx(80 * 1.14)
    assert maximas_anuais(df, 1).loc[2001] == pytest.approx(50 * 1.14 * 0.42)


def test_intensidade_pela_equacao_valor_de_referencia():
    """i = 1000 × 10^0,15 / (60 + 10)^0,8 = 1412,54 / 29,93 = 47,20 mm/h (cálculo manual)."""
    assert intensidade_equacao(1000, 0.15, 10, 0.8, 10, 60) == pytest.approx(
        1000 * 10**0.15 / 70**0.8, rel=1e-12)
    assert intensidade_equacao(1000, 0.15, 10, 0.8, 10, 60) == pytest.approx(47.20, abs=0.01)


def test_ajuste_recupera_equacao_conhecida():
    """Tabela gerada por uma equação conhecida: o ajuste deve recuperar K, a, b e c."""
    K, a, b, c = 1200.0, 0.17, 15.0, 0.82
    linhas = [{"Duração (min)": t, "TR (anos)": tr, "i (mm/h)": intensidade_equacao(K, a, b, c, tr, t)}
              for t in [10, 30, 60, 120, 360, 720, 1440] for tr in [2, 5, 10, 25, 50, 100]]
    eq = ajustar_equacao_idf(pd.DataFrame(linhas))
    assert eq["K"] == pytest.approx(K, rel=1e-3)
    assert eq["a"] == pytest.approx(a, abs=1e-4)
    assert eq["b"] == pytest.approx(b, abs=1e-2)
    assert eq["c"] == pytest.approx(c, abs=1e-4)
    assert eq["R2"] == pytest.approx(1.0, abs=1e-9)
    assert eq["t_min"] == 10 and eq["t_max"] == 1440


def test_hietograma_blocos_alternados():
    K, a, b, c, tr = 1000.0, 0.15, 10.0, 0.8, 10
    h = hietograma_blocos_alternados(K, a, b, c, tr, duracao_total_min=60, intervalo_min=10)
    # a soma dos blocos é a altura total da chuva de 60 min
    total = intensidade_equacao(K, a, b, c, tr, 60) * 60 / 60
    assert h["Altura (mm)"].sum() == pytest.approx(total)
    # maior bloco no centro (posição (6-1)//2 = 2); o segundo à direita; o terceiro à esquerda
    alturas = h["Altura (mm)"].to_numpy()
    ordem = np.argsort(alturas)[::-1]
    assert list(ordem[:3]) == [2, 3, 1]
    assert h["Acumulada (mm)"].iloc[-1] == pytest.approx(total)


def test_tabela_idf_com_serie_horaria_sintetica():
    rng = np.random.default_rng(1)
    idx = pd.date_range("2000-01-01", "2009-12-31 23:00", freq="h")
    chuva = rng.gamma(0.05, 4.0, len(idx))
    df = pd.DataFrame({"precipitacao": chuva}, index=idx)
    tab, n_anos = tabela_idf(df, "Gumbel", 90.0, duracoes=[1, 6, 24])
    assert set(n_anos.values()) == {10}
    # intensidade decresce com a duração e cresce com o TR
    i = tab.pivot(index="TR (anos)", columns="Duração (min)", values="i (mm/h)")
    assert (np.diff(i.to_numpy(), axis=1) < 0).all()
    assert (np.diff(i.to_numpy(), axis=0) > 0).all()


def test_fator_de_weiss():
    from chuvas_intensas import fator_intervalo_fixo
    assert fator_intervalo_fixo(1) == pytest.approx(8 / 7)
    assert fator_intervalo_fixo(24) == pytest.approx(24 / 23.875)


def test_correcao_de_intervalo_fixo_e_30_min_em_serie_horaria():
    from chuvas_intensas import maximas_anuais
    idx = pd.date_range("2020-01-01", periods=48, freq="h")
    chuva = np.zeros(48)
    chuva[10] = 20.0
    df = pd.DataFrame({"precipitacao": chuva}, index=idx)
    bruta = maximas_anuais(df, 1, corrigir_intervalo=False)
    corrigida = maximas_anuais(df, 1, corrigir_intervalo=True)
    assert bruta.iloc[0] == pytest.approx(20.0)
    assert corrigida.iloc[0] == pytest.approx(20.0 * 8 / 7)
    assert maximas_anuais(df, 0.5, corrigir_intervalo=True).iloc[0] == pytest.approx(20.0 * 8 / 7 * 0.74)
    assert maximas_anuais(df, 24, corrigir_intervalo=True).iloc[0] == pytest.approx(20.0 * 24 / 23.875)
