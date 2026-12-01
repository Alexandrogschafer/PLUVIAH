# exportar.py
"""Exportação de tabelas para CSV (padrão brasileiro) e Excel."""
import io

import pandas as pd


def csv_ptbr(df):
    """CSV com ponto e vírgula e vírgula decimal, que o Excel em português abre direto."""
    return df.to_csv(index=False, sep=";", decimal=",", encoding="utf-8-sig").encode("utf-8-sig")


def excel(df, aba="dados"):
    """Arquivo .xlsx com a tabela."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as escritor:
        df.to_excel(escritor, index=False, sheet_name=aba[:31])
    return buffer.getvalue()
