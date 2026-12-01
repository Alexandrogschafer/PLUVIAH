# microdrenagem.py
"""
Capacidade de sarjetas e de bocas de lobo de guia.

- Sarjeta triangular (declividade transversal uniforme), equação de Manning modificada do HEC-22
  (FHWA, 2009): Q = (Ku/n)·Sx^(5/3)·SL^(1/2)·T^(8/3), Ku = 0,376 (SI); y = T·Sx.
- Fator de redução da capacidade teórica pela declividade longitudinal e capacidade de bocas de
  lobo de guia: DAEE/CETESB (1980), reproduzidos em SUDERHSA (2002), seção 6.4 e Tabelas 6.3 e 6.4.
"""
import numpy as np

from referencias import FATOR_SARJETA

KU_SI = 0.376


def capacidade_sarjeta(n, Sx, SL, T):
    """Vazão (m³/s) de uma sarjeta triangular com largura de alagamento T (m)."""
    if min(n, Sx, SL, T) <= 0:
        raise ValueError("n, Sx, SL e T devem ser positivos.")
    return KU_SI / n * Sx ** (5.0 / 3.0) * SL ** 0.5 * T ** (8.0 / 3.0)


def largura_para_vazao(Q, n, Sx, SL):
    """Largura de alagamento T (m) que conduz a vazão Q (inversão direta da equação)."""
    return (Q * n / (KU_SI * Sx ** (5.0 / 3.0) * SL ** 0.5)) ** (3.0 / 8.0)


def fator_reducao_sarjeta(SL):
    """
    Fator de redução da capacidade pela declividade longitudinal (DAEE/CETESB, 1980), com
    interpolação linear entre os valores tabelados e extremos mantidos fora da tabela.
    """
    s, f = zip(*FATOR_SARJETA)
    return float(np.interp(SL, s, f))


def boca_de_lobo_guia(L, y):
    """
    Capacidade teórica (m³/s) de boca de lobo de guia, Q = 1,7·L·y^(3/2), com L o comprimento
    da abertura (m) e y a lâmina na entrada (m). Válida para y até a altura da abertura.
    """
    if L <= 0 or y <= 0:
        raise ValueError("L e y devem ser positivos.")
    return 1.7 * L * y ** 1.5
