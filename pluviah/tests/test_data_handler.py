# tests/test_data_handler.py

import io

import pytest
from data_handler import load_data


def _csv(texto):
    return io.StringIO(texto)


def test_le_data_e_hora_separadas_com_virgula_decimal():
    df = load_data(_csv('data,hora,precipitacao\n2020-01-01,0,"1,5"\n2020-01-01,100,0\n'))
    assert len(df) == 2
    assert df["precipitacao"].iloc[0] == pytest.approx(1.5)
    assert str(df.index[1]) == "2020-01-01 01:00:00"


def test_falhas_vazias_e_codigo_inmet_sao_descartadas():
    """Campo vazio e -9999 (codigo de falha do INMET) nao podem virar chuva."""
    df = load_data(_csv(
        "datahora,precipitacao\n"
        "2020-01-01 00:00,2\n"
        "2020-01-01 01:00,\n"
        "2020-01-01 02:00,-9999\n"
        "2020-01-01 03:00,0\n"
    ))
    assert len(df) == 2
    assert (df["precipitacao"] >= 0).all()
    assert df["precipitacao"].sum() == pytest.approx(2)


def test_le_arquivo_diario_do_bdmep():
    texto = (
        "Nome: BAGE\nCodigo Estacao: 83980\nPeriodicidade da Medicao: Diaria\n\n"
        "Data Medicao;EVAPORACAO DO PICHE, DIARIA(mm);PRECIPITACAO TOTAL, DIARIO(mm);\n"
        "1961-01-01;5,5;null;\n1961-01-02;8,6;0;\n1961-01-03;5,9;2,1;\n"
    )
    from data_handler import serie_diaria
    df = load_data(_csv(texto))
    assert len(df) == 2                      # 'null' é falha
    assert df["precipitacao"].iloc[-1] == pytest.approx(2.1)
    assert serie_diaria(df)


def test_le_csv_anual_das_automaticas_do_inmet():
    texto = (
        "REGIAO:;S\nUF:;RS\nESTACAO:;BAGE\nCODIGO (WMO):;A827\nLATITUDE:;-31.34\n"
        "LONGITUDE:;-54.01\nALTITUDE:;226.19\nDATA DE FUNDACAO:;04/01/07\n"
        "Data;Hora UTC;PRECIPITAÇÃO TOTAL, HORÁRIO (mm);PRESSAO\n"
        "2021/01/01;0000 UTC;,4;1000\n2021/01/01;0100 UTC;-9999;1000\n2021/01/01;0200 UTC;0;1000\n"
    )
    df = load_data(_csv(texto))
    assert len(df) == 2
    assert df["precipitacao"].iloc[0] == pytest.approx(0.4)
    assert str(df.index[1]) == "2021-01-01 02:00:00"
