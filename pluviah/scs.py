# scs.py
"""
Chuva efetiva pelo método do número de curva (CN) e hidrograma unitário triangular do
NRCS (antigo SCS): USDA-NRCS. National Engineering Handbook, Part 630 Hydrology,
Chapter 10 (Estimation of direct runoff from storm rainfall) e Chapter 16 (Hydrographs).
"""
import numpy as np
import pandas as pd


def armazenamento(CN):
    """Potencial máximo de retenção S (mm) = 25400/CN − 254."""
    if not 0 < CN <= 100:
        raise ValueError("CN deve estar entre 0 e 100.")
    return 25400.0 / CN - 254.0


def escoamento(P_mm, CN, lambda_ia=0.2):
    """Escoamento acumulado Q (mm) = (P − Ia)² / (P − Ia + S), com Ia = λ·S, para P > Ia."""
    S = armazenamento(CN)
    ia = lambda_ia * S
    P = np.asarray(P_mm, dtype=float)
    return np.where(P > ia, (P - ia) ** 2 / np.maximum(P - ia + S, 1e-12), 0.0)


def chuva_efetiva(alturas_mm, CN, lambda_ia=0.2):
    """Incrementos de chuva efetiva (mm) a partir dos incrementos de chuva total de um hietograma."""
    acumulada = np.cumsum(np.asarray(alturas_mm, dtype=float))
    return np.diff(np.concatenate([[0.0], escoamento(acumulada, CN, lambda_ia)]))


def hu_triangular(A_km2, tc_h, dt_h):
    """
    Hidrograma unitário triangular para 1 mm de chuva efetiva de duração dt:
        tp = dt/2 + 0,6·tc;   qp = 0,208·A/tp (m³/s por mm, A em km², tp em h);   tb = 2,67·tp
    (0,208 é a forma métrica do fator 484 do NEH 630, cap. 16). Devolve (tempos em h, ordenadas
    em m³/s/mm, tp, qp, tb).
    """
    tp = dt_h / 2.0 + 0.6 * tc_h
    qp = 0.208 * A_km2 / tp
    tb = 2.67 * tp
    t = np.arange(0.0, tb + dt_h, dt_h)
    u = np.where(t <= tp, qp * t / tp, np.maximum(qp * (tb - t) / (tb - tp), 0.0))
    return t, u, tp, qp, tb


def hidrograma(alturas_mm, CN, A_km2, tc_h, dt_h, lambda_ia=0.2):
    """
    Hidrograma de escoamento direto: convolução da chuva efetiva com o HU triangular.
    Retorna (DataFrame por intervalo, resumo).
    """
    pe = chuva_efetiva(alturas_mm, CN, lambda_ia)
    _, u, tp, qp, tb = hu_triangular(A_km2, tc_h, dt_h)
    q = np.convolve(pe, u)
    t = np.arange(len(q)) * dt_h
    df = pd.DataFrame({"Tempo (min)": t * 60.0, "Vazão (m³/s)": q})
    resumo = {
        "P total (mm)": float(np.sum(alturas_mm)), "Chuva efetiva (mm)": float(pe.sum()),
        "S (mm)": armazenamento(CN), "Ia (mm)": lambda_ia * armazenamento(CN),
        "tp (h)": tp, "qp do HU (m³/s/mm)": qp, "tb (h)": tb,
        "Vazão de pico (m³/s)": float(q.max()), "Tempo do pico (min)": float(t[q.argmax()] * 60.0),
        "Volume escoado (m³)": float(pe.sum() / 1000.0 * A_km2 * 1e6),
        "chuva_efetiva": pe,
    }
    return df, resumo
