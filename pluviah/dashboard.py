# dashboard.py

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import tempfile
import os
import math
from streamlit_option_menu import option_menu

# --- 1. IMPORTAÇÕES DA LÓGICA MODULARIZADA ---
from data_handler import load_data, serie_diaria
from idf import (calculate_idf_curves, calcular_chuva_projeto, cobertura_anual, aviso_gev_serie_curta,
                 DISTRIBUICOES, ajustar_distribuicao, quantil, posicoes_de_plotagem, faixa_de_confianca)
from chuvas_intensas import (duracoes_disponiveis, fator_da_serie, maximas_anuais, selecionar_maximas, tabela_idf,
                             ajustar_equacao_idf, intensidade_equacao, hietograma_blocos_alternados)
from tc import (
    calcular_tc_kirpich, calcular_tc_giandotti, verificar_faixa_kirpich, verificar_faixa_giandotti
)
from racional import calcular_vazao_racional
from manning import (
    dimensionar_conduto_circular, diametro_teorico_circular, geom_circular_parcial,
    q_manning_circular_cheia, geom_trapezio, manning_Q, froude, tau_medio,
    y_normal, y_critico, b_para_Q, razao_enchimento_conduto_circular
)
from memoria import (memoria_quantil, memoria_equacao, memoria_kirpich, memoria_giandotti,
                     memoria_racional, memoria_conduto, memoria_canal, num)
from cenarios import tabela_cenarios, PARAMETROS
from exportar import csv_ptbr, excel
from relatorio import gerar_pdf_bytes, salvar_grafico_idf
from config import (
    MATERIAIS_MANNING, G, RHO, DIAMETROS_COMERCIAIS_CONCRETO_MM, GIANDOTTI_FAIXA_AREA_KM2, N_MC_ADERENCIA,
    COBERTURA_MINIMA_ANO, TRS_PADRAO
)


# =============================================================================
# 2. CONFIGURAÇÃO DA PÁGINA E ESTILO VISUAL (CSS)
# ==============================================================================
st.set_page_config(
    page_title="PLUVIAH | Análise Pluviométrica e Hidráulica",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CSS CUSTOMIZADO ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600&display=swap');
    @import url('https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css');
    body, .stApp { font-family: 'Poppins', sans-serif; }
    :root {
        --primary-color: #1F6FB2;
        --background-color: #FFFFFF;
        --secondary-background-color: #F3F6F9;
        --text-color: #1F2328;
        --light-text-color: #5A6270;
        --border-color: #D8DEE6;
    }
    .stApp { background-color: var(--background-color); color: var(--text-color); }
    h1, h2, h3 { color: var(--text-color) !important; font-weight: 600; }
    h2 { border-bottom: 2px solid var(--border-color); padding-bottom: 10px; margin-bottom: 20px; }
    .stMetric, [data-testid="stMetric"], [data-testid="stExpander"], .stDataFrame, .stAlert, [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 10px;
        box-shadow: 0 2px 6px 0 rgba(0,0,0,0.06);
        background-color: var(--secondary-background-color);
        border: 1px solid var(--border-color);
        padding: 20px;
    }
    .stButton>button {
        border-radius: 8px; border: 2px solid var(--primary-color); background-color: var(--primary-color);
        color: #FFFFFF; font-weight: 600; transition: all 0.2s ease-in-out;
    }
    .stButton>button:hover { background-color: transparent; color: var(--primary-color); }
    [data-testid="stSidebar"] > div:first-child { padding-top: 1.5rem; }
</style>
""", unsafe_allow_html=True)

CORES = {"Gumbel": "#D55E00", "Log-Pearson III": "#0072B2", "GEV": "#009E73"}
PREFIXO = {"Gumbel": "Gumbel", "Log-Pearson III": "LP3", "GEV": "GEV"}

# ==============================================================================
# 3. FUNÇÕES COM CACHE E AUXILIARES DE INTERFACE
# ==============================================================================
@st.cache_data
def cached_load_data(uploaded_file):
    return load_data(uploaded_file)

@st.cache_data
def cached_maximas_anuais(df, duration, corrigir):
    # df sem sublinhado: o cache precisa considerar a serie, senao um CSV novo
    # na mesma sessao devolveria as maximas do arquivo anterior.
    return maximas_anuais(df, duration, corrigir)

@st.cache_data
def cached_cobertura(df):
    return cobertura_anual(df)

@st.cache_data
def cached_calculate_idf_curves(series, duration, trs_np):
    return calculate_idf_curves(series, duration, trs_np)

@st.cache_data
def cached_faixa(nome, dados, trs):
    return faixa_de_confianca(nome, list(dados), list(trs))

@st.cache_data
def cached_tabela_idf(df, distribuicao, cobertura_minima, corrigir):
    return tabela_idf(df, distribuicao, cobertura_minima, corrigir_intervalo=corrigir)


def explicar(texto):
    """Caixa recolhível com a explicação conceitual da etapa (para quem estuda sozinho)."""
    with st.expander("Entenda esta etapa"):
        st.markdown(texto)


def mostrar_memoria(linhas, chave):
    """Mostra a memória de cálculo e a guarda para o relatório PDF."""
    st.session_state.setdefault("memoria", {})[chave] = linhas
    with st.expander("Como foi calculado (memória de cálculo)", expanded=False):
        st.code("\n".join(linhas), language="text")


def botoes_exportar(df, nome):
    c1, c2, _ = st.columns([1, 1, 3])
    c1.download_button("Baixar CSV", csv_ptbr(df), file_name=f"{nome}.csv", mime="text/csv", key=f"csv_{nome}")
    c2.download_button("Baixar Excel", excel(df, nome), file_name=f"{nome}.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key=f"xlsx_{nome}")


def fmt_duracao(d):
    return "30 min" if d == 0.5 else f"{d:g} h"


def tem_serie():
    return st.session_state.get("df") is not None


def eq_atual():
    return st.session_state.get("equacao_idf")


def corrigir():
    """Se as máximas de séries horárias recebem o fator de intervalo fixo (caixa na barra lateral)."""
    return st.session_state.get("corrigir_intervalo", True)


# ==============================================================================
# 5. INTERFACE DO DASHBOARD
# ==============================================================================

st.title("PLUVIAH | Análise Pluviométrica e Hidráulica")
st.caption("Da série de chuva ao dimensionamento: curvas IDF, equação de chuvas intensas, vazão de projeto e condutos e canais, com a memória de cálculo de cada etapa.")
st.divider()

with st.sidebar:
    if os.path.exists("assets/logo.png"):
        st.image("assets/logo.png", width=100)
    st.markdown("<h1 style='text-align: center;'>PLUVIAH</h1>", unsafe_allow_html=True)
    st.divider()
    pagina_selecionada = option_menu(
        menu_title=None,
        options=[
            "Visão Geral", "Curvas IDF", "Equação IDF", "Tempo de Concentração", "Chuva de Projeto",
            "Hietograma", "Vazão de Projeto", "Condutos Circulares", "Canais Abertos", "Cenários",
            "Relatório PDF"
        ],
        icons=[
            "bar-chart-line", "moisture", "graph-up", "stopwatch", "cloud-rain-heavy",
            "bar-chart-steps", "calculator", "arrows-angle-contract", "water", "sliders",
            "file-earmark-pdf"
        ],
        default_index=0,
        styles={
            "container": {"padding": "0!important", "background-color": "transparent"},
            "icon": {"color": "var(--primary-color)", "font-size": "18px"},
            "nav-link": {"font-size": "16px", "text-align": "left", "margin": "0px", "--hover-color": "var(--secondary-background-color)"},
            "nav-link-selected": {"background-color": "var(--primary-color)", "color": "#FFFFFF", "font-weight": "600"},
        }
    )
    if tem_serie() and not serie_diaria(st.session_state.df):
        st.divider()
        st.checkbox(
            "Corrigir máximas de intervalo fixo (Weiss, 1964)", value=True, key="corrigir_intervalo",
            help="Totais por hora de relógio subestimam a máxima em uma janela contínua: a chuva mais intensa "
                 "raramente começa na hora cheia. O fator n/(n − 1/8), com n = número de horas da duração, corrige "
                 "isso (×1,14 em 1 h; ×1,005 em 24 h). Desmarque para usar as máximas sem correção."
        )

# --- ABA: VISÃO GERAL ---
if pagina_selecionada == "Visão Geral":

    if not tem_serie():
        st.markdown("### <i class='fas fa-upload'></i> Carregar Dados de Chuva", unsafe_allow_html=True)
        st.info("Para começar carregue um arquivo com dados de chuva.")
        uploaded_file = st.file_uploader(
            "Selecione seu arquivo CSV", type=["csv"],
            help="Série horária ou diária. Aceita o CSV anual das estações automáticas do INMET, o CSV do "
                 "BDMEP ou um CSV simples com as colunas 'data', 'hora' (opcional) e 'precipitacao'."
        )
        st.caption(
            "Não tem uma série de chuva? Vá à aba **Equação IDF**, digite os parâmetros de uma equação de "
            "chuvas intensas já publicada para o seu município e siga para tempo de concentração, vazão e diâmetro."
        )
        if uploaded_file is not None:
            try:
                with st.spinner("Analisando seu arquivo..."):
                    st.session_state['df'] = cached_load_data(uploaded_file)
                st.rerun()
            except Exception as e:
                st.error(f"Erro ao processar o arquivo: {e}")
                st.session_state['df'] = None

    else:
        df = st.session_state.df
        diaria = serie_diaria(df)
        unidade = "Diário" if diaria else "Horário"

        _, col_btn = st.columns([5, 1])
        with col_btn:
            if st.button("Alterar Arquivo"):
                st.session_state.clear()
                st.rerun()

        st.markdown("## <i class='fas fa-chart-bar'></i> Visão Geral e Máximas Anuais", unsafe_allow_html=True)
        explicar(
            "Antes de qualquer análise estatística, olhe a série: o período, as falhas (trechos sem registro), "
            "a sazonalidade e os eventos extremos. Falhas **não** são chuva zero: o PLUVIAH as mantém como falha e, "
            "na aba Curvas IDF, só usa no ajuste os anos com cobertura suficiente. "
            + ("Esta é uma **série diária** (pluviômetro): as chuvas de menor duração serão obtidas por "
               "**desagregação**, multiplicando a máxima de 1 dia por coeficientes (DAEE/CETESB, 1980)."
               if diaria else "")
        )

        col1, col2, col3 = st.columns(3)
        col1.metric("Período Analisado", f"{df.index.year.min()}–{df.index.year.max()}")
        col2.metric("Total de Registros", f"{len(df):,}".replace(",", "."))
        col3.metric(f"Máximo {unidade}", f"{df['precipitacao'].max():.1f} mm")

        st.subheader(f"Série Temporal da Precipitação ({'Diária' if diaria else 'Horária'})")
        fig_hourly = go.Figure(data=go.Scatter(x=df.index, y=df['precipitacao'], mode='lines',
                                               line=dict(color='#1F6FB2', width=1)))
        fig_hourly.update_layout(
            template="plotly_white", height=350, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            xaxis_title="Data", yaxis_title="Precipitação (mm)",
            title=f"Precipitação {'Diária' if diaria else 'Horária'} Registrada"
        )
        st.plotly_chart(fig_hourly, use_container_width=True, config={'displayModeBar': False})

        st.subheader("Série Temporal da Precipitação (Agregada)")
        opcoes_agreg = ['Mensal', 'Anual'] if diaria else ['Diária', 'Mensal', 'Anual']
        aggregation_level = st.selectbox("Agregar dados por:", opcoes_agreg, index=0)
        regra = {'Diária': 'D', 'Mensal': 'ME', 'Anual': 'YE'}[aggregation_level]
        df_plot = df['precipitacao'].resample(regra).sum()
        fig_serie = px.line(x=df_plot.index, y=df_plot.values, labels={'y': 'Precipitação (mm)', 'x': 'Data'},
                            title=f"Precipitação Agregada ({aggregation_level})")
        fig_serie.update_layout(template="plotly_white", height=400, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_serie, use_container_width=True)

        st.divider()
        st.subheader("Análise de Máximas Anuais")
        duracao_max = st.selectbox("Selecione a duração para análise:", duracoes_disponiveis(df),
                                   format_func=fmt_duracao, key='duracao_maximas')
        with st.spinner(f"Calculando máximas para {fmt_duracao(duracao_max)}..."):
            maximas = cached_maximas_anuais(df, duracao_max, corrigir())
            cobertura = cached_cobertura(df)

        if maximas.empty:
            st.warning("Dados insuficientes para calcular as máximas anuais.")
        else:
            df_maximas = pd.DataFrame({
                "Ano": maximas.index.astype(int),
                "Precipitação Máxima (mm)": maximas.values.round(1),
                "Cobertura do ano (%)": cobertura.reindex(maximas.index).round(1).values,
            })
            fig_maximas = px.bar(df_maximas, x="Ano", y="Precipitação Máxima (mm)",
                                 title=f"Precipitações Máximas Anuais para Duração de {fmt_duracao(duracao_max)}",
                                 text_auto=".1f")
            fig_maximas.update_layout(template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            fig_maximas.update_traces(marker_color='#1F6FB2', textposition='outside')
            st.plotly_chart(fig_maximas, use_container_width=True)
            with st.expander("Ver dados da tabela de máximas anuais"):
                st.dataframe(df_maximas.set_index("Ano"), use_container_width=True)
                botoes_exportar(df_maximas, f"maximas_anuais_{fmt_duracao(duracao_max).replace(' ', '')}")

# --- ABA: CURVAS IDF ---
elif pagina_selecionada == "Curvas IDF":
    st.markdown("## <i class='fas fa-chart-area'></i> Curvas Intensidade-Duração-Frequência (IDF)", unsafe_allow_html=True)
    explicar(
        "Para uma duração, toma-se a **maior chuva de cada ano** (máximas anuais) e ajusta-se uma distribuição "
        "de probabilidade de extremos. O **período de retorno** TR é o inverso da probabilidade de a chuva ser "
        "igualada ou superada em um ano: TR = 10 anos corresponde a 10% de chance a cada ano.\n\n"
        "O PLUVIAH ajusta três distribuições — **Gumbel**, **Log-Pearson III** e **GEV** — e testa cada uma "
        "(Kolmogorov-Smirnov e Anderson-Darling). p-valor abaixo de 0,05 indica que a distribuição não "
        "representa bem os dados. Com séries curtas os testes têm pouco poder: use também o **gráfico de "
        "probabilidade**, ao final da página, e a **faixa de confiança**, que mostra quanto cada estimativa "
        "poderia variar só pelo tamanho da amostra."
    )
    if not tem_serie():
        st.warning("Carregue uma série de chuva na aba Visão Geral para ajustar as curvas IDF.")
    else:
        df = st.session_state.df
        col_dur, col_cob = st.columns(2)
        duracao_idf = col_dur.selectbox("Duração para ajuste (horas):", duracoes_disponiveis(df),
                                        format_func=lambda d: "0.5" if d == 0.5 else f"{d:g}", key='duracao_idf')
        cobertura_minima = col_cob.number_input(
            "Cobertura mínima do ano (% de horas com dado):", min_value=0.0, max_value=100.0,
            value=float(COBERTURA_MINIMA_ANO), step=5.0, key='cobertura_minima_idf',
            help="Anos com menos registros que isso ficam fora do ajuste: a máxima de um ano com muitas "
                 "falhas é só um limite inferior da verdadeira máxima. Use 0 para usar todos os anos."
        )
        if serie_diaria(df):
            st.caption("Série diária: a cobertura é o percentual de dias com dado, e as máximas das durações "
                       "menores que 24 h vêm da desagregação da máxima de 1 dia (DAEE/CETESB, 1980).")
        else:
            st.caption(("Máximas corrigidas pelo fator de intervalo fixo de Weiss (1964) — opção na barra lateral. "
                        if corrigir() else "Máximas sem correção de intervalo fixo. ")
                       + "A duração de 0,5 h vem da máxima de 1 h multiplicada por 0,74 (DAEE/CETESB, 1980).")

        if st.button("Calcular Curvas IDF e Ajuste Estatístico"):
            trs = np.array(TRS_PADRAO)
            with st.spinner(f"Ajustando curvas para {fmt_duracao(duracao_idf)} e calculando os testes de aderência por Monte Carlo (pode levar até 1 minuto)..."):
                series_todas = cached_maximas_anuais(df, duracao_idf, corrigir())
                cobertura = cached_cobertura(df)
                series_maximas, series_excluidas = selecionar_maximas(df, duracao_idf, cobertura_minima, corrigir())
                results = cached_calculate_idf_curves(series_maximas, duracao_idf, trs)
                st.session_state['idf_results'] = results
                st.session_state['duracao_idf_calculada'] = duracao_idf
                st.session_state['idf_selecao_anos'] = {
                    "cobertura_minima": cobertura_minima,
                    "anos_usados": [int(a) for a in series_maximas.index],
                    "anos_excluidos": [int(a) for a in series_excluidas.index],
                    "maximas_usadas": series_maximas,
                    "fator_intervalo": fator_da_serie(df, max(duracao_idf, 1), corrigir()),
                    "diaria": serie_diaria(df),
                    "tabela": pd.DataFrame({
                        "Ano": series_todas.index.astype(int),
                        "Cobertura (%)": cobertura.reindex(series_todas.index).round(1).values,
                        f"Máxima {fmt_duracao(duracao_idf)} (mm)": series_todas.values.round(1),
                        "Usado no ajuste": ["sim" if a in series_maximas.index else "não" for a in series_todas.index],
                    }),
                }

        if st.session_state.get('idf_results'):
            (df_idf, params_gumbel, params_lp3, _, gumbel_params_tuple, lp3_params_tuple,
             params_gev, gev_params_tuple) = st.session_state.get('idf_results')
            duracao_calculada = st.session_state.get('duracao_idf_calculada')
            selecao = st.session_state.get('idf_selecao_anos')

            if selecao:
                usados, excluidos = selecao["anos_usados"], selecao["anos_excluidos"]
                texto = (f"Ajuste com **{len(usados)} anos**"
                         + (f" ({min(usados)}–{max(usados)})" if usados else "") + ". ")
                if excluidos:
                    texto += (f"Anos excluídos por cobertura abaixo de {selecao['cobertura_minima']:.0f}%: "
                              + ", ".join(str(a) for a in excluidos) + ".")
                else:
                    texto += f"Nenhum ano abaixo de {selecao['cobertura_minima']:.0f}% de cobertura."
                if selecao.get("fator_intervalo", 1.0) != 1.0:
                    texto += (f" Máximas multiplicadas pelo fator de intervalo fixo {selecao['fator_intervalo']:.3f} "
                              "(Weiss, 1964)" + (" e por 0,74 (30 min/1 h)." if duracao_calculada == 0.5 else "."))
                st.info(texto)
                with st.expander("Ver cobertura e máxima de cada ano"):
                    st.dataframe(selecao["tabela"].set_index("Ano"), use_container_width=True)
                    botoes_exportar(selecao["tabela"], "cobertura_e_maximas")

            if df_idf is None:
                st.warning("Série curta para ajuste estatístico (mínimo de 5 anos de dados).")
            else:
                st.session_state.update({
                    'gumbel_params_tuple': gumbel_params_tuple, 'lp3_params_tuple': lp3_params_tuple,
                    'df_idf': df_idf, 'params_gumbel': params_gumbel, 'params_lp3': params_lp3,
                    'gev_params_tuple': gev_params_tuple, 'params_gev': params_gev
                })
                d = duracao_calculada
                fig_idf = go.Figure()
                for nome in DISTRIBUICOES:
                    fig_idf.add_trace(go.Scatter(x=df_idf["TR (anos)"], y=df_idf[f"{PREFIXO[nome]}_{d}h (mm)"],
                                                 mode='lines+markers', name=nome, line=dict(color=CORES[nome])))
                fig_idf.update_layout(
                    title=f"Precipitação Estimada vs. Período de Retorno (Duração: {d}h)",
                    xaxis_title="Período de Retorno (anos)", yaxis_title="Precipitação (mm)",
                    xaxis_type="log", template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                    legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01)
                )
                st.plotly_chart(fig_idf, use_container_width=True)

                with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmpfile:
                    salvar_grafico_idf(df_idf, d, tmpfile.name)
                    st.session_state['grafico_path'] = tmpfile.name

                st.subheader("Resultados da Análise IDF")
                st.dataframe(df_idf.style.format("{:.2f}"))
                botoes_exportar(df_idf.round(3), f"idf_{fmt_duracao(d).replace(' ', '')}")

                st.divider()
                st.subheader("Parâmetros do Ajuste Estatístico")
                st.caption(
                    f"Testes de aderência K-S e Anderson-Darling: p-valores por Monte Carlo ({N_MC_ADERENCIA} amostras, semente fixa), "
                    "com os parâmetros reestimados em cada amostra simulada."
                )

                def metricas_aderencia(params, c1, c2):
                    c1.metric("K-S (p-valor)", f"{params['ks_p']:.3f}",
                              delta="Boa aderência" if params['ks_p'] > 0.05 else "Aderência fraca", delta_color="normal")
                    c2.metric("Anderson-Darling (p-valor)", f"{params['ad_p']:.3f}",
                              delta="Boa aderência" if params['ad_p'] > 0.05 else "Aderência fraca", delta_color="normal")

                st.markdown("##### **Distribuição Gumbel**")
                col1, col2 = st.columns(2)
                col1.metric("Posição (μ)", f"{params_gumbel['mu']:.2f} mm")
                col2.metric("Escala (β)", f"{params_gumbel['beta']:.2f} mm")
                metricas_aderencia(params_gumbel, col1, col2)

                st.markdown("##### **Distribuição Log-Pearson III**")
                col4, col5, col6 = st.columns(3)
                col4.metric("Média (log10)", f"{params_lp3['mean_log']:.3f}")
                col5.metric("Desvio Padrão (log10)", f"{params_lp3['std_log']:.3f}")
                col6.metric("Assimetria (log10)", f"{params_lp3['skew']:.3f}")
                col7, col8 = st.columns(2)
                metricas_aderencia(params_lp3, col7, col8)

                st.markdown("##### **Distribuição GEV (Generalizada de Valores Extremos)**")
                col9, col10, col11 = st.columns(3)
                col9.metric("Posição (μ)", f"{params_gev['loc']:.2f} mm")
                col10.metric("Escala (σ)", f"{params_gev['scale']:.2f} mm")
                col11.metric("Forma (ξ)", f"{params_gev['xi']:.3f}",
                             help="ξ > 0: cauda pesada (Fréchet); ξ = 0: Gumbel; ξ < 0: cauda limitada (Weibull).")
                col12, col13 = st.columns(2)
                metricas_aderencia(params_gev, col12, col13)
                aviso_gev = aviso_gev_serie_curta(len(selecao["anos_usados"]), params_gev) if selecao else None
                if aviso_gev:
                    st.warning(aviso_gev)

                # --- Gráfico de probabilidade ---
                st.divider()
                st.subheader("Gráfico de Probabilidade")
                st.caption(
                    "Pontos: máximas anuais observadas, com o período de retorno empírico de Weibull, TR = (n + 1)/m "
                    "(m = ordem do maior para o menor). Curvas: distribuições ajustadas. Uma boa distribuição passa "
                    "perto dos pontos, sobretudo dos maiores valores."
                )
                maximas_usadas = selecao["maximas_usadas"] if selecao else None
                if maximas_usadas is not None and len(maximas_usadas) >= 5:
                    pos = posicoes_de_plotagem(maximas_usadas.values)
                    trs_curva = np.unique(np.round(np.geomspace(1.05, 200, 60), 3))
                    faixa_de = st.selectbox("Faixa de confiança de 90% (bootstrap paramétrico):",
                                            ["Nenhuma"] + list(DISTRIBUICOES), key="faixa_dist")
                    fig_p = go.Figure()
                    if faixa_de != "Nenhuma":
                        with st.spinner("Calculando a faixa de confiança (200 amostras simuladas)..."):
                            inf, sup = cached_faixa(faixa_de, tuple(maximas_usadas.values), tuple(trs_curva))
                        fig_p.add_trace(go.Scatter(x=np.concatenate([trs_curva, trs_curva[::-1]]),
                                                   y=np.concatenate([sup, inf[::-1]]), fill="toself",
                                                   fillcolor="rgba(31,111,178,0.12)", line=dict(width=0),
                                                   name=f"Faixa de 90% ({faixa_de})", hoverinfo="skip"))
                    for nome in DISTRIBUICOES:
                        p = ajustar_distribuicao(nome, maximas_usadas.values)
                        fig_p.add_trace(go.Scatter(x=trs_curva, y=[quantil(nome, p, t) for t in trs_curva],
                                                   mode="lines", name=nome, line=dict(color=CORES[nome])))
                    fig_p.add_trace(go.Scatter(x=pos["TR empírico (anos)"], y=pos["Precipitação (mm)"], mode="markers",
                                               name="Observado (Weibull)", marker=dict(color="#1F2328", size=8)))
                    fig_p.update_layout(xaxis_type="log", xaxis_title="Período de retorno (anos)",
                                        yaxis_title="Precipitação (mm)", template="plotly_white", height=480,
                                        title=f"Máximas anuais de {fmt_duracao(d)} e distribuições ajustadas",
                                        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                                        legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01))
                    st.plotly_chart(fig_p, use_container_width=True)
                    with st.expander("Ver tabela das posições de plotagem"):
                        st.dataframe(pos.round(3), use_container_width=True)
                        botoes_exportar(pos.round(4), "posicoes_de_plotagem")

# --- ABA: EQUAÇÃO IDF ---
elif pagina_selecionada == "Equação IDF":
    st.markdown("## <i class='fas fa-chart-line'></i> Equação de Chuvas Intensas", unsafe_allow_html=True)
    explicar(
        "A equação de chuvas intensas resume as curvas IDF de todas as durações em uma só fórmula:\n\n"
        "**i = K · TR^a / (t + b)^c**, com i em mm/h, TR em anos e t (duração) em minutos.\n\n"
        "É o formato usado em projetos de drenagem no Brasil. Com ela, obtém-se a intensidade para **qualquer "
        "duração** — em especial a duração igual ao tempo de concentração, exigida pelo Método Racional. "
        "Você pode **ajustar** a equação às curvas IDF da série carregada (o PLUVIAH estima K, a, b e c por "
        "mínimos quadrados) ou **digitar** os parâmetros de uma equação já publicada para o seu município."
    )
    modo = st.radio("Origem da equação:", ["Ajustar a partir da série carregada", "Digitar os parâmetros de uma equação publicada"],
                    index=0 if tem_serie() else 1, key="eq_modo")

    if modo.startswith("Ajustar"):
        if not tem_serie():
            st.warning("Carregue uma série de chuva na aba Visão Geral, ou digite os parâmetros de uma equação publicada.")
        else:
            df = st.session_state.df
            c1, c2 = st.columns(2)
            dist_eq = c1.selectbox("Distribuição usada nas curvas IDF:", list(DISTRIBUICOES), key="eq_dist")
            cob_eq = c2.number_input("Cobertura mínima do ano (%):", 0.0, 100.0, float(COBERTURA_MINIMA_ANO), 5.0, key="eq_cob")
            st.caption("Durações usadas: " + ", ".join(fmt_duracao(d) for d in duracoes_disponiveis(df))
                       + (" (máximas com correção de intervalo fixo)" if corrigir() and not serie_diaria(df) else "")
                       + "; períodos de retorno: " + ", ".join(str(t) for t in TRS_PADRAO) + " anos.")
            if st.button("Ajustar Equação"):
                with st.spinner("Ajustando as distribuições em todas as durações e a equação..."):
                    tab, n_anos = cached_tabela_idf(df, dist_eq, cob_eq, corrigir())
                    if tab.empty or tab["Duração (min)"].nunique() < 3:
                        st.error("Não há durações suficientes com pelo menos 5 anos válidos para ajustar a equação.")
                    else:
                        eq = ajustar_equacao_idf(tab)
                        eq["origem"] = (f"ajustada às curvas IDF ({dist_eq}) da série carregada"
                                        + ("" if serie_diaria(df) else
                                           (", com correção de intervalo fixo (Weiss, 1964)" if corrigir()
                                            else ", sem correção de intervalo fixo")))
                        eq["tabela"] = tab
                        st.session_state["equacao_idf"] = eq
    else:
        c1, c2, c3, c4 = st.columns(4)
        K = c1.number_input("K", min_value=0.0, value=1000.0, format="%.3f", key="eq_K")
        a = c2.number_input("a", value=0.150, format="%.4f", key="eq_a")
        b = c3.number_input("b (min)", min_value=0.0, value=10.0, format="%.3f", key="eq_b")
        c = c4.number_input("c", value=0.800, format="%.4f", key="eq_c")
        c5, c6, c7 = st.columns(3)
        tmin = c5.number_input("Duração mínima de validade (min)", min_value=1.0, value=5.0, key="eq_tmin")
        tmax = c6.number_input("Duração máxima de validade (min)", min_value=1.0, value=1440.0, key="eq_tmax")
        fonte = c7.text_input("Fonte da equação (opcional)", key="eq_fonte")
        if st.button("Usar esta Equação"):
            st.session_state["equacao_idf"] = {
                "K": K, "a": a, "b": b, "c": c, "t_min": tmin, "t_max": tmax, "tr_min": None, "tr_max": None,
                "R2": None, "erro_rel_max": None,
                "origem": f"informada pelo usuário{' — ' + fonte if fonte else ''}",
            }

    eq = eq_atual()
    if eq:
        st.divider()
        st.subheader("Equação em uso")
        st.latex(rf"i = \frac{{{eq['K']:.3f}\cdot TR^{{{eq['a']:.4f}}}}}{{(t + {eq['b']:.3f})^{{{eq['c']:.4f}}}}}")
        st.caption(f"Origem: {eq['origem']}. Validade: durações de {eq['t_min']:g} a {eq['t_max']:g} min"
                   + (f" e TR de {eq['tr_min']:g} a {eq['tr_max']:g} anos." if eq.get("tr_min") else "."))
        if eq.get("R2") is not None:
            c1, c2 = st.columns(2)
            c1.metric("R² (em ln i)", f"{eq['R2']:.4f}")
            c2.metric("Maior desvio em relação às curvas IDF", f"{eq['erro_rel_max'] * 100:.1f}%",
                      help="Maior diferença relativa entre a intensidade da equação e a da curva IDF ajustada, entre todas as durações e TR.")
            if eq["erro_rel_max"] > 0.10:
                st.warning("A equação se afasta mais de 10% das curvas IDF em algum ponto. Confira a tabela "
                           "abaixo antes de usá-la.")
        trs_graf = TRS_PADRAO
        t_graf = np.geomspace(max(eq["t_min"], 1.0), eq["t_max"], 60)
        fig_eq = go.Figure()
        cores_tr = px.colors.sequential.Blues[3:]
        for k, tr in enumerate(trs_graf):
            fig_eq.add_trace(go.Scatter(x=t_graf, y=intensidade_equacao(eq["K"], eq["a"], eq["b"], eq["c"], tr, t_graf),
                                        mode="lines", name=f"TR {tr} anos", line=dict(color=cores_tr[k % len(cores_tr)])))
            if "tabela" in eq:
                sub = eq["tabela"][eq["tabela"]["TR (anos)"] == tr]
                fig_eq.add_trace(go.Scatter(x=sub["Duração (min)"], y=sub["i (mm/h)"], mode="markers", showlegend=False,
                                            marker=dict(color=cores_tr[k % len(cores_tr)], size=7)))
        fig_eq.update_layout(xaxis_type="log", yaxis_type="log", xaxis_title="Duração (min)",
                             yaxis_title="Intensidade (mm/h)", template="plotly_white", height=460,
                             title="Curvas IDF pela equação (linhas) e pelas distribuições (pontos)",
                             paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_eq, use_container_width=True)
        if "tabela" in eq:
            comp = eq["tabela"].copy()
            comp["i pela equação (mm/h)"] = intensidade_equacao(eq["K"], eq["a"], eq["b"], eq["c"],
                                                                comp["TR (anos)"], comp["Duração (min)"])
            comp["Diferença (%)"] = (comp["i pela equação (mm/h)"] / comp["i (mm/h)"] - 1) * 100
            with st.expander("Comparar a equação com as curvas IDF"):
                st.dataframe(comp.round(2), use_container_width=True)
                botoes_exportar(comp.round(3), "equacao_idf_comparacao")

# --- ABA: TEMPO DE CONCENTRAÇÃO ---
elif pagina_selecionada == "Tempo de Concentração":
    st.markdown("## <i class='fas fa-stopwatch'></i> Tempo de Concentração", unsafe_allow_html=True)
    explicar(
        "O tempo de concentração (tc) é o tempo que a água leva para escoar do ponto mais distante da bacia até "
        "o exutório. No Método Racional, a chuva de projeto tem **duração igual a tc**: chuvas mais curtas não "
        "fazem a bacia inteira contribuir; mais longas têm intensidade menor. As fórmulas são **empíricas** e "
        "valem para bacias parecidas com aquelas em que foram obtidas — por isso o PLUVIAH avisa quando os dados "
        "estão fora da faixa de origem."
    )
    metodo_tc = st.selectbox("Selecione o método de cálculo:", ["Kirpich", "Giandotti"])

    if metodo_tc == "Kirpich":
        with st.container(border=True):
            c1, c2, c3 = st.columns(3)
            with c1:
                L_kirpich = st.number_input("Comprimento do curso d'água (m)", min_value=1.0, value=500.0)
            with c2:
                i_kirpich = st.number_input("Declividade média (m/m)", min_value=0.001, value=0.05, format="%.3f")
            with c3:
                A_kirpich = st.number_input(
                    "Área da bacia (km²)", min_value=0.001, value=0.10, format="%.3f",
                    help="Não entra na fórmula de Kirpich; é usada apenas para verificar a faixa de aplicabilidade do método."
                )
        if st.button("Calcular Tc (Kirpich)"):
            tc_min = calcular_tc_kirpich(L_kirpich, i_kirpich)
            st.session_state["tc_min"] = tc_min
            st.session_state["tc_memoria"] = memoria_kirpich(L_kirpich, i_kirpich, tc_min)
            st.session_state["tc_alertas"] = [
                f"{a} O resultado foi calculado, mas deve ser usado com cautela (Kirpich, 1940; Silveira, 2005)."
                for a in verificar_faixa_kirpich(A_kirpich, L_kirpich, i_kirpich)]
            st.session_state["tc_metodo"] = "Kirpich"

    elif metodo_tc == "Giandotti":
        st.info(
            f"O método de Giandotti foi desenvolvido para bacias maiores "
            f"({GIANDOTTI_FAIXA_AREA_KM2[0]:g} a {GIANDOTTI_FAIXA_AREA_KM2[1]:g} km²) e está fora do escopo de microdrenagem. "
            "Está incluído no PLUVIAH para comparação didática."
        )
        with st.container(border=True):
            c1, c2 = st.columns(2)
            c3, c4 = st.columns(2)
            with c1:
                A_giandotti = st.number_input("Área da bacia (km²)", min_value=0.01, value=0.50)
            with c2:
                L_giandotti = st.number_input("Comprimento do percurso (km)", min_value=0.10, value=1.00)
            with c3:
                H_media = st.number_input("Altitude média da bacia (m)", value=120.0)
            with c4:
                H_exutorio = st.number_input("Cota do exutório (m)", value=100.0)
        if st.button("Calcular Tc (Giandotti)"):
            H_giandotti = H_media - H_exutorio
            if H_giandotti > 0:
                tc_min = calcular_tc_giandotti(A_giandotti, L_giandotti, H_giandotti)
                st.session_state["tc_min"] = tc_min
                st.session_state["tc_memoria"] = memoria_giandotti(A_giandotti, L_giandotti, H_giandotti, tc_min)
                st.session_state["tc_alertas"] = [
                    f"{a} O resultado foi calculado, mas deve ser usado com cautela (Giandotti, 1934; Grimaldi et al., 2010)."
                    for a in verificar_faixa_giandotti(A_giandotti)]
                st.session_state["tc_metodo"] = "Giandotti"
            else:
                st.warning("A altitude média da bacia deve ser maior que a cota do exutório (H > 0).")

    if st.session_state.get("tc_metodo") == metodo_tc and st.session_state.get("tc_min"):
        st.success(f"Tempo de concentração ({metodo_tc}): **{st.session_state['tc_min']:.2f} minutos**")
        for alerta in st.session_state.get("tc_alertas", []):
            st.warning(alerta)
        mostrar_memoria(st.session_state["tc_memoria"], "Tempo de concentração")

# --- ABA: CHUVA DE PROJETO ---
elif pagina_selecionada == "Chuva de Projeto":
    st.markdown("## <i class='fas fa-cloud-showers-heavy'></i> Cálculo de Chuva de Projeto", unsafe_allow_html=True)
    explicar(
        "A chuva de projeto é a chuva de **período de retorno** e **duração** escolhidos. Para o Método Racional, "
        "a duração é o **tempo de concentração**. A forma recomendada é usar a **equação de chuvas intensas**, que "
        "vale para qualquer duração. A alternativa — usar a distribuição ajustada na aba Curvas IDF — só vale "
        "para a duração em que ela foi ajustada."
    )
    fontes = ["Equação de chuvas intensas", "Distribuição ajustada (aba Curvas IDF)"]
    fonte = st.radio("Fonte da intensidade:", fontes, index=0 if eq_atual() else 1, key="chuva_fonte")

    with st.container(border=True):
        col1, col2 = st.columns(2)
        with col1:
            tr_tab4 = st.number_input("Período de Retorno (anos):", min_value=1, step=1, value=10)
        if fonte == fontes[0]:
            tc = st.session_state.get("tc_min")
            with col2:
                dur_min = st.number_input("Duração da chuva (min):", min_value=1.0, value=float(round(tc, 1)) if tc else 60.0,
                                          help="Por padrão, o tempo de concentração calculado na aba anterior.")
            if tc:
                st.caption(f"Duração sugerida = tempo de concentração calculado ({tc:.1f} min).")
        else:
            with col2:
                metodo_tab4 = st.radio("Método de Cálculo:", list(DISTRIBUICOES))
            dur_ajuste = st.session_state.get('duracao_idf_calculada')
            if dur_ajuste:
                st.caption(f"Duração da chuva: {fmt_duracao(dur_ajuste)}, a duração em que a distribuição foi ajustada.")

        if st.button("Calcular Chuva de Projeto"):
            if fonte == fontes[0]:
                eq = eq_atual()
                if not eq:
                    st.error("Defina uma equação de chuvas intensas na aba Equação IDF primeiro.")
                    st.session_state['show_project_results'] = False
                else:
                    i = float(intensidade_equacao(eq["K"], eq["a"], eq["b"], eq["c"], tr_tab4, dur_min))
                    st.session_state.update({
                        'intensidade_proj_result': i, 'chuva_proj_result': i * dur_min / 60.0,
                        'chuva_proj_tr': tr_tab4, 'chuva_proj_duracao_min': dur_min, 'show_project_results': True,
                        'chuva_proj_memoria': memoria_equacao(eq["K"], eq["a"], eq["b"], eq["c"], tr_tab4, dur_min, i),
                        'chuva_proj_aviso': (f"A duração de {dur_min:g} min está fora da faixa de validade da equação "
                                             f"({eq['t_min']:g} a {eq['t_max']:g} min)."
                                             if not (eq["t_min"] <= dur_min <= eq["t_max"]) else None),
                    })
            else:
                tuplas = {"Gumbel": st.session_state.get('gumbel_params_tuple'),
                          "Log-Pearson III": st.session_state.get('lp3_params_tuple'),
                          "GEV": st.session_state.get('gev_params_tuple')}
                params = tuplas[metodo_tab4]
                if not params:
                    st.error("Parâmetros não encontrados. Por favor, calcule as Curvas IDF na página anterior primeiro.")
                    st.session_state['show_project_results'] = False
                else:
                    dur_h = st.session_state.get('duracao_idf_calculada')
                    chuva_proj = quantil(metodo_tab4, params, tr_tab4)
                    st.session_state.update({
                        'intensidade_proj_result': chuva_proj / dur_h, 'chuva_proj_result': chuva_proj,
                        'chuva_proj_tr': tr_tab4, 'chuva_proj_duracao_min': dur_h * 60, 'show_project_results': True,
                        'chuva_proj_memoria': memoria_quantil(metodo_tab4, params, tr_tab4, dur_h, chuva_proj),
                        'chuva_proj_aviso': None,
                    })

    if st.session_state.get('show_project_results', False):
        st.divider()
        st.subheader("Resultados")
        col1, col2 = st.columns(2)
        col1.metric("Chuva de Projeto (mm)", f"{st.session_state.get('chuva_proj_result', 0):.2f}")
        col2.metric("Intensidade de Projeto (mm/h)", f"{st.session_state.get('intensidade_proj_result', 0):.2f}")
        if st.session_state.get('chuva_proj_aviso'):
            st.warning(st.session_state['chuva_proj_aviso'])
        mostrar_memoria(st.session_state['chuva_proj_memoria'], "Chuva de projeto")
    else:
        st.info("Aguardando cálculo da chuva de projeto.")

# --- ABA: HIETOGRAMA ---
elif pagina_selecionada == "Hietograma":
    st.markdown("## <i class='fas fa-chart-column'></i> Hietograma de Projeto (Blocos Alternados)", unsafe_allow_html=True)
    explicar(
        "A curva IDF dá a chuva **total** de cada duração; o hietograma mostra **como ela se distribui no tempo**, "
        "o que é necessário em modelos de transformação chuva-vazão (como o SWMM). No **método dos blocos "
        "alternados**, a altura acumulada de cada múltiplo do intervalo vem da equação de chuvas intensas; os "
        "incrementos são ordenados com o maior no centro e os demais, em ordem decrescente, alternadamente à "
        "direita e à esquerda (Chow, Maidment e Mays, 1988)."
    )
    eq = eq_atual()
    if not eq:
        st.warning("Defina uma equação de chuvas intensas na aba Equação IDF primeiro.")
    else:
        tc = st.session_state.get("tc_min")
        c1, c2, c3 = st.columns(3)
        tr_h = c1.number_input("Período de retorno (anos)", min_value=1, value=10, key="hiet_tr")
        dur_h = c2.number_input("Duração total da chuva (min)", min_value=5.0,
                                value=float(max(60.0, 2 * round(tc or 0))), step=5.0, key="hiet_dur")
        dt_h = c3.number_input("Intervalo de tempo (min)", min_value=1.0, value=10.0, step=1.0, key="hiet_dt")
        if st.button("Gerar Hietograma"):
            try:
                st.session_state["hietograma"] = hietograma_blocos_alternados(eq["K"], eq["a"], eq["b"], eq["c"], tr_h, dur_h, dt_h)
                st.session_state["hietograma_params"] = (tr_h, dur_h, dt_h)
            except ValueError as e:
                st.error(str(e))
        if st.session_state.get("hietograma") is not None:
            h = st.session_state["hietograma"]
            tr_h, dur_h, dt_h = st.session_state["hietograma_params"]
            if dt_h < eq["t_min"] or dur_h > eq["t_max"]:
                st.warning(f"O hietograma usa durações de {dt_h:g} a {dur_h:g} min, mas a equação vale de "
                           f"{eq['t_min']:g} a {eq['t_max']:g} min: os blocos fora dessa faixa são extrapolação.")
            fig_h = go.Figure(go.Bar(x=(h["Início (min)"] + h["Fim (min)"]) / 2, y=h["Altura (mm)"],
                                     width=dt_h * 0.95, marker_color="#1F6FB2"))
            fig_h.update_layout(xaxis_title="Tempo (min)", yaxis_title="Altura de chuva no intervalo (mm)",
                                title=f"Hietograma — TR {tr_h} anos, {dur_h:g} min, intervalo de {dt_h:g} min "
                                      f"(total {h['Altura (mm)'].sum():.1f} mm)",
                                template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_h, use_container_width=True)
            st.dataframe(h.round(2), use_container_width=True)
            botoes_exportar(h.round(3), "hietograma")
            n_blocos = len(h)
            mostrar_memoria([
                f"Altura acumulada até k·Δt: P(k·Δt) = i(TR, k·Δt) · k·Δt / 60, com i pela equação de chuvas intensas",
                f"Δt = {num(dt_h, 1)} min, {n_blocos} intervalos; P total ({num(dur_h, 1)} min) = {num(h['Altura (mm)'].sum())} mm",
                "Incrementos: ΔP_k = P(k·Δt) − P((k−1)·Δt); o maior vai para o bloco central "
                f"(bloco {(n_blocos - 1) // 2 + 1}) e os demais, em ordem decrescente, alternadamente à direita e à esquerda",
            ], "Hietograma")

# --- ABA: VAZÃO DE PROJETO ---
elif pagina_selecionada == "Vazão de Projeto":
    st.markdown("## <i class='fas fa-calculator'></i> Vazão de Projeto – Método Racional", unsafe_allow_html=True)
    explicar(
        "O Método Racional estima a vazão de pico de uma **pequena bacia** como Q = C · i · A / 360 "
        "(Q em m³/s, i em mm/h, A em ha). C é a fração da chuva que escoa (maior em áreas impermeáveis) e i é a "
        "intensidade da chuva de duração igual ao tempo de concentração."
    )
    intensidade_chuva = st.session_state.get("intensidade_proj_result")
    if intensidade_chuva:
        st.info(f"Intensidade de projeto recuperada: **{intensidade_chuva:.2f} mm/h**")
    else:
        st.warning("Calcule a intensidade da chuva na página 'Chuva de Projeto' primeiro.")

    C = st.number_input("Coeficiente de escoamento (C)", 0.1, 1.0, 0.6)
    A = st.number_input("Área de contribuição (ha)", min_value=0.01, value=5.0)

    if st.button("Calcular Vazão de Projeto"):
        if intensidade_chuva:
            Q = calcular_vazao_racional(C, intensidade_chuva, A)
            st.session_state.update({"q_projeto": Q, "vazao_C": C, "vazao_A": A,
                                     "vazao_memoria": memoria_racional(C, intensidade_chuva, A, Q)})
        else:
            st.error("Não foi possível calcular. A intensidade da chuva não foi definida.")
    if st.session_state.get("q_projeto"):
        st.success(f"**Vazão de projeto estimada: {st.session_state['q_projeto']:.3f} m³/s**")
        mostrar_memoria(st.session_state["vazao_memoria"], "Vazão de projeto")

# --- ABA: CONDUTOS CIRCULARES ---
elif pagina_selecionada == "Condutos Circulares":
    st.markdown("## <i class='fas fa-arrows-left-right-to-line'></i> Dimensionamento de Condutos Circulares", unsafe_allow_html=True)
    explicar(
        "O conduto é dimensionado pela equação de Manning. O diâmetro teórico (contínuo) é o mínimo para conduzir "
        "a vazão a **seção plena**; na prática adota-se o **menor diâmetro comercial** que atende à capacidade e a "
        "um **enchimento máximo** y/D (comumente 0,85), que deixa folga para ventilação e incertezas. A velocidade "
        "mostrada é a da vazão de projeto na lâmina parcial do diâmetro adotado."
    )
    Q_default = st.session_state.get("q_projeto", 0.0)
    Q = st.number_input("Vazão de Projeto Q (m³/s)", min_value=0.0, value=Q_default, format="%.3f")

    with st.container(border=True):
        c1, c2 = st.columns(2)
        n = c1.number_input("Coeficiente de Manning (n)", min_value=0.010, value=0.013, format="%.3f")
        S = c2.number_input("Declividade do conduto S (m/m)", min_value=0.0001, value=0.0100, format="%.4f")
        c3, c4 = st.columns(2)
        d_min_mm = c3.selectbox(
            "Diâmetro mínimo de projeto",
            DIAMETROS_COMERCIAIS_CONCRETO_MM, index=DIAMETROS_COMERCIAIS_CONCRETO_MM.index(300),
            format_func=lambda dn: f"DN {dn}",
            help="Menor diâmetro nominal aceito no projeto. A escolha é feita na série comercial de tubos de concreto (ABNT NBR 8890)."
        )
        criterio_yD = c4.number_input(
            "Critério de projeto — enchimento máximo (y/D)",
            min_value=0.10, max_value=1.00, value=0.85, step=0.05, format="%.2f",
            help="Razão máxima de enchimento aceita para a vazão de projeto (comumente 0,85 para evitar escoamento próximo à seção plena). O diâmetro adotado é o menor da série que atende à capacidade e a este critério."
        )

    if st.button("Dimensionar Conduto"):
        if Q > 0:
            d_teorico = diametro_teorico_circular(Q, n, S)
            dn_mm, Q_calc = dimensionar_conduto_circular(Q, n, S, d_min_mm=d_min_mm, criterio_yD=criterio_yD)
            # DN que bastaria so pela capacidade a secao cheia, para informar quando o y/D exige um maior
            dn_capacidade, _ = dimensionar_conduto_circular(Q, n, S, d_min_mm=d_min_mm, criterio_yD=None)

            if dn_mm:
                d_rec = dn_mm / 1000.0
                st.success(f"**Diâmetro comercial adotado: DN {dn_mm}** (diâmetro teórico mínimo: {d_teorico * 1000:.0f} mm)")
                if d_teorico * 1000 < d_min_mm:
                    st.info(f"O diâmetro teórico é menor que o mínimo de projeto; adotado o mínimo (DN {d_min_mm}).")
                if dn_capacidade and dn_capacidade < dn_mm:
                    st.info(
                        f"O DN {dn_capacidade} atende à capacidade a seção cheia, mas excede o enchimento máximo "
                        f"(y/D ≤ {criterio_yD:.2f}); adotado o DN {dn_mm}."
                    )
                A_cheia = (math.pi / 4.0) * d_rec**2
                R = d_rec / 4.0
                tau = tau_medio(R, S)
                razao_yD, dentro_criterio = razao_enchimento_conduto_circular(Q, d_rec, n, S, criterio_max=criterio_yD)
                # Velocidade para a vazao de projeto, na secao parcialmente cheia do DN adotado
                A_molhada = geom_circular_parcial(d_rec, razao_yD * d_rec)[0] if razao_yD else 0.0
                V = Q / A_molhada if A_molhada > 0 else Q_calc / A_cheia

                c1, c2 = st.columns(2)
                c1.metric("Diâmetro teórico mínimo (cálculo contínuo)", f"{d_teorico * 1000:.0f} mm")
                c2.metric("Diâmetro comercial adotado", f"DN {dn_mm}")
                c1.metric(f"Vazão de capacidade do DN {dn_mm} (seção cheia)", f"{Q_calc:.3f} m³/s")
                c2.metric(f"Velocidade na vazão de projeto (DN {dn_mm})", f"{V:.3f} m/s")
                c1.metric("Área da seção cheia", f"{A_cheia:.3f} m²")
                c2.metric("Tensão de arraste média (seção cheia)", f"{tau:.2f} Pa")

                if razao_yD is not None:
                    c1, c2 = st.columns(2)
                    c1.metric(f"Razão de enchimento na vazão de projeto (y/D, DN {dn_mm})", f"{razao_yD:.2f}")
                    if dentro_criterio:
                        c2.success(f"Dentro do critério de projeto (y/D ≤ {criterio_yD:.2f}).")
                    else:
                        c2.warning(f"Acima do critério de projeto (y/D ≤ {criterio_yD:.2f}).")
                else:
                    st.warning("Não foi possível calcular a razão de enchimento (y/D) para esta combinação de parâmetros.")

                mostrar_memoria(memoria_conduto(Q, n, S, d_teorico, dn_mm, Q_calc, razao_yD, A_molhada, V), "Conduto circular")
                st.session_state['conduto_d_teorico'] = d_teorico
                st.session_state['conduto_dn_mm'] = dn_mm
                st.session_state['conduto_d_rec'] = d_rec
                st.session_state['conduto_Q_calc'] = Q_calc
                st.session_state['conduto_V'] = V
                st.session_state['conduto_razao_yD'] = razao_yD
                st.session_state['conduto_dentro_criterio'] = dentro_criterio
            else:
                dn_max = max(DIAMETROS_COMERCIAIS_CONCRETO_MM)
                Q_max = q_manning_circular_cheia(dn_max / 1000.0, n, S)
                if Q > Q_max:
                    motivo = (f"**A vazão de projeto ({Q:.3f} m³/s) excede a capacidade do maior diâmetro da série "
                              f"(DN {dn_max}: {Q_max:.3f} m³/s).**")
                else:
                    motivo = (f"**Nenhum diâmetro da série atende ao enchimento máximo (y/D ≤ {criterio_yD:.2f}) "
                              f"para a vazão de projeto ({Q:.3f} m³/s)**, embora o DN {dn_max} tenha capacidade a seção cheia de {Q_max:.3f} m³/s.")
                st.error(
                    f"{motivo} O diâmetro teórico mínimo seria de {d_teorico * 1000:.0f} mm. "
                    "Nenhum conduto foi dimensionado: considere condutos em paralelo, maior declividade ou outra seção (ex.: galeria celular ou canal aberto)."
                )
                # Remove um dimensionamento anterior para que ele nao va parar no relatorio PDF
                for chave in ('conduto_d_teorico', 'conduto_dn_mm', 'conduto_d_rec', 'conduto_Q_calc',
                              'conduto_V', 'conduto_razao_yD', 'conduto_dentro_criterio'):
                    st.session_state.pop(chave, None)
                st.session_state.get("memoria", {}).pop("Conduto circular", None)
        else:
            st.info("A vazão de projeto deve ser maior que zero.")

# --- ABA: CANAIS ABERTOS ---
elif pagina_selecionada == "Canais Abertos":
    st.markdown("## <i class='fas fa-water'></i> Análise de Canais Abertos", unsafe_allow_html=True)
    explicar(
        "Em canais, a **profundidade normal** é a que o escoamento uniforme atinge para a vazão, a declividade e a "
        "rugosidade dadas (equação de Manning). A **profundidade crítica** é a de energia mínima. O **número de "
        "Froude** compara a velocidade do escoamento com a de propagação de ondas: Fr < 1, escoamento subcrítico "
        "(tranquilo); Fr > 1, supercrítico (rápido)."
    )

    with st.container(border=True):
        st.subheader("Parâmetros Gerais do Canal")
        c1, c2 = st.columns(2)
        S_canal = c1.number_input("Declividade do canal (S)", value=0.001, format="%.4f", key="canal_S")
        mat = c2.selectbox("Material (rugosidade típica)", list(MATERIAIS_MANNING.keys()), index=0, key="canal_mat")
        n_canal = st.number_input("Coeficiente de Manning (n)", value=float(MATERIAIS_MANNING[mat]), format="%.3f", key="canal_n")
        tipo = st.selectbox("Tipo de seção", ["Trapezoidal", "Retangular", "Triangular"], key="canal_tipo")
        b = 0.0
        z = 0.0
        if tipo == "Trapezoidal":
            c3, c4 = st.columns(2)
            b = c3.number_input("Largura da base (b)", value=1.0, key="canal_b_trap")
            z = c4.number_input("Talude (z)", value=1.5, key="canal_z_trap")
        elif tipo == "Retangular":
            b = st.number_input("Largura (b)", value=1.0, key="canal_b_ret")
        elif tipo == "Triangular":
            z = st.number_input("Talude (z)", value=1.5, key="canal_z_tri")

    st.divider()
    st.subheader("Calculadoras Hidráulicas")

    with st.container(border=True):
        st.markdown("#### 1. Verificar Capacidade da Seção")
        y_verif = st.number_input("Profundidade (y) para verificação", value=0.5, key="y_verif")
        if st.button("Verificar Vazão"):
            A, P, T = geom_trapezio(b, z, y_verif)
            Q_calc = manning_Q(A, P, S_canal, n_canal)
            st.metric("Capacidade de vazão do canal", f"{Q_calc:.3f} m³/s")

    with st.container(border=True):
        st.markdown("#### 2. Dimensionar Profundidade (y)")
        q_dim_y = st.number_input("Vazão de Projeto (Q)", min_value=0.0, value=st.session_state.get("q_projeto", 0.0), format="%.3f", key="q_dim_y")
        if st.button("Calcular Profundidade (y)"):
            if q_dim_y > 0:
                yn = y_normal(q_dim_y, b, z, S_canal, n_canal)
                if yn:
                    yc = y_critico(q_dim_y, b, z)
                    A, P, T = geom_trapezio(b, z, yn)
                    Fr = froude(q_dim_y, A, T)
                    regime = "Subcrítico" if yn > yc else "Supercrítico"
                    st.session_state.update({'canal_yn': yn, 'canal_yc': yc, 'canal_regime': regime,
                                             'canal_memoria': memoria_canal(q_dim_y, b, z, S_canal, n_canal, yn, A, P, T, yc, Fr)})
                else:
                    st.error("Não foi possível encontrar a profundidade.")
                    st.session_state.pop('canal_yn', None)
            else:
                st.warning("Informe uma vazão de projeto > 0.")
        if st.session_state.get('canal_yn'):
            st.success(f"**Profundidade normal (y) encontrada: {st.session_state['canal_yn']:.3f} m**")
            c1, c2 = st.columns(2)
            c1.metric("Profundidade Crítica (yc)", f"{st.session_state['canal_yc']:.3f} m")
            c2.metric("Regime de Escoamento", st.session_state['canal_regime'])
            mostrar_memoria(st.session_state['canal_memoria'], "Canal aberto")

    with st.container(border=True):
        st.markdown("#### 3. Dimensionar Largura da Base (b)")
        q_dim_b = st.number_input("Vazão de Projeto (Q)", min_value=0.0, value=st.session_state.get("q_projeto", 0.0), format="%.3f", key="q_dim_b")
        y_proj = st.number_input("Profundidade de projeto (y)", value=0.5, key="y_proj_b")
        if st.button("Calcular Largura (b)", disabled=(tipo == "Triangular")):
            if tipo == "Triangular":
                st.info("O dimensionamento de largura não se aplica a canais triangulares (b=0).")
            elif q_dim_b > 0:
                b_sol = b_para_Q(q_dim_b, z, y_proj, S_canal, n_canal)
                if b_sol:
                    st.success(f"**Largura (b) encontrada: {b_sol:.3f} m**")
                else:
                    st.error("Não foi possível encontrar a largura.")
            else:
                st.warning("Informe uma vazão de projeto > 0.")

# --- ABA: CENÁRIOS ---
elif pagina_selecionada == "Cenários":
    st.markdown("## <i class='fas fa-sliders'></i> Comparação de Cenários", unsafe_allow_html=True)
    explicar(
        "Varie um parâmetro de cada vez, mantendo os demais fixos, e veja o efeito em toda a cadeia de cálculo: "
        "**intensidade → vazão → diâmetro**. Exemplos: quanto o diâmetro aumenta ao passar de TR = 10 para 25 anos? "
        "Quanto a impermeabilização (C maior) aumenta a vazão? Uma declividade maior permite um tubo menor?"
    )
    eq = eq_atual()
    if not eq:
        st.warning("Defina uma equação de chuvas intensas na aba Equação IDF primeiro.")
    else:
        with st.container(border=True):
            st.markdown("##### Caso-base")
            c1, c2, c3 = st.columns(3)
            tc_c = c1.number_input("Tempo de concentração (min)", min_value=1.0,
                                   value=float(round(st.session_state.get("tc_min") or 15.0, 2)), key="cen_tc")
            tr_c = c2.number_input("TR (anos)", min_value=1, value=10, key="cen_tr")
            C_c = c3.number_input("C", 0.05, 1.0, float(st.session_state.get("vazao_C") or 0.6), key="cen_C")
            c4, c5, c6 = st.columns(3)
            A_c = c4.number_input("Área (ha)", min_value=0.01, value=float(st.session_state.get("vazao_A") or 5.0), key="cen_A")
            n_c = c5.number_input("n de Manning", min_value=0.009, value=0.013, format="%.3f", key="cen_n")
            S_c = c6.number_input("Declividade S (m/m)", min_value=0.0001, value=0.01, format="%.4f", key="cen_S")
        padroes = {"TR": "2, 5, 10, 25, 50, 100", "C": "0.3, 0.5, 0.7, 0.9", "n": "0.011, 0.013, 0.015, 0.017",
                   "S": "0.002, 0.005, 0.01, 0.02"}
        c1, c2 = st.columns([1, 2])
        param = c1.selectbox("Parâmetro a variar", list(PARAMETROS.keys()), format_func=lambda p: PARAMETROS[p], key="cen_param")
        valores_txt = c2.text_input("Valores (separados por vírgula)", value=padroes[param], key=f"cen_vals_{param}")
        if st.button("Comparar Cenários"):
            try:
                valores = [float(v) for v in valores_txt.split(",") if v.strip()]
                base = {"TR": tr_c, "C": C_c, "A_ha": A_c, "n": n_c, "S": S_c}
                st.session_state["cenarios"] = (param, tabela_cenarios(eq, tc_c, base, param, valores))
            except ValueError:
                st.error("Valores inválidos: use números separados por vírgula, com ponto decimal (ex.: 0.5, 0.7).")
        if st.session_state.get("cenarios") and st.session_state["cenarios"][0] == param:
            tab = st.session_state["cenarios"][1]
            col_x = PARAMETROS[param]
            st.dataframe(tab.round(4), use_container_width=True)
            fig_c = go.Figure(go.Scatter(x=tab[col_x], y=tab["Q (m³/s)"], mode="lines+markers+text",
                                         text=tab["DN adotado"], textposition="top center", line=dict(color="#1F6FB2")))
            fig_c.update_layout(xaxis_title=col_x, yaxis_title="Vazão de projeto (m³/s)", template="plotly_white",
                                title="Vazão de projeto e DN adotado em cada cenário",
                                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_c, use_container_width=True)
            botoes_exportar(tab.round(4), f"cenarios_{param}")

# --- ABA: RELATÓRIO PDF ---
elif pagina_selecionada == "Relatório PDF":
    st.markdown("## <i class='fas fa-file-alt'></i> Relatório em PDF", unsafe_allow_html=True)

    tem_idf = st.session_state.get('df_idf') is not None and st.session_state.get('grafico_path') is not None
    algo_calculado = tem_idf or eq_atual() or st.session_state.get('tc_min') or st.session_state.get('q_projeto')
    if algo_calculado:
        st.info("Pronto para gerar o relatório com todos os dados calculados até o momento, incluindo a memória de cálculo de cada etapa.")
        eq = eq_atual()
        dados_para_relatorio = {
            "equacao": {k: v for k, v in eq.items() if k != "tabela"} if eq else None,
            "chuva_projeto": {
                "intensidade": st.session_state.get('intensidade_proj_result'),
                "chuva_total": st.session_state.get('chuva_proj_result'),
                "tr": st.session_state.get('chuva_proj_tr'),
                "duracao_min": st.session_state.get('chuva_proj_duracao_min'),
            },
            "tc": {"tc_min": st.session_state.get('tc_min'), "metodo": st.session_state.get('tc_metodo')},
            "vazao": {
                "q_projeto": st.session_state.get('q_projeto'),
                "C": st.session_state.get('vazao_C'),
                "A": st.session_state.get('vazao_A')
            },
            "conduto": {
                "diametro": st.session_state.get('conduto_d_rec'),
                "diametro_teorico": st.session_state.get('conduto_d_teorico'),
                "dn_mm": st.session_state.get('conduto_dn_mm'),
                "vazao_calc": st.session_state.get('conduto_Q_calc'),
                "velocidade": st.session_state.get('conduto_V'),
                "razao_yD": st.session_state.get('conduto_razao_yD'),
                "dentro_criterio": st.session_state.get('conduto_dentro_criterio'),
            },
            "canal": {
                "tipo": st.session_state.get('canal_tipo'),
                "yn": st.session_state.get('canal_yn'),
                "yc": st.session_state.get('canal_yc'),
                "regime": st.session_state.get('canal_regime'),
            },
            "hietograma": st.session_state.get("hietograma"),
            "memoria": st.session_state.get("memoria", {}),
        }
        if tem_idf:
            selecao = st.session_state.get('idf_selecao_anos')
            dados_para_relatorio["idf"] = {
                "df_idf": st.session_state.get('df_idf'),
                "fig_path": st.session_state.get('grafico_path'),
                "duracao": st.session_state.get('duracao_idf_calculada'),
                "params_gumbel": st.session_state.get('params_gumbel'),
                "params_lp3": st.session_state.get('params_lp3'),
                "params_gev": st.session_state.get('params_gev'),
                "selecao_anos": {k: v for k, v in selecao.items() if k in ("cobertura_minima", "anos_usados", "anos_excluidos", "fator_intervalo")} if selecao else None,
            }

        pdf_bytes = gerar_pdf_bytes(dados_para_relatorio)
        st.download_button(
            label="Baixar Relatório Completo em PDF",
            data=pdf_bytes,
            file_name="Relatorio_PLUVIAH.pdf",
            mime="application/pdf",
            use_container_width=True
        )
    else:
        st.warning("Calcule ao menos uma etapa (curvas IDF, equação de chuvas intensas, tempo de concentração ou vazão) para gerar o relatório.")
