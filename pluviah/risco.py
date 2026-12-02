# risco.py
"""
Risco hidrológico de falha ao longo da vida útil de uma obra (CHOW; MAIDMENT; MAYS, 1988).

Se o evento de projeto tem período de retorno TR, a probabilidade de ele ser igualado ou
superado em um ano qualquer é 1/TR, e a probabilidade de isso acontecer pelo menos uma vez
em n anos independentes é
    R = 1 − (1 − 1/TR)^n
"""
import numpy as np
import pandas as pd


def risco_falha(tr, n_anos):
    """Probabilidade (0 a 1) de o evento de período de retorno tr ser superado ao menos uma vez em n_anos."""
    tr = np.asarray(tr, dtype=float)
    if np.any(tr < 1) or np.any(np.asarray(n_anos) < 0):
        raise ValueError("O período de retorno deve ser ≥ 1 ano e a vida útil, ≥ 0.")
    return 1.0 - (1.0 - 1.0 / tr) ** n_anos


def tr_para_risco(risco, n_anos):
    """Período de retorno (anos) que resulta no risco (0 a 1, exclusivo) ao longo de n_anos."""
    if not 0 < risco < 1 or n_anos <= 0:
        raise ValueError("O risco deve estar entre 0 e 1 (exclusivo) e a vida útil deve ser positiva.")
    return 1.0 / (1.0 - (1.0 - risco) ** (1.0 / n_anos))


def tabela_risco(trs=(2, 5, 10, 25, 50, 100), vidas=(1, 10, 25, 50)):
    """Risco (%) para cada período de retorno (linhas) e vida útil (colunas)."""
    return pd.DataFrame(
        {f"{n} ano" + ("s" if n > 1 else ""): [100 * risco_falha(tr, n) for tr in trs] for n in vidas},
        index=pd.Index(trs, name="TR (anos)"),
    )
