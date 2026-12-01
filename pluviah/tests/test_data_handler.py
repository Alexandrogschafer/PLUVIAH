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
