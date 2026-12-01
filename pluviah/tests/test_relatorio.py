# tests/test_relatorio.py
import pandas as pd

from relatorio import salvar_grafico_idf, gerar_pdf_bytes


def _df_idf(duracao=1):
    trs = [2, 5, 10, 25, 50, 100]
    return pd.DataFrame({
        "TR (anos)": trs,
        f"Gumbel_{duracao}h (mm)": [40.0, 52.0, 60.0, 70.0, 77.0, 84.0],
        f"LP3_{duracao}h (mm)": [41.0, 53.0, 61.0, 71.0, 79.0, 87.0],
        f"GEV_{duracao}h (mm)": [40.5, 52.5, 60.5, 70.5, 78.0, 85.5],
    })


def test_grafico_idf_gera_png(tmp_path):
    """O grafico do relatorio e gerado sem Kaleido nem navegador."""
    caminho = tmp_path / "idf.png"
    salvar_grafico_idf(_df_idf(), 1, str(caminho))
    conteudo = caminho.read_bytes()
    assert conteudo[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(conteudo) > 5000


def test_pdf_com_grafico_idf(tmp_path):
    """O PDF minimo (so a secao IDF) e gerado com o grafico em Matplotlib."""
    caminho = tmp_path / "idf.png"
    df = _df_idf()
    salvar_grafico_idf(df, 1, str(caminho))
    dados = {"idf": {"df_idf": df, "fig_path": str(caminho), "duracao": 1,
                     "params_gumbel": None, "params_lp3": None, "params_gev": None}}
    pdf = bytes(gerar_pdf_bytes(dados))
    assert pdf[:5] == b"%PDF-"


def test_pdf_com_selecao_de_anos_e_aviso_gev(tmp_path):
    """Selecao de anos e aviso da GEV (com 'xi' em texto, pois a fonte do PDF nao tem o simbolo grego)."""
    caminho = tmp_path / "idf.png"
    df = _df_idf()
    salvar_grafico_idf(df, 1, str(caminho))
    gev = {"loc": 30.0, "scale": 5.0, "xi": 0.43, "ks_p": 0.4, "ad_p": 0.7}
    selecao = {"cobertura_minima": 90.0, "anos_usados": list(range(2007, 2024)), "anos_excluidos": [2016]}
    selecao["anos_usados"].remove(2016)
    dados = {"idf": {"df_idf": df, "fig_path": str(caminho), "duracao": 1,
                     "params_gumbel": None, "params_lp3": None, "params_gev": gev,
                     "selecao_anos": selecao}}
    pdf = bytes(gerar_pdf_bytes(dados))
    assert pdf[:5] == b"%PDF-"
