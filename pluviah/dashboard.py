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
from data_handler import load_data
from idf import (calculate_annual_maxima, calculate_idf_curves, calcular_chuva_projeto,
                 cobertura_anual, selecionar_anos, aviso_gev_serie_curta)
from tc import (
    calcular_tc_kirpich, calcular_tc_giandotti, verificar_faixa_kirpich, verificar_faixa_giandotti
)
from racional import calcular_vazao_racional
from manning import (
    dimensionar_conduto_circular, diametro_teorico_circular, geom_circular_parcial,
    q_manning_circular_cheia, geom_trapezio, manning_Q, froude, tau_medio,
    y_normal, y_critico, b_para_Q, razao_enchimento_conduto_circular
)
from relatorio import gerar_pdf_bytes, salvar_grafico_idf
from config import (
    MATERIAIS_MANNING, G, RHO, DIAMETROS_COMERCIAIS_CONCRETO_MM, GIANDOTTI_FAIXA_AREA_KM2, N_MC_ADERENCIA,
    COBERTURA_MINIMA_ANO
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

# ==============================================================================
# 3. FUNÇÕES COM CACHE
# ==============================================================================
@st.cache_data
def cached_load_data(uploaded_file):
    return load_data(uploaded_file)

@st.cache_data
def cached_calculate_annual_maxima(df, duration):
    # df sem sublinhado: o cache precisa considerar a serie, senao um CSV novo
    # na mesma sessao devolveria as maximas do arquivo anterior.
    return calculate_annual_maxima(df, duration)

@st.cache_data
def cached_calculate_idf_curves(series, duration, trs_np):
    return calculate_idf_curves(series, duration, trs_np)

# ==============================================================================
# 5. INTERFACE DO DASHBOARD
# ==============================================================================

st.title("PLUVIAH | Análise Pluviométrica e Hidráulica")
st.caption("Uma ferramenta para análise de séries históricas de chuva, geração de curvas IDF e dimensionamento hidráulico.")
st.divider()

# --- LÓGICA DE ESTADO: SEM DADOS CARREGADOS ---
if 'df' not in st.session_state or st.session_state.df is None:
    st.info("Para começar carregue um arquivo com dados de chuva.")
    
    pagina_selecionada = "Visão Geral"
    
    with st.sidebar:
        if os.path.exists("assets/logo.png"):
            st.image("assets/logo.png", width=100)
        st.markdown("<h1 style='text-align: center;'>PLUVIAH</h1>", unsafe_allow_html=True)
        st.divider()

# --- LÓGICA DE ESTADO: DADOS CARREGADOS ---
else:
    with st.sidebar:
        if os.path.exists("assets/logo.png"):
            st.image("assets/logo.png", width=100)
        st.markdown("<h1 style='text-align: center;'>PLUVIAH</h1>", unsafe_allow_html=True)
        st.divider()

        pagina_selecionada = option_menu(
            menu_title=None,
            options=[
                "Visão Geral", "Curvas IDF", "Chuva de Projeto",
                "Tempo de Concentração", "Vazão de Projeto", "Condutos Circulares",
                "Canais Abertos", "Relatório PDF"
            ],
            icons=[
                "bar-chart-line", "moisture", "cloud-rain-heavy",
                "stopwatch", "calculator", "arrows-angle-contract",
                "water", "file-earmark-pdf"
            ],
            default_index=0,
            styles={
                "container": {"padding": "0!important", "background-color": "transparent"},
                "icon": {"color": "var(--primary-color)", "font-size": "18px"},
                "nav-link": {"font-size": "16px", "text-align": "left", "margin": "0px", "--hover-color": "var(--secondary-background-color)"},
                "nav-link-selected": {"background-color": "var(--primary-color)", "color": "#FFFFFF", "font-weight": "600"},
            }
        )

# --- RENDERIZAÇÃO DAS PÁGINAS ---
# --- ABA 1: VISÃO GERAL (COM UPLOADER CONDICIONAL) ---
if pagina_selecionada == "Visão Geral":
    
    if 'df' not in st.session_state or st.session_state.df is None:
        st.markdown("### <i class='fas fa-upload'></i> Carregar Dados de Chuva", unsafe_allow_html=True)
        uploaded_file = st.file_uploader(
            "Selecione seu arquivo CSV", type=["csv"],
            help="O arquivo deve conter colunas como 'datahora' e 'precipitacao'."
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
        ano_min_disponivel = df.index.year.min()
        ano_max_disponivel = df.index.year.max()
        df_analise = df

        _, col_btn = st.columns([5, 1])
        with col_btn:
            if st.button("Alterar Arquivo"):
                st.session_state.clear()
                st.rerun()

        st.markdown("## <i class='fas fa-chart-bar'></i> Visão Geral e Máximas Anuais", unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)
        col1.metric("Período Analisado", f"{ano_min_disponivel}–{ano_max_disponivel}")
        col2.metric("Total de Registros", f"{len(df_analise):,}")
        col3.metric("Máximo Horário", f"{df_analise['precipitacao'].max():.1f} mm")

        st.subheader("Série Temporal da Precipitação (Horária)")
        fig_hourly = go.Figure(data=go.Scatter(x=df_analise.index, y=df_analise['precipitacao'],
                                              mode='lines', name='Precipitação Horária',
                                              line=dict(color='#1F6FB2', width=1)))
        fig_hourly.update_layout(
            template="plotly_white", height=350,
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            xaxis_title="Data", yaxis_title="Precipitação (mm)",
            title="Precipitação Horária Registrada"
        )
        st.plotly_chart(fig_hourly, use_container_width=True, config={'displayModeBar': False})

        st.subheader("Série Temporal da Precipitação (Agregada)")
        aggregation_level = st.selectbox("Agregar dados por:", ['Diária', 'Mensal', 'Anual'], index=0)

        df_plot = df_analise['precipitacao']
        if aggregation_level == 'Diária': df_plot = df_plot.resample('D').sum()
        elif aggregation_level == 'Mensal': df_plot = df_plot.resample('ME').sum()
        elif aggregation_level == 'Anual': df_plot = df_plot.resample('YE').sum()

        fig_serie = px.line(x=df_plot.index, y=df_plot.values, labels={'y': 'Precipitação (mm)', 'x': 'Data'}, title=f"Precipitação Agregada ({aggregation_level})")
        fig_serie.update_layout(template="plotly_white", height=400, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_serie, use_container_width=True)
        
        st.divider()
        
        st.subheader("Análise de Máximas Anuais")
        duracao_max = st.selectbox("Selecione a duração para análise (horas):", [1, 2, 3, 6, 12, 24], key='duracao_maximas')
        
        with st.spinner(f"Calculando máximas para {duracao_max}h..."):
            maximas_anuais = cached_calculate_annual_maxima(df_analise, duracao_max)

        if maximas_anuais.empty:
            st.warning("Dados insuficientes para calcular as máximas anuais.")
        else:
            df_maximas = maximas_anuais.reset_index()
            df_maximas.columns = ["Ano", "Precipitação Máxima (mm)"]
            
            fig_maximas = px.bar(
                df_maximas, x="Ano", y="Precipitação Máxima (mm)",
                title=f"Precipitações Máximas Anuais para Duração de {duracao_max}h", text_auto=".1f"
            )
            fig_maximas.update_layout(template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            fig_maximas.update_traces(marker_color='#1F6FB2', textposition='outside')
            st.plotly_chart(fig_maximas, use_container_width=True)
            
            with st.expander("Ver dados da tabela de máximas anuais"):
                st.dataframe(df_maximas.set_index("Ano"), use_container_width=True)

# --- ABA 2: CURVAS IDF ---
elif pagina_selecionada == "Curvas IDF":
    st.markdown("## <i class='fas fa-chart-area'></i> Curvas Intensidade-Duração-Frequência (IDF)", unsafe_allow_html=True)
    
    col_dur, col_cob = st.columns(2)
    duracao_idf = col_dur.selectbox("Duração para ajuste (horas):", [1, 2, 3, 6, 12, 24], key='duracao_idf')
    cobertura_minima = col_cob.number_input(
        "Cobertura mínima do ano (% de horas com dado):", min_value=0.0, max_value=100.0,
        value=float(COBERTURA_MINIMA_ANO), step=5.0, key='cobertura_minima_idf',
        help="Anos com menos registros que isso ficam fora do ajuste: a máxima de um ano com muitas "
             "falhas é só um limite inferior da verdadeira máxima. Use 0 para usar todos os anos."
    )

    if st.button("Calcular Curvas IDF e Ajuste Estatístico"):
        trs = np.array([2, 5, 10, 25, 50, 100])
        with st.spinner(f"Ajustando curvas para {duracao_idf}h e calculando os testes de aderência por Monte Carlo (pode levar até 1 minuto)..."):
            series_todas = cached_calculate_annual_maxima(st.session_state.df, duracao_idf)
            cobertura = cobertura_anual(st.session_state.df)
            series_maximas, series_excluidas = selecionar_anos(series_todas, cobertura, cobertura_minima)
            results = cached_calculate_idf_curves(series_maximas, duracao_idf, trs)
            st.session_state['idf_results'] = results
            st.session_state['duracao_idf_calculada'] = duracao_idf
            st.session_state['idf_selecao_anos'] = {
                "cobertura_minima": cobertura_minima,
                "anos_usados": [int(a) for a in series_maximas.index],
                "anos_excluidos": [int(a) for a in series_excluidas.index],
                "tabela": pd.DataFrame({
                    "Ano": series_todas.index.astype(int),
                    "Cobertura (%)": cobertura.reindex(series_todas.index).round(1).values,
                    f"Máxima {duracao_idf}h (mm)": series_todas.values,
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
            st.info(texto)
            with st.expander("Ver cobertura e máxima de cada ano"):
                st.dataframe(selecao["tabela"].set_index("Ano"), use_container_width=True)

        if df_idf is None:
            st.warning("Série curta para ajuste estatístico (mínimo de 5 anos de dados).")
        else:
            st.session_state.update({
                'gumbel_params_tuple': gumbel_params_tuple, 'lp3_params_tuple': lp3_params_tuple,
                'df_idf': df_idf,
                'params_gumbel': params_gumbel, 'params_lp3': params_lp3,
                'gev_params_tuple': gev_params_tuple, 'params_gev': params_gev
            })

            fig_idf = go.Figure()
            fig_idf.add_trace(go.Scatter(x=df_idf["TR (anos)"], y=df_idf[f"Gumbel_{duracao_calculada}h (mm)"], mode='lines+markers', name='Gumbel', line=dict(color='#D55E00')))
            fig_idf.add_trace(go.Scatter(x=df_idf["TR (anos)"], y=df_idf[f"LP3_{duracao_calculada}h (mm)"], mode='lines+markers', name='Log-Pearson III', line=dict(color='#0072B2')))
            fig_idf.add_trace(go.Scatter(x=df_idf["TR (anos)"], y=df_idf[f"GEV_{duracao_calculada}h (mm)"], mode='lines+markers', name='GEV', line=dict(color='#009E73')))
            fig_idf.update_layout(
                title=f"Precipitação Estimada vs. Período de Retorno (Duração: {duracao_calculada}h)",
                xaxis_title="Período de Retorno (anos)", yaxis_title="Precipitação (mm)",
                xaxis_type="log", template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01)
            )
            st.plotly_chart(fig_idf, use_container_width=True)

            with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmpfile:
                salvar_grafico_idf(df_idf, duracao_calculada, tmpfile.name)
                st.session_state['grafico_path'] = tmpfile.name
            
            st.subheader("Resultados da Análise IDF")
            st.dataframe(df_idf.style.format("{:.2f}"))
            
            st.divider()
            st.subheader("Parâmetros do Ajuste Estatístico")
            st.caption(
                f"Testes de aderência K-S e Anderson-Darling: p-valores por Monte Carlo ({N_MC_ADERENCIA} amostras, semente fixa), "
                "com os parâmetros reestimados em cada amostra simulada."
            )
            
            st.markdown("##### **Distribuição Gumbel**")
            col1, col2 = st.columns(2)
            col1.metric("Posição (μ)", f"{params_gumbel['mu']:.2f} mm")
            col2.metric("Escala (β)", f"{params_gumbel['beta']:.2f} mm")
            col1.metric("K-S (p-valor)", f"{params_gumbel['ks_p']:.3f}",
                        delta="Boa aderência" if params_gumbel['ks_p'] > 0.05 else "Aderência fraca",
                        delta_color="normal")
            col2.metric("Anderson-Darling (p-valor)", f"{params_gumbel['ad_p']:.3f}",
                        delta="Boa aderência" if params_gumbel['ad_p'] > 0.05 else "Aderência fraca",
                        delta_color="normal")
            
            st.markdown("##### **Distribuição Log-Pearson III**")
            col4, col5, col6 = st.columns(3)
            col4.metric("Média (log10)", f"{params_lp3['mean_log']:.3f}")
            col5.metric("Desvio Padrão (log10)", f"{params_lp3['std_log']:.3f}")
            col6.metric("Assimetria (log10)", f"{params_lp3['skew']:.3f}")

            col7, col8 = st.columns(2)
            col7.metric("K-S (p-valor)", f"{params_lp3['ks_p']:.3f}",
                        delta="Boa aderência" if params_lp3['ks_p'] > 0.05 else "Aderência fraca",
                        delta_color="normal")
            col8.metric("Anderson-Darling (p-valor)", f"{params_lp3['ad_p']:.3f}",
                        delta="Boa aderência" if params_lp3['ad_p'] > 0.05 else "Aderência fraca",
                        delta_color="normal")

            st.markdown("##### **Distribuição GEV (Generalizada de Valores Extremos)**")
            col9, col10, col11 = st.columns(3)
            col9.metric("Posição (μ)", f"{params_gev['loc']:.2f} mm")
            col10.metric("Escala (σ)", f"{params_gev['scale']:.2f} mm")
            col11.metric("Forma (ξ)", f"{params_gev['xi']:.3f}",
                         help="ξ > 0: cauda pesada (Fréchet); ξ = 0: Gumbel; ξ < 0: cauda limitada (Weibull).")

            col12, col13 = st.columns(2)
            col12.metric("K-S (p-valor)", f"{params_gev['ks_p']:.3f}",
                         delta="Boa aderência" if params_gev['ks_p'] > 0.05 else "Aderência fraca",
                         delta_color="normal")
            col13.metric("Anderson-Darling (p-valor)", f"{params_gev['ad_p']:.3f}",
                         delta="Boa aderência" if params_gev['ad_p'] > 0.05 else "Aderência fraca",
                         delta_color="normal")
            aviso_gev = aviso_gev_serie_curta(len(selecao["anos_usados"]), params_gev) if selecao else None
            if aviso_gev:
                st.warning(aviso_gev)

# --- ABA 3: CHUVA DE PROJETO ---
elif pagina_selecionada == "Chuva de Projeto":
    st.markdown("## <i class='fas fa-cloud-showers-heavy'></i> Cálculo de Chuva de Projeto", unsafe_allow_html=True)
    
    with st.container(border=True):
        col1, col2 = st.columns(2)
        with col1:
            tr_tab4 = st.number_input("Período de Retorno (anos):", min_value=1, step=1, value=10)
            dur_tab4 = st.number_input("Duração da Chuva (horas):", min_value=0.1, step=0.1, value=1.0)
        with col2:
            metodo_tab4 = st.radio("Método de Cálculo:", ["Gumbel", "Log-Pearson III", "GEV"])

        if st.button("Calcular Chuva de Projeto"):
            gumbel_params = st.session_state.get('gumbel_params_tuple')
            lp3_params = st.session_state.get('lp3_params_tuple')
            gev_params = st.session_state.get('gev_params_tuple')

            if (metodo_tab4 == "Gumbel" and not gumbel_params) or \
               (metodo_tab4 == "Log-Pearson III" and not lp3_params) or \
               (metodo_tab4 == "GEV" and not gev_params):
                st.error("Parâmetros não encontrados. Por favor, calcule as Curvas IDF na página anterior primeiro.")
                st.session_state['show_project_results'] = False
            else:
                try:
                    dur_calculada = st.session_state.get('duracao_idf_calculada', 'N/A')
                    st.warning(f"Atenção: O cálculo usa os parâmetros ajustados para a duração de **{dur_calculada} horas**. A intensidade resultante é mais precisa quando a duração da chuva é próxima a este valor.")

                    chuva_proj = calcular_chuva_projeto(
                        tr=tr_tab4, metodo=metodo_tab4,
                        gumbel_params=gumbel_params, lp3_params=lp3_params, gev_params=gev_params
                    )
                    intensidade_proj = chuva_proj / dur_tab4 if dur_tab4 > 0 else 0
                    st.session_state['intensidade_proj_result'] = intensidade_proj
                    st.session_state['chuva_proj_result'] = chuva_proj
                    st.session_state['show_project_results'] = True
                except Exception as e:
                    st.error(f"Ocorreu um erro no cálculo: {e}")
                    st.session_state['show_project_results'] = False

    if st.session_state.get('show_project_results', False):
        st.divider()
        st.subheader("Resultados")
        col1, col2 = st.columns(2)
        col1.metric("Chuva de Projeto (mm)", f"{st.session_state.get('chuva_proj_result', 0):.2f}")
        col2.metric("Intensidade de Projeto (mm/h)", f"{st.session_state.get('intensidade_proj_result', 0):.2f}")
    else:
        st.info("Aguardando cálculo da chuva de projeto.")

# --- ABA 4: TEMPO DE CONCENTRAÇÃO ---
elif pagina_selecionada == "Tempo de Concentração":
    st.markdown("## <i class='fas fa-stopwatch'></i> Tempo de Concentração", unsafe_allow_html=True)
    metodo_tc = st.selectbox("Selecione o método de cálculo:", ["Kirpich", "Giandotti"])

    if metodo_tc == "Kirpich":
        with st.container(border=True):
            c1, c2, c3 = st.columns(3)
            with c1:
                L_kirpich = st.number_input("Comprimento do curso d'água (m)", min_value=1.0, value=500.0)
            with c2:
                i_kirpich = st.number_input("Declividade média (m/m)", min_value=0.001, value=0.02, format="%.3f")
            with c3:
                A_kirpich = st.number_input(
                    "Área da bacia (km²)", min_value=0.001, value=0.10, format="%.3f",
                    help="Não entra na fórmula de Kirpich; é usada apenas para verificar a faixa de aplicabilidade do método."
                )
        if st.button("Calcular Tc (Kirpich)"):
            tc_min = calcular_tc_kirpich(L_kirpich, i_kirpich)
            st.success(f"Tempo de concentração (Kirpich): **{tc_min:.2f} minutos**")
            for alerta in verificar_faixa_kirpich(A_kirpich, L_kirpich, i_kirpich):
                st.warning(f"{alerta} O resultado foi calculado, mas deve ser usado com cautela (Kirpich, 1940; Silveira, 2005).")
            st.session_state["tc_min"] = tc_min
    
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
                st.success(f"Tempo de concentração (Giandotti): **{tc_min:.2f} minutos**")
                for alerta in verificar_faixa_giandotti(A_giandotti):
                    st.warning(f"{alerta} O resultado foi calculado, mas deve ser usado com cautela (Giandotti, 1934; Grimaldi et al., 2010).")
                st.session_state["tc_min"] = tc_min
            else:
                st.warning("A altitude média da bacia deve ser maior que a cota do exutório (H > 0).")

# --- ABA 5: VAZÃO DE PROJETO ---
elif pagina_selecionada == "Vazão de Projeto":
    st.markdown("## <i class='fas fa-calculator'></i> Vazão de Projeto – Método Racional", unsafe_allow_html=True)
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
            st.success(f"**Vazão de projeto estimada: {Q:.3f} m³/s**")
            st.session_state["q_projeto"] = Q
            st.session_state["vazao_C"] = C
            st.session_state["vazao_A"] = A
        else:
            st.error("Não foi possível calcular. A intensidade da chuva não foi definida.")

# --- ABA 6: CONDUTOS CIRCULARES ---
elif pagina_selecionada == "Condutos Circulares":
    st.markdown("## <i class='fas fa-arrows-left-right-to-line'></i> Dimensionamento de Condutos Circulares", unsafe_allow_html=True)
    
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
                A = (math.pi / 4.0) * d_rec**2
                R = d_rec / 4.0
                tau = tau_medio(R, S)
                razao_yD, dentro_criterio = razao_enchimento_conduto_circular(Q, d_rec, n, S, criterio_max=criterio_yD)
                # Velocidade para a vazao de projeto, na secao parcialmente cheia do DN adotado
                A_molhada = geom_circular_parcial(d_rec, razao_yD * d_rec)[0] if razao_yD else 0.0
                V = Q / A_molhada if A_molhada > 0 else Q_calc / A

                c1, c2 = st.columns(2)
                c1.metric("Diâmetro teórico mínimo (cálculo contínuo)", f"{d_teorico * 1000:.0f} mm")
                c2.metric("Diâmetro comercial adotado", f"DN {dn_mm}")
                c1.metric(f"Vazão de capacidade do DN {dn_mm} (seção cheia)", f"{Q_calc:.3f} m³/s")
                c2.metric(f"Velocidade na vazão de projeto (DN {dn_mm})", f"{V:.3f} m/s")
                c1.metric("Área da seção cheia", f"{A:.3f} m²")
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
        else:
            st.info("A vazão de projeto deve ser maior que zero.")

# --- ABA 7: CANAIS ABERTOS ---
elif pagina_selecionada == "Canais Abertos":
    st.markdown("## <i class='fas fa-water'></i> Análise de Canais Abertos", unsafe_allow_html=True)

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
            z = 0.0
        elif tipo == "Triangular":
            b = 0.0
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
                    st.success(f"**Profundidade normal (y) encontrada: {yn:.3f} m**")
                    yc = y_critico(q_dim_y, b, z)
                    regime = "Subcrítico" if yn > yc else "Supercrítico"
                    
                    c1, c2 = st.columns(2)
                    c1.metric("Profundidade Crítica (yc)", f"{yc:.3f} m")
                    c2.metric("Regime de Escoamento", regime)

                    st.session_state['canal_yn'] = yn
                    st.session_state['canal_yc'] = yc
                    st.session_state['canal_regime'] = regime
                else:
                    st.error("Não foi possível encontrar a profundidade.")
            else:
                st.warning("Informe uma vazão de projeto > 0.")

    with st.container(border=True):
        st.markdown("#### 3. Dimensionar Largura da Base (b)")
        q_dim_b = st.number_input("Vazão de Projeto (Q)", min_value=0.0, value=st.session_state.get("q_projeto", 0.0), format="%.3f", key="q_dim_b")
        y_proj = st.number_input("Profundidade de projeto (y)", value=0.5, key="y_proj_b")
        if st.button("Calcular Largura (b)", disabled=(tipo=="Triangular")):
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

# --- ABA 8: RELATÓRIO PDF ---
elif pagina_selecionada == "Relatório PDF":
    st.markdown("## <i class='fas fa-file-alt'></i> Relatório em PDF", unsafe_allow_html=True)
    
    if st.session_state.get('df_idf') is not None and st.session_state.get('grafico_path') is not None:
        st.info(f"Pronto para gerar o relatório com todos os dados calculados até o momento.")
        
        dados_para_relatorio = {
            "idf": {
                "df_idf": st.session_state.get('df_idf'),
                "fig_path": st.session_state.get('grafico_path'),
                "duracao": st.session_state.get('duracao_idf_calculada'),
                "params_gumbel": st.session_state.get('params_gumbel'),
                "params_lp3": st.session_state.get('params_lp3'),
                "params_gev": st.session_state.get('params_gev'),
                "selecao_anos": st.session_state.get('idf_selecao_anos'),
            },
            "chuva_projeto": {
                "intensidade": st.session_state.get('intensidade_proj_result'),
                "chuva_total": st.session_state.get('chuva_proj_result'),
            },
            "tc": {
                "tc_min": st.session_state.get('tc_min')
            },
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
            }
        }

        pdf_bytes = gerar_pdf_bytes(dados_para_relatorio)
        
        st.download_button(
            label="Baixar Relatório Completo em PDF",
            data=pdf_bytes,
            file_name=f"Relatorio_PLUVIAH.pdf",
            mime="application/pdf",
            use_container_width=True
        )
    else:
        st.warning("Calcule uma curva IDF primeiro para poder gerar o relatório.")
