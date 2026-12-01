import gzip
import io
import re

import numpy as np
import pandas as pd


def _ler_texto(arquivo):
    """Conteúdo do arquivo como texto (caminho, objeto de arquivo ou upload do Streamlit)."""
    if hasattr(arquivo, "read"):
        bruto = arquivo.read()
        if hasattr(arquivo, "seek"):
            arquivo.seek(0)
    else:
        with open(arquivo, "rb") as f:
            bruto = f.read()
    if isinstance(bruto, str):
        return bruto
    if bruto[:2] == b"\x1f\x8b":        # arquivo .gz (série de exemplo do repositório)
        bruto = gzip.decompress(bruto)
    for codificacao in ("utf-8-sig", "latin-1"):
        try:
            return bruto.decode(codificacao)
        except UnicodeDecodeError:
            continue
    raise ValueError("Não foi possível ler o arquivo (codificação desconhecida).")


def _linha_de_cabecalho(linhas):
    """
    Índice da linha de cabeçalho da tabela. Arquivos do INMET (estações automáticas)
    e do BDMEP começam com linhas de metadados (nome, código, coordenadas...);
    o cabeçalho é a primeira linha que tem uma coluna de data e uma de precipitação.
    """
    for i, linha in enumerate(linhas[:50]):
        baixa = linha.lower()
        if "precipita" in baixa and "data" in baixa:
            return i
    return 0


def _normalizar(nome):
    nome = nome.strip().lower()
    for a, b in (("ç", "c"), ("ã", "a"), ("á", "a"), ("â", "a"), ("é", "e"), ("ê", "e"),
                 ("í", "i"), ("ó", "o"), ("ô", "o"), ("õ", "o"), ("ú", "u")):
        nome = nome.replace(a, b)
    return nome


def _coluna(colunas, exata, contem):
    normal = {c: _normalizar(c) for c in colunas}
    for c, n in normal.items():
        if n == exata:
            return c
    for c, n in normal.items():
        if contem in n:
            return c
    return None


def _datas(valores):
    """Converte datas em AAAA-MM-DD, AAAA/MM/DD ou DD/MM/AAAA."""
    texto = valores.astype(str).str.strip()
    ano_primeiro = texto.str.match(r"^\d{4}[-/]").mean() >= 0.5
    texto = texto.str.replace("/", "-", regex=False)
    if ano_primeiro:
        return pd.to_datetime(texto, format="%Y-%m-%d", errors="coerce")
    return pd.to_datetime(texto, format="%d-%m-%Y", errors="coerce")


def _horas(valores):
    """Converte horas como 0000, 1200, '1200 UTC', '12:00' ou 0..2300 em HHMM."""
    digitos = valores.astype(str).str.replace(r"\D", "", regex=True).str[:4]
    return digitos.str.zfill(4)


def load_data(uploaded_file):
    """
    Lê a série de precipitação e devolve um DataFrame com a coluna 'precipitacao'
    indexado por data e hora.

    Formatos aceitos:
      * CSV simples com 'precipitacao' e 'datahora', ou 'data' e 'hora' (série horária),
        ou só 'data' (série diária);
      * CSV anual das estações automáticas do INMET (portal de dados históricos);
      * CSV diário ou horário exportado do BDMEP.
    Separador (vírgula ou ponto e vírgula) e vírgula decimal são detectados.
    Campo vazio, 'null' e valores negativos (o INMET usa -9999) são falhas e são
    descartados: as horas ou dias ausentes nunca viram chuva nula.
    """
    texto = _ler_texto(uploaded_file)
    linhas = texto.splitlines()
    inicio = _linha_de_cabecalho(linhas)
    tabela = "\n".join(linhas[inicio:])
    sep = ";" if linhas[inicio].count(";") > linhas[inicio].count(",") else ","
    df_raw = pd.read_csv(io.StringIO(tabela), sep=sep, dtype=str, keep_default_na=False)
    df_raw = df_raw.loc[:, [c for c in df_raw.columns if c.strip() and not c.startswith("Unnamed")]]

    col_p = _coluna(df_raw.columns, "precipitacao", "precipita")
    if col_p is None:
        raise ValueError("Coluna 'precipitacao' nao encontrada.")
    col_dh = _coluna(df_raw.columns, "datahora", "datahora")
    col_d = _coluna(df_raw.columns, "data", "data")
    col_h = _coluna(df_raw.columns, "hora", "hora")
    if col_dh is None and col_d is None:
        raise ValueError("Colunas de data e hora nao reconhecidas. Use 'datahora' ou 'data' e 'hora'.")

    chuva = pd.to_numeric(
        df_raw[col_p].astype(str).str.strip().str.replace(",", ".", regex=False), errors="coerce"
    )
    # Precipitacao negativa nao existe: e codigo de falha (o INMET usa -9999).
    chuva = chuva.where(chuva >= 0)

    if col_dh is not None:
        datahora = pd.to_datetime(df_raw[col_dh], errors="coerce")
    elif col_h is not None:
        datas = _datas(df_raw[col_d])
        hhmm = _horas(df_raw[col_h])
        datahora = datas + pd.to_timedelta(hhmm.str[:2].astype(float), unit="h") \
                         + pd.to_timedelta(hhmm.str[2:].astype(float), unit="m")
    else:
        datahora = _datas(df_raw[col_d])  # série diária

    df = pd.DataFrame({"datahora": datahora, "precipitacao": chuva}).dropna()
    df = df.drop_duplicates(subset="datahora").sort_values("datahora").set_index("datahora")
    return df


def passo_da_serie_horas(df):
    """Intervalo de registro da série, em horas (menor intervalo positivo; 1 h se indefinido)."""
    if len(df) < 2:
        return 1.0
    difs = pd.Series(df.index).diff().dropna()
    difs = difs[difs > pd.Timedelta(0)]
    return difs.min() / pd.Timedelta(hours=1) if len(difs) else 1.0


def serie_diaria(df):
    """True quando a série tem um registro por dia (dados de pluviômetro), e não por hora."""
    return passo_da_serie_horas(df) >= 24
