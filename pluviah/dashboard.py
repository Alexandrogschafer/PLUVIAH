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
from racional import calcular_vazao_racional, c_ponderado, C_REFERENCIA
from tc_metodos import comparar_metodos, K_DNOS, N_KERBY
from diagnosticos import grubbs_beck, mann_kendall, consistencia_entre_duracoes
from scs import hidrograma as hidrograma_scs
from detencao import volume_curva_envelope
from risco import risco_falha, tr_para_risco, tabela_risco
from referencias import (TR_RECOMENDADO, C_SUDERHSA, CN_SUDERHSA, GRUPOS_SOLO, N_MANNING_REF, V_MIN_GALERIA,
                         V_MAX_GALERIA, V_MAX_REVESTIMENTO, CRITERIOS_REDE, REDUCAO_BOCA_LOBO, VAZAO_RESTRICAO, NORMAS,
                         FATOR_SARJETA)
from microdrenagem import capacidade_sarjeta, largura_para_vazao, fator_reducao_sarjeta, boca_de_lobo_guia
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
    COBERTURA_MINIMA_ANO, TRS_PADRAO, VERSAO
)


# =============================================================================
# 2. CONFIGURAÇÃO DA PÁGINA E ESTILO VISUAL (CSS)
# ==============================================================================
ICONE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "icone.png")
LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "logo.png")

st.set_page_config(
    page_title="PLUVIAH | Análise Pluviométrica e Hidráulica",
    page_icon=ICONE if os.path.exists(ICONE) else None,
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
    [data-testid="stMetricValue"] { font-size: 1.9rem; }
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


EXEMPLO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dados", "exemplo_A827_Bage_2007-2025.csv.gz")


@st.cache_data
def carregar_exemplo():
    return load_data(EXEMPLO)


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


def tabela_br(df, casas=2):
    """Cópia da tabela com os números formatados em português (vírgula decimal), só para exibição."""
    saida = df.copy()
    for col in saida.columns:
        if pd.api.types.is_float_dtype(saida[col]):
            c = casas.get(col, 2) if isinstance(casas, dict) else casas
            saida[col] = saida[col].map(lambda v: "" if pd.isna(v) else num(v, c))
    return saida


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

MENU = [
    ("Início", "house"),
    ("---", ""),
    ("Série de Chuva", "bar-chart-line"),
    ("Curvas IDF", "moisture"),
    ("Equação IDF", "graph-up"),
    ("---", ""),
    ("Tempo de Concentração", "stopwatch"),
    ("Chuva de Projeto", "cloud-rain-heavy"),
    ("Hietograma", "bar-chart-steps"),
    ("Vazão de Projeto", "calculator"),
    ("Hidrograma (SCS)", "graph-down"),
    ("---", ""),
    ("Sarjetas e Bocas de Lobo", "signpost-split"),
    ("Condutos Circulares", "arrows-angle-contract"),
    ("Canais Abertos", "water"),
    ("Detenção", "box-seam"),
    ("---", ""),
    ("Cenários", "sliders"),
    ("Relatório PDF", "file-earmark-pdf"),
    ("---", ""),
    ("Sobre", "info-circle"),
    ("Normas e Referências", "journal-bookmark"),
]
OPCOES_MENU = [o for o, _ in MENU]


def ir_para(pagina):
    """Seleciona uma página do menu lateral na próxima execução."""
    st.session_state["ir_para"] = OPCOES_MENU.index(pagina)
    st.rerun()


def painel_carregar(chave):
    """Upload do CSV e botão da série de exemplo (usados no Início e na Série de Chuva)."""
    arquivo = st.file_uploader(
        "Selecione seu arquivo CSV", type=["csv"], key=f"upload_{chave}",
        help="Série horária ou diária. Aceita o CSV anual das estações automáticas do INMET, o CSV do "
             "BDMEP ou um CSV simples com as colunas 'data', 'hora' (opcional) e 'precipitacao'."
    )
    if os.path.exists(EXEMPLO) and st.button("Usar a série de exemplo (Bagé-RS, INMET A827, 2007–2025)", key=f"exemplo_{chave}"):
        st.session_state['df'] = carregar_exemplo()
        st.session_state['serie_nome'] = "exemplo: INMET A827, Bagé-RS, 2007–2025"
        st.rerun()
    if arquivo is not None:
        try:
            with st.spinner("Analisando seu arquivo..."):
                st.session_state['df'] = cached_load_data(arquivo)
                st.session_state['serie_nome'] = arquivo.name
            st.rerun()
        except Exception as e:
            st.error(f"Erro ao processar o arquivo: {e}")
            st.session_state['df'] = None


with st.sidebar:
    if os.path.exists(LOGO):
        st.image(LOGO, use_container_width=True)
    else:
        st.markdown("<h1 style='text-align: center; color: #1F6FB2;'>PLUVIAH</h1>", unsafe_allow_html=True)
    st.divider()
    pagina_selecionada = option_menu(
        menu_title=None,
        options=OPCOES_MENU,
        icons=[i for _, i in MENU],
        default_index=0,
        manual_select=st.session_state.pop("ir_para", None),
        key="menu_principal",
        styles={
            "container": {"padding": "0!important", "background-color": "transparent"},
            "icon": {"color": "var(--primary-color)", "font-size": "18px"},
            "nav-link": {"font-size": "16px", "text-align": "left", "margin": "0px", "--hover-color": "var(--secondary-background-color)"},
            "nav-link-selected": {"background-color": "var(--primary-color)", "color": "#FFFFFF", "font-weight": "600"},
        }
    )
    subpagina_normas = None
    if pagina_selecionada == "Normas e Referências":
        subpagina_normas = option_menu(
            menu_title=None,
            options=["Normas e legislação", "Tabelas de referência"],
            icons=["bookmark-check", "table"],
            default_index=0,
            key="submenu_normas",
            styles={
                "container": {"padding": "0!important", "margin-left": "28px", "background-color": "transparent",
                              "border-left": "2px solid var(--border-color)"},
                "icon": {"color": "var(--primary-color)", "font-size": "14px"},
                "nav-link": {"font-size": "14px", "text-align": "left", "margin": "0px", "padding": "6px 12px",
                             "--hover-color": "var(--secondary-background-color)"},
                "nav-link-selected": {"background-color": "#DCEAF6", "color": "var(--primary-color)", "font-weight": "600"},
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

# --- ABA: INÍCIO ---
if pagina_selecionada == "Início":
    st.title("PLUVIAH")
    st.markdown("#### Plataforma de Análise Pluviométrica e Hidráulica")
    st.markdown(
        "Software livre para estudar e praticar hidrologia e drenagem urbana: da série de chuva ao "
        "dimensionamento de condutos, canais e reservatórios, com a **explicação** e a **memória de cálculo** "
        "de cada etapa. Feito para estudantes, professores e profissionais que querem aprender ou revisar "
        "esses cálculos."
    )
    st.divider()
    st.subheader("O que você pode fazer")
    blocos = [
        ("Chuva", "fa-cloud-rain", ["Ler séries horárias e diárias (INMET, BDMEP)", "Ajustar curvas IDF (Gumbel, LP3, GEV)",
                                   "Testar aderência, atípicos e tendência", "Ajustar a equação de chuvas intensas",
                                   "Gerar o hietograma de projeto"]),
        ("Bacia e vazão", "fa-water", ["Comparar 18 fórmulas de tempo de concentração", "Calcular a chuva de projeto",
                                       "Vazão pelo Método Racional (C ponderado)", "Hidrograma pelo método SCS"]),
        ("Dimensionamento", "fa-ruler-combined", ["Sarjetas e bocas de lobo", "Condutos circulares (diâmetros comerciais)",
                                                  "Canais abertos (Manning)", "Reservatório de detenção"]),
        ("Aprender e documentar", "fa-graduation-cap", ["Explicação de cada etapa", "Memória de cálculo",
                                                        "Cenários e normas de referência", "Relatório em PDF e tabelas em Excel"]),
    ]
    for col, (titulo, icone, itens) in zip(st.columns(4), blocos):
        with col.container(border=True):
            st.markdown(f"##### <i class='fas {icone}'></i> {titulo}", unsafe_allow_html=True)
            st.markdown("\n".join(f"- {i}" for i in itens))
    st.caption("Caminho típico: série de chuva → curvas IDF → equação de chuvas intensas → tempo de concentração → "
               "chuva de projeto → vazão → dimensionamento → relatório.")

    st.divider()
    st.subheader("Como começar")
    if tem_serie():
        df = st.session_state.df
        st.success(f"Série carregada ({st.session_state.get('serie_nome', 'arquivo do usuário')}): "
                   f"{df.index.year.min()}–{df.index.year.max()}, {len(df):,} registros "
                   f"{'diários' if serie_diaria(df) else 'horários'}.".replace(",", "."))
        c1, c2, _ = st.columns([1, 1, 2])
        if c1.button("Ver a série de chuva"):
            ir_para("Série de Chuva")
        if c2.button("Trocar de arquivo"):
            st.session_state.clear()
            st.rerun()
    else:
        c1, c2 = st.columns(2)
        with c1.container(border=True):
            st.markdown("##### Com uma série de chuva")
            st.caption("Carregue um CSV ou use a série de exemplo para fazer o caminho completo, desde as curvas IDF.")
            painel_carregar("inicio")
        with c2.container(border=True):
            st.markdown("##### Sem série de chuva")
            st.caption(
                "Estas ferramentas funcionam sem CSV:\n"
                "- **Com a equação de chuvas intensas** do seu município (digitada na aba Equação IDF): chuva de "
                "projeto, hietograma, hidrograma SCS, detenção e cenários.\n"
                "- **Só com os dados da bacia ou da obra**: tempo de concentração, vazão de projeto (informando "
                "a intensidade), sarjetas e bocas de lobo, condutos e canais.\n"
                "- **Consulta**: normas e tabelas de referência."
            )
            if st.button("Digitar uma equação de chuvas intensas"):
                st.session_state["eq_modo"] = "Digitar os parâmetros de uma equação publicada"
                ir_para("Equação IDF")

# --- ABA: SÉRIE DE CHUVA ---
elif pagina_selecionada == "Série de Chuva":

    if not tem_serie():
        st.markdown("## <i class='fas fa-upload'></i> Carregar Dados de Chuva", unsafe_allow_html=True)
        painel_carregar("serie")
        st.caption(
            "Não tem uma série de chuva? Vá à aba **Equação IDF**, digite os parâmetros de uma equação de "
            "chuvas intensas já publicada para o seu município e siga para tempo de concentração, vazão e diâmetro."
        )

    else:
        df = st.session_state.df
        diaria = serie_diaria(df)
        unidade = "diário" if diaria else "horário"
        cobertura = cached_cobertura(df)
        cob_min = float(st.session_state.get("cobertura_minima_idf", COBERTURA_MINIMA_ANO))

        st.markdown("## <i class='fas fa-chart-bar'></i> Série de Chuva", unsafe_allow_html=True)
        c_arq, c_btn = st.columns([5, 1], vertical_alignment="center")
        c_arq.caption(f"Arquivo: **{st.session_state.get('serie_nome', 'carregado pelo usuário')}**")
        if c_btn.button("Trocar arquivo", type="tertiary"):
            st.session_state.clear()
            st.rerun()
        explicar(
            "Antes de qualquer análise estatística, olhe a série: o período, as falhas (trechos sem registro), "
            "a sazonalidade e os eventos extremos. Falhas **não** são chuva zero: o PLUVIAH as mantém como falha "
            "(aparecem como interrupções no gráfico) e, na aba Curvas IDF, só usa no ajuste os anos com cobertura "
            "suficiente. "
            + ("Esta é uma **série diária** (pluviômetro): as chuvas de menor duração serão obtidas por "
               "**desagregação**, multiplicando a máxima de 1 dia por coeficientes (DAEE/CETESB, 1980)."
               if diaria else "")
        )

        anos_ok = int((cobertura >= cob_min).sum())
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Período", f"{df.index.year.min()}–{df.index.year.max()}")
        c2.metric("Registros", f"{len(df):,}".replace(",", "."), help=f"Registros {unidade}s com dado.")
        c3.metric("Anos completos", f"{anos_ok} de {len(cobertura)}",
                  help=f"Anos com pelo menos {cob_min:.0f}% de {'dias' if diaria else 'horas'} com dado "
                       "(critério da aba Curvas IDF).")
        c4.metric(f"Máximo {unidade}", f"{num(df['precipitacao'].max(), 1)} mm")

        # --- Precipitação registrada ---
        c_sub, c_esc = st.columns([3, 2], vertical_alignment="bottom")
        c_sub.subheader("Precipitação registrada")
        escalas = ["Diária", "Mensal", "Anual"] if diaria else ["Horária", "Diária", "Mensal", "Anual"]
        escala = c_esc.segmented_control("Escala", escalas, default="Diária" if not diaria else "Mensal",
                                         key="serie_escala", label_visibility="collapsed") or ("Mensal" if diaria else "Diária")
        regra = {"Horária": "h", "Diária": "D", "Mensal": "MS", "Anual": "YS"}[escala]
        # min_count=1: período sem nenhum registro fica sem valor (interrupção no gráfico), não zero
        serie_plot = df["precipitacao"].resample(regra).sum(min_count=1)
        if escala in ("Horária", "Diária"):
            fig_serie = go.Figure(go.Scattergl(x=serie_plot.index, y=serie_plot.values, mode="lines",
                                               line=dict(color="#1F6FB2", width=1), connectgaps=False,
                                               hovertemplate="%{x}<br>%{y:.1f} mm<extra></extra>"))
        else:
            fig_serie = go.Figure(go.Bar(x=serie_plot.index, y=serie_plot.values, marker_color="#1F6FB2",
                                         hovertemplate="%{x|%b %Y}<br>%{y:.0f} mm<extra></extra>" if escala == "Mensal"
                                         else "%{x|%Y}<br>%{y:.0f} mm<extra></extra>"))
        fig_serie.update_layout(template="plotly_white", height=360, margin=dict(t=10, b=10, l=10, r=10),
                                yaxis_title=f"Precipitação {escala.lower()} (mm)", xaxis_title=None,
                                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_serie, use_container_width=True, config={'displayModeBar': False})
        st.caption("Escolha a escala acima do gráfico. Interrupções na linha são falhas (períodos sem registro). Totais mensais e anuais de períodos "
                   "com falhas parciais ficam subestimados. Use o zoom (arrastar sobre o gráfico) para ver eventos.")

        # --- Máximas anuais ---
        st.divider()
        st.subheader("Máximas anuais")
        duracoes = duracoes_disponiveis(df)
        duracao_max = st.segmented_control("Duração", duracoes, default=1 if 1 in duracoes else duracoes[0],
                                              format_func=fmt_duracao, key="duracao_maximas",
                                              label_visibility="collapsed") or (1 if 1 in duracoes else duracoes[0])
        with st.spinner(f"Calculando máximas para {fmt_duracao(duracao_max)}..."):
            maximas = cached_maximas_anuais(df, duracao_max, corrigir())

        if maximas.empty:
            st.warning("Dados insuficientes para calcular as máximas anuais.")
        else:
            cob = cobertura.reindex(maximas.index)
            usado = cob >= cob_min
            df_maximas = pd.DataFrame({
                "Ano": maximas.index.astype(int),
                "Precipitação Máxima (mm)": maximas.values.round(1),
                "Cobertura do ano (%)": cob.round(1).values,
                "Usado no ajuste IDF": np.where(usado, "sim", "não"),
            })
            fig_maximas = go.Figure()
            for flag, nome, cor in [(True, f"Cobertura ≥ {cob_min:.0f}% (entra nas curvas IDF)", "#1F6FB2"),
                                    (False, f"Cobertura < {cob_min:.0f}% (fica de fora)", "#B0B8C4")]:
                sub = df_maximas[usado.values == flag]
                if not sub.empty:
                    fig_maximas.add_trace(go.Bar(
                        x=sub["Ano"], y=sub["Precipitação Máxima (mm)"], name=nome, marker_color=cor, width=0.75,
                        text=[num(v, 1) for v in sub["Precipitação Máxima (mm)"]], textposition="outside",
                        customdata=sub["Cobertura do ano (%)"],
                        hovertemplate="%{x}: %{y:.1f} mm<br>cobertura %{customdata:.0f}%<extra></extra>"))
            fig_maximas.update_layout(template="plotly_white", height=380, margin=dict(t=10, b=10, l=10, r=10),
                                      yaxis_title=f"Máxima de {fmt_duracao(duracao_max)} (mm)", xaxis_title=None,
                                      xaxis=dict(dtick=1, tickangle=-45,
                                                 range=[df_maximas["Ano"].min() - 0.6, df_maximas["Ano"].max() + 0.6]),
                                      barmode="overlay",
                                      legend=dict(orientation="h", y=1.08, x=0),
                                      paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_maximas, use_container_width=True, config={'displayModeBar': False})
            if not diaria:
                st.caption(("Máximas corrigidas pelo fator de intervalo fixo (Weiss, 1964). " if corrigir() else "")
                           + "Passe o mouse sobre as barras para ver a cobertura de cada ano.")
            with st.expander("Ver a tabela de máximas anuais"):
                st.dataframe(df_maximas, use_container_width=True, hide_index=True)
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
        st.warning("Carregue uma série de chuva na aba Série de Chuva (ou no Início) para ajustar as curvas IDF.")
    else:
        df = st.session_state.df
        with st.container(border=True):
            c_dur, c_cob = st.columns([3, 1], vertical_alignment="bottom")
            duracoes = duracoes_disponiveis(df)
            duracao_idf = c_dur.segmented_control("Duração da chuva", duracoes, default=1 if 1 in duracoes else duracoes[0],
                                                  format_func=fmt_duracao, key="duracao_idf") or (1 if 1 in duracoes else duracoes[0])
            cobertura_minima = c_cob.number_input(
                "Cobertura mínima do ano (%)", min_value=0.0, max_value=100.0,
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
                           + "A duração de 30 min vem da máxima de 1 h multiplicada por 0,74 (DAEE/CETESB, 1980).")
            calcular = st.button("Calcular Curvas IDF e Ajuste Estatístico", type="primary")

        if calcular:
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
            d = st.session_state.get('duracao_idf_calculada')
            selecao = st.session_state.get('idf_selecao_anos')

            if selecao:
                usados, excluidos = selecao["anos_usados"], selecao["anos_excluidos"]
                texto = (f"Resultado para **{fmt_duracao(d)}**, com **{len(usados)} anos**"
                         + (f" ({min(usados)}–{max(usados)})" if usados else "") + ". ")
                if excluidos:
                    texto += (f"Fora do ajuste por cobertura abaixo de {selecao['cobertura_minima']:.0f}%: "
                              + ", ".join(str(a) for a in excluidos) + ".")
                if selecao.get("fator_intervalo", 1.0) != 1.0:
                    texto += (f" Fator de intervalo fixo: {num(selecao['fator_intervalo'], 3)}"
                              + (" (× 0,74 para 30 min)." if d == 0.5 else "."))
                st.markdown(texto)

            if df_idf is None:
                st.warning("Série curta para ajuste estatístico (mínimo de 5 anos de dados).")
            else:
                st.session_state.update({
                    'gumbel_params_tuple': gumbel_params_tuple, 'lp3_params_tuple': lp3_params_tuple,
                    'df_idf': df_idf, 'params_gumbel': params_gumbel, 'params_lp3': params_lp3,
                    'gev_params_tuple': gev_params_tuple, 'params_gev': params_gev
                })
                with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmpfile:
                    salvar_grafico_idf(df_idf, d, tmpfile.name)
                    st.session_state['grafico_path'] = tmpfile.name
                params = {"Gumbel": params_gumbel, "Log-Pearson III": params_lp3, "GEV": params_gev}
                maximas_usadas = selecao["maximas_usadas"] if selecao else None
                aviso_gev = aviso_gev_serie_curta(len(selecao["anos_usados"]), params_gev) if selecao else None

                aba_curvas, aba_ajuste, aba_prob, aba_diag = st.tabs(
                    ["Chuvas por período de retorno", "Ajuste e aderência", "Gráfico de probabilidade", "Diagnósticos"])

                # --- Chuvas por TR ---
                with aba_curvas:
                    c_graf, c_tab = st.columns([3, 2])
                    fig_idf = go.Figure()
                    for nome in DISTRIBUICOES:
                        fig_idf.add_trace(go.Scatter(x=df_idf["TR (anos)"], y=df_idf[f"{PREFIXO[nome]}_{d}h (mm)"],
                                                     mode='lines+markers', name=nome, line=dict(color=CORES[nome])))
                    fig_idf.update_layout(
                        xaxis_title="Período de retorno (anos)", yaxis_title=f"Chuva de {fmt_duracao(d)} (mm)",
                        xaxis=dict(type="log", tickvals=TRS_PADRAO, ticktext=[str(t) for t in TRS_PADRAO]),
                        template="plotly_white", height=380, margin=dict(t=10, b=10, l=10, r=10),
                        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                        legend=dict(orientation="h", y=1.1, x=0))
                    c_graf.plotly_chart(fig_idf, use_container_width=True, config={'displayModeBar': False})
                    tab_tr = pd.DataFrame({"TR (anos)": df_idf["TR (anos)"].astype(int)})
                    for nome in DISTRIBUICOES:
                        tab_tr[f"{PREFIXO[nome]} (mm)"] = df_idf[f"{PREFIXO[nome]}_{d}h (mm)"].astype(float)
                    with c_tab:
                        st.dataframe(tabela_br(tab_tr, 1), hide_index=True, use_container_width=True)
                        st.caption(f"Intensidade média: i = P / {fmt_duracao(d)}.")
                    botoes_exportar(df_idf.round(3), f"idf_{fmt_duracao(d).replace(' ', '')}")

                # --- Ajuste e aderência ---
                with aba_ajuste:
                    def status(p):
                        return "✅ adequada" if p > 0.05 else "⚠️ rejeitada"
                    linhas = []
                    for nome, pr in params.items():
                        if nome == "Gumbel":
                            par = f"μ = {num(pr['mu'])} mm; β = {num(pr['beta'])} mm"
                        elif nome == "Log-Pearson III":
                            par = (f"média = {num(pr['mean_log'], 3)}; desvio = {num(pr['std_log'], 3)}; "
                                   f"assimetria = {num(pr['skew'], 3)} (log10)")
                        else:
                            par = f"μ = {num(pr['loc'])} mm; σ = {num(pr['scale'])} mm; ξ = {num(pr['xi'], 3)}"
                        linhas.append({"Distribuição": nome, "Parâmetros": par,
                                       "K-S (p)": num(pr['ks_p'], 3), "Anderson-Darling (p)": num(pr['ad_p'], 3),
                                       "Resultado (5%)": status(min(pr['ks_p'], pr['ad_p']))})
                    st.dataframe(pd.DataFrame(linhas), hide_index=True, use_container_width=True,
                                 column_config={"Parâmetros": st.column_config.TextColumn(width="large")})
                    st.caption(
                        f"p-valores por Monte Carlo ({N_MC_ADERENCIA} amostras, semente fixa), com os parâmetros reestimados "
                        "em cada amostra. p abaixo de 0,05 em qualquer dos testes: a distribuição não representa bem os dados. "
                        "GEV: ξ > 0, cauda pesada; ξ = 0, Gumbel; ξ < 0, cauda limitada."
                    )
                    if aviso_gev:
                        st.warning(aviso_gev)

                # --- Gráfico de probabilidade ---
                with aba_prob:
                    st.caption(
                        "Pontos: máximas anuais observadas, com o período de retorno empírico de Weibull, TR = (n + 1)/m "
                        "(m = ordem do maior para o menor). Curvas: distribuições ajustadas. Uma boa distribuição passa "
                        "perto dos pontos, sobretudo dos maiores valores."
                    )
                    if maximas_usadas is not None and len(maximas_usadas) >= 5:
                        pos = posicoes_de_plotagem(maximas_usadas.values)
                        trs_curva = np.unique(np.round(np.geomspace(1.05, 200, 60), 3))
                        faixa_de = st.segmented_control("Faixa de confiança de 90% (bootstrap paramétrico)",
                                                        ["Nenhuma"] + list(DISTRIBUICOES), default="Nenhuma",
                                                        key="faixa_dist") or "Nenhuma"
                        fig_p = go.Figure()
                        if faixa_de != "Nenhuma":
                            with st.spinner("Calculando a faixa de confiança (200 amostras simuladas)..."):
                                inf, sup = cached_faixa(faixa_de, tuple(maximas_usadas.values), tuple(trs_curva))
                            fig_p.add_trace(go.Scatter(x=np.concatenate([trs_curva, trs_curva[::-1]]),
                                                       y=np.concatenate([sup, inf[::-1]]), fill="toself",
                                                       fillcolor="rgba(31,111,178,0.12)", line=dict(width=0),
                                                       name=f"Faixa de 90% ({faixa_de})", hoverinfo="skip"))
                        for nome in DISTRIBUICOES:
                            pr = ajustar_distribuicao(nome, maximas_usadas.values)
                            fig_p.add_trace(go.Scatter(x=trs_curva, y=[quantil(nome, pr, t) for t in trs_curva],
                                                       mode="lines", name=nome, line=dict(color=CORES[nome])))
                        fig_p.add_trace(go.Scatter(x=pos["TR empírico (anos)"], y=pos["Precipitação (mm)"], mode="markers",
                                                   name="Observado (Weibull)", marker=dict(color="#1F2328", size=8)))
                        fig_p.update_layout(xaxis=dict(type="log", tickvals=[1, 2, 5, 10, 20, 50, 100, 200],
                                                       ticktext=["1", "2", "5", "10", "20", "50", "100", "200"]),
                                            xaxis_title="Período de retorno (anos)",
                                            yaxis_title=f"Chuva de {fmt_duracao(d)} (mm)", template="plotly_white",
                                            height=440, margin=dict(t=10, b=10, l=10, r=10),
                                            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                                            legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01))
                        st.plotly_chart(fig_p, use_container_width=True, config={'displayModeBar': False})
                        with st.expander("Ver a tabela das posições de plotagem"):
                            st.dataframe(tabela_br(pos, 3), use_container_width=True, hide_index=True)
                            botoes_exportar(pos.round(4), "posicoes_de_plotagem")

                # --- Diagnósticos ---
                with aba_diag:
                    if maximas_usadas is not None and len(maximas_usadas) >= 4:
                        gb = grubbs_beck(maximas_usadas)
                        mk = mann_kendall(maximas_usadas)
                        c1, c2 = st.columns(2)
                        with c1.container(border=True):
                            st.markdown("**Valores atípicos** (Grubbs-Beck, Bulletin 17B, nível de 10%)")
                            if gb["valido"]:
                                st.markdown(f"Limites: {num(gb['limite_baixo'], 1)} a {num(gb['limite_alto'], 1)} mm "
                                            f"(K_N = {num(gb['K_N'], 3)}, {gb['n']} anos)")
                                atip = ([f"{a} ({num(v, 1)} mm, alto)" for a, v in gb["altos"]]
                                        + [f"{a} ({num(v, 1)} mm, baixo)" for a, v in gb["baixos"]])
                                if atip:
                                    st.warning("Valores atípicos: " + ", ".join(atip) + ". Confira nos registros originais.")
                                else:
                                    st.success("Nenhum valor atípico.")
                            else:
                                st.info(gb["motivo"])
                            st.caption("Um valor muito acima ou abaixo dos demais pode ser erro de registro ou um evento "
                                       "raro; confira antes de excluir.")
                        with c2.container(border=True):
                            st.markdown("**Tendência** (Mann-Kendall)")
                            st.markdown(f"p = {num(mk['p'], 3)}; declividade de Sen: {mk['sen_mm_ano']:+.2f} mm/ano".replace(".", ","))
                            if mk["p"] >= 0.05:
                                st.success("Sem tendência significativa (5%).")
                            else:
                                st.warning("Tendência significativa: a hipótese de estacionariedade é questionável.")
                            st.caption("A análise de frequência supõe que as máximas não mudam sistematicamente ao longo "
                                       "dos anos (estacionariedade).")
                    with st.container(border=True):
                        st.markdown("**Consistência entre durações**")
                        st.caption("A chuva de uma duração não pode ser maior que a de uma duração mais longa, para o mesmo "
                                   "TR. A verificação ajusta as três distribuições em todas as durações.")
                        if st.button("Verificar consistência entre durações"):
                            with st.spinner("Ajustando as distribuições em todas as durações..."):
                                res = {}
                                for nome in DISTRIBUICOES:
                                    tab, _ = cached_tabela_idf(df, nome, selecao["cobertura_minima"] if selecao else COBERTURA_MINIMA_ANO, corrigir())
                                    res[nome] = consistencia_entre_duracoes(tab) if not tab.empty else None
                                st.session_state["consistencia"] = res
                        if st.session_state.get("consistencia"):
                            for nome, prob in st.session_state["consistencia"].items():
                                if prob is None:
                                    st.info(f"{nome}: durações insuficientes.")
                                elif prob.empty:
                                    st.success(f"{nome}: consistente em todas as durações e TR.")
                                else:
                                    st.warning(f"{nome}: a precipitação diminui com a duração em {len(prob)} caso(s).")
                                    st.dataframe(tabela_br(prob, 1), use_container_width=True, hide_index=True)

            if selecao:
                with st.expander("Ver a cobertura e a máxima de cada ano"):
                    st.dataframe(tabela_br(selecao["tabela"], 1), use_container_width=True, hide_index=True)
                    botoes_exportar(selecao["tabela"], "cobertura_e_maximas")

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
    if "eq_modo" not in st.session_state:
        st.session_state["eq_modo"] = ("Ajustar a partir da série carregada" if tem_serie()
                                       else "Digitar os parâmetros de uma equação publicada")
    modo = st.segmented_control("Origem da equação", ["Ajustar a partir da série carregada",
                                                      "Digitar os parâmetros de uma equação publicada"],
                                key="eq_modo") or "Digitar os parâmetros de uma equação publicada"

    if modo.startswith("Ajustar"):
        if not tem_serie():
            st.warning("Carregue uma série de chuva na aba Série de Chuva, ou digite os parâmetros de uma equação publicada.")
        else:
            df = st.session_state.df
            c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
            dist_eq = c1.segmented_control("Distribuição usada nas curvas IDF", list(DISTRIBUICOES), default="Gumbel",
                                           key="eq_dist") or "Gumbel"
            cob_eq = c2.number_input("Cobertura mínima do ano (%)", 0.0, 100.0, float(COBERTURA_MINIMA_ANO), 5.0, key="eq_cob")
            st.caption("Durações usadas: " + ", ".join(fmt_duracao(d) for d in duracoes_disponiveis(df))
                       + (" (máximas com correção de intervalo fixo)" if corrigir() and not serie_diaria(df) else "")
                       + "; períodos de retorno: " + ", ".join(str(t) for t in TRS_PADRAO) + " anos.")
            if st.button("Ajustar Equação", type="primary"):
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
        if st.button("Usar esta Equação", type="primary"):
            st.session_state["equacao_idf"] = {
                "K": K, "a": a, "b": b, "c": c, "t_min": tmin, "t_max": tmax, "tr_min": None, "tr_max": None,
                "R2": None, "erro_rel_max": None,
                "origem": f"informada pelo usuário{' — ' + fonte if fonte else ''}",
            }

    eq = eq_atual()
    if eq:
        st.divider()
        st.subheader("Equação em uso")
        c_eq, c_ind = st.columns([3, 2], vertical_alignment="center")
        with c_eq:
            st.latex(rf"i = \frac{{{num(eq['K'], 3)}\cdot TR^{{{num(eq['a'], 4)}}}}}{{(t + {num(eq['b'], 3)})^{{{num(eq['c'], 4)}}}}}"
                     .replace(",", "{,}"))
            st.caption(f"i em mm/h, TR em anos, t em minutos. Origem: {eq['origem']}. Validade: durações de "
                       f"{eq['t_min']:g} a {eq['t_max']:g} min"
                       + (f" e TR de {eq['tr_min']:g} a {eq['tr_max']:g} anos." if eq.get("tr_min") else "."))
        if "tabela" in eq:
            incons = consistencia_entre_duracoes(eq["tabela"])
            if not incons.empty:
                st.warning(f"As curvas IDF usadas no ajuste são inconsistentes entre durações em {len(incons)} caso(s) "
                           "(a chuva diminui com a duração). Considere outra distribuição; veja a aba Curvas IDF.")
        if eq.get("R2") is not None:
            c1, c2 = c_ind.columns(2)
            c1.metric("R² (em ln i)", num(eq['R2'], 4))
            c2.metric("Maior desvio", f"{num(eq['erro_rel_max'] * 100, 1)}%",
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
                             yaxis_title="Intensidade (mm/h)", template="plotly_white", height=440,
                             margin=dict(t=10, b=10, l=10, r=10),
                             paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.markdown("**Curvas IDF** — linhas: equação; pontos: distribuições ajustadas")
        st.plotly_chart(fig_eq, use_container_width=True, config={'displayModeBar': False})
        if "tabela" in eq:
            comp = eq["tabela"].copy()
            comp["i pela equação (mm/h)"] = intensidade_equacao(eq["K"], eq["a"], eq["b"], eq["c"],
                                                                comp["TR (anos)"], comp["Duração (min)"])
            comp["Diferença (%)"] = (comp["i pela equação (mm/h)"] / comp["i (mm/h)"] - 1) * 100
            with st.expander("Comparar a equação com as curvas IDF"):
                st.dataframe(tabela_br(comp, 1), use_container_width=True, hide_index=True)
                botoes_exportar(comp.round(3), "equacao_idf_comparacao")

# --- ABA: TEMPO DE CONCENTRAÇÃO ---
elif pagina_selecionada == "Tempo de Concentração":
    st.markdown("## <i class='fas fa-stopwatch'></i> Tempo de Concentração", unsafe_allow_html=True)
    explicar(
        "O tempo de concentração (tc) é o tempo que a água leva para escoar do ponto mais distante da bacia até "
        "o exutório. No Método Racional, a chuva de projeto tem **duração igual a tc**: chuvas mais curtas não "
        "fazem a bacia inteira contribuir; mais longas têm intensidade menor. As fórmulas são **empíricas** e "
        "valem para bacias parecidas com aquelas em que foram obtidas — por isso o PLUVIAH avisa quando os dados "
        "estão fora da faixa de origem.\n\n"
        "Em trechos de cabeceira de redes de microdrenagem, é usual adotar um tempo de concentração inicial de "
        "**10 minutos** (SUDERHSA, 2002, seção 6.3.2), que pode ser superestimado em áreas muito impermeáveis e íngremes."
    )
    metodo_tc = st.segmented_control("Método", ["Kirpich", "Giandotti", "Comparar métodos (Silveira, 2005)"],
                                     default="Kirpich", key="tc_metodo_sel") or "Kirpich"
    if metodo_tc != "Comparar métodos (Silveira, 2005)":
        col_dados, col_res = st.columns([3, 2])
    else:
        col_dados, col_res = st.container(), st.container()

    if metodo_tc == "Kirpich":
        with col_dados.container(border=True):
            st.markdown("**Dados da bacia**")
            c1, c2 = st.columns(2)
            with c1:
                L_kirpich = st.number_input("Comprimento do curso d'água (m)", min_value=1.0, value=500.0)
            with c2:
                i_kirpich = st.number_input("Declividade média (m/m)", min_value=0.001, value=0.05, format="%.3f")
            with c1:
                A_kirpich = st.number_input(
                    "Área da bacia (km²)", min_value=0.001, value=0.10, format="%.3f",
                    help="Não entra na fórmula de Kirpich; é usada apenas para verificar a faixa de aplicabilidade do método."
                )
        if col_dados.button("Calcular Tc (Kirpich)", type="primary"):
            tc_min = calcular_tc_kirpich(L_kirpich, i_kirpich)
            st.session_state["tc_min"] = tc_min
            st.session_state["tc_memoria"] = memoria_kirpich(L_kirpich, i_kirpich, tc_min)
            st.session_state["tc_alertas"] = [
                f"{a} O resultado foi calculado, mas deve ser usado com cautela (Kirpich, 1940; Silveira, 2005)."
                for a in verificar_faixa_kirpich(A_kirpich, L_kirpich, i_kirpich)]
            st.session_state["tc_metodo"] = "Kirpich"

    elif metodo_tc == "Giandotti":
        col_dados.info(
            f"O método de Giandotti foi desenvolvido para bacias maiores "
            f"({GIANDOTTI_FAIXA_AREA_KM2[0]:g} a {GIANDOTTI_FAIXA_AREA_KM2[1]:g} km²) e está fora do escopo de microdrenagem. "
            "Está incluído no PLUVIAH para comparação didática."
        )
        with col_dados.container(border=True):
            st.markdown("**Dados da bacia**")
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
        if col_dados.button("Calcular Tc (Giandotti)", type="primary"):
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
                col_dados.warning("A altitude média da bacia deve ser maior que a cota do exutório (H > 0).")

    elif metodo_tc.startswith("Comparar"):
        st.caption(
            "Dezoito fórmulas na forma uniformizada por Silveira (2005, Tabela 1), com a origem, a faixa das bacias em "
            "que foram obtidas (Tabela 7) e as recomendações do autor (Tabela 11). Para a mesma bacia, os resultados "
            "costumam variar várias vezes entre fórmulas — por isso a escolha do método importa."
        )
        with st.container(border=True):
            c1, c2, c3 = st.columns(3)
            A_cmp = c1.number_input("Área da bacia (km²) ", min_value=0.001, value=0.50, format="%.3f", key="cmp_A")
            L_cmp = c2.number_input("Comprimento do talvegue (km)", min_value=0.01, value=0.80, format="%.3f", key="cmp_L",
                                    help="Desde o divisor de águas até o exutório.")
            S_cmp = c3.number_input("Declividade (m/m)", min_value=0.0001, value=0.02, format="%.4f", key="cmp_S",
                                    help="Desnível entre a cabeceira e o exutório dividido pelo comprimento.")
            st.markdown("###### Parâmetros de algumas fórmulas")
            c1, c2, c3, c4 = st.columns(4)
            CN_cmp = c1.number_input("CN (SCS Lag)", 30.0, 100.0, 75.0, key="cmp_CN")
            Aimp_cmp = c2.number_input("Fração impermeável (Schaake, Desbordes)", 0.0, 1.0, 0.40, key="cmp_Aimp")
            C_cmp = c3.number_input("C (FAA)", 0.05, 1.0, 0.60, key="cmp_C")
            p_cmp = c4.number_input("Fração com mata (George Ribeiro)", 0.0, 1.0, 0.0, key="cmp_p")
            c1, c2, c3, c4 = st.columns(4)
            n_cmp = c1.number_input("n de Manning (Onda Cinemática)", 0.010, 0.500, 0.030, format="%.3f", key="cmp_n")
            i_cmp = c2.number_input("i de referência (mm/h, Onda Cin.)", 1.0, 300.0, 35.0, key="cmp_i",
                                    help="Silveira (2005) adotou 35 mm/h, valor de referência de McCuen et al. (1984).")
            N_cmp = c3.selectbox("Superfície (Kerby-Hathaway)", list(N_KERBY), index=2, key="cmp_N")
            k_cmp = c4.selectbox("Terreno (DNOS)", list(K_DNOS), index=1, key="cmp_k")
        if st.button("Comparar Métodos", type="primary"):
            st.session_state["tc_comparacao"] = comparar_metodos(
                A_cmp, L_cmp, S_cmp, dict(CN=CN_cmp, Aimp=Aimp_cmp, C=C_cmp, p_mata=p_cmp, n=n_cmp, i=i_cmp,
                                          N=N_KERBY[N_cmp], k=K_DNOS[k_cmp]))
        tab_tc = st.session_state.get("tc_comparacao")
        if tab_tc is not None:
            fig_tc = go.Figure(go.Bar(
                x=tab_tc["Tc (min)"], y=tab_tc["Método"], orientation="h",
                marker_color=["#1F6FB2" if d != "não" else "#B0B8C4" for d in tab_tc["Dentro da faixa"]]))
            fig_tc.update_layout(xaxis_title="Tempo de concentração (min)", template="plotly_white",
                                 height=520, margin=dict(t=10, b=10, l=10, r=10),
                                 yaxis=dict(autorange="reversed"), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.markdown("**Tc por fórmula** — em cinza, fórmulas cuja faixa de origem não inclui a bacia")
            st.plotly_chart(fig_tc, use_container_width=True, config={'displayModeBar': False})
            st.dataframe(tabela_br(tab_tc, 1), use_container_width=True, hide_index=True)
            botoes_exportar(tab_tc.round(2), "tempo_de_concentracao_metodos")
            c1, c2 = st.columns([2, 1])
            escolhido = c1.selectbox("Adotar o Tc de:", list(tab_tc["Método"]), key="cmp_escolhido")
            if c2.button("Adotar este Tc"):
                linha = tab_tc[tab_tc["Método"] == escolhido].iloc[0]
                st.session_state["tc_min"] = float(linha["Tc (min)"])
                st.session_state["tc_metodo"] = metodo_tc
                st.session_state["tc_alertas"] = ([f"A bacia está fora da faixa das bacias de origem da fórmula de {escolhido} "
                                                   f"({linha['Bacias de origem']}) (Silveira, 2005)."]
                                                  if linha["Dentro da faixa"] == "não" else [])
                st.session_state["tc_memoria"] = [
                    f"Fórmula de {escolhido}, na forma de Silveira (2005, Tabela 1): Tc (h), A (km²), L (km), S (m/m)",
                    f"A = {num(A_cmp, 3)} km²; L = {num(L_cmp, 3)} km; S = {num(S_cmp, 4)} m/m",
                    f"Tc = {num(linha['Tc (min)'])} min (adotado entre {len(tab_tc)} fórmulas, que variaram de "
                    f"{num(tab_tc['Tc (min)'].min(), 1)} a {num(tab_tc['Tc (min)'].max(), 1)} min)",
                ]

    with col_res:
        if st.session_state.get("tc_metodo") == metodo_tc and st.session_state.get("tc_min"):
            rotulo = st.session_state.get("cmp_escolhido", metodo_tc) if metodo_tc.startswith("Comparar") else metodo_tc
            with st.container(border=True):
                st.metric(f"Tempo de concentração adotado ({rotulo})", f"{num(st.session_state['tc_min'])} min")
                for alerta in st.session_state.get("tc_alertas", []):
                    st.warning(alerta)
            mostrar_memoria(st.session_state["tc_memoria"], "Tempo de concentração")
        elif metodo_tc != "Comparar métodos (Silveira, 2005)":
            st.info("Preencha os dados da bacia e clique em calcular.")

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
    with st.expander("Que período de retorno usar?"):
        st.caption("Valores usuais na literatura técnica brasileira. Regulamentos municipais e exigências do órgão "
                   "financiador prevalecem; veja também a aba Normas e Referências.")
        st.dataframe(TR_RECOMENDADO, hide_index=True, use_container_width=True)
    with st.expander("Risco de falha ao longo da vida útil"):
        st.caption("O período de retorno não é um intervalo garantido entre eventos. A chance de a chuva de projeto "
                   "ser igualada ou superada pelo menos uma vez em n anos é R = 1 − (1 − 1/TR)ⁿ "
                   "(Chow; Maidment; Mays, 1988). Não depende de série de chuva.")
        r1, r2 = st.columns(2)
        with r1.container(border=True):
            st.markdown("**Risco de uma obra**")
            a, b = st.columns(2)
            tr_r = a.number_input("TR (anos)", min_value=1, value=10, step=1, key="risco_tr")
            n_r = b.number_input("Vida útil (anos)", min_value=1, value=10, step=1, key="risco_n")
            st.metric("Risco de falha", f"{num(100 * risco_falha(tr_r, n_r), 1)} %")
        with r2.container(border=True):
            st.markdown("**TR para um risco aceito**")
            a, b = st.columns(2)
            r_ac = a.number_input("Risco aceito (%)", min_value=0.1, max_value=99.9, value=10.0, step=1.0, format="%.1f", key="risco_aceito")
            n_ac = b.number_input("Vida útil (anos)", min_value=1, value=50, step=1, key="risco_n2")
            st.metric("Período de retorno necessário", f"{num(tr_para_risco(r_ac / 100, n_ac), 0)} anos")
        st.markdown("**Risco (%) por período de retorno e vida útil**")
        st.dataframe(tabela_risco().map(lambda v: "> 99,9" if v >= 99.95 else num(v, 1)), use_container_width=True)
    if "chuva_fonte" not in st.session_state:
        st.session_state["chuva_fonte"] = fontes[0] if eq_atual() or not st.session_state.get("gumbel_params_tuple") else fontes[1]
    fonte = st.segmented_control("Fonte da intensidade", fontes, key="chuva_fonte") or fontes[0]

    col_dados, col_res = st.columns([3, 2])
    with col_dados.container(border=True):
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
                metodo_tab4 = st.radio("Distribuição", list(DISTRIBUICOES))
            dur_ajuste = st.session_state.get('duracao_idf_calculada')
            if dur_ajuste:
                st.caption(f"Duração da chuva: {fmt_duracao(dur_ajuste)}, a duração em que a distribuição foi ajustada.")

        if st.button("Calcular Chuva de Projeto", type="primary"):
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

    with col_res:
        if st.session_state.get('show_project_results', False):
            with st.container(border=True):
                st.metric("Intensidade de projeto", f"{num(st.session_state.get('intensidade_proj_result', 0))} mm/h")
                st.metric("Chuva de projeto", f"{num(st.session_state.get('chuva_proj_result', 0))} mm",
                          help=f"TR = {st.session_state.get('chuva_proj_tr')} anos; duração = "
                               f"{num(st.session_state.get('chuva_proj_duracao_min') or 0, 1)} min")
                if st.session_state.get('chuva_proj_aviso'):
                    st.warning(st.session_state['chuva_proj_aviso'])
            mostrar_memoria(st.session_state['chuva_proj_memoria'], "Chuva de projeto")
        else:
            st.info("Escolha o período de retorno e a duração e clique em calcular.")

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
        caixa = st.container(border=True)
        c1, c2, c3 = caixa.columns(3)
        tr_h = c1.number_input("Período de retorno (anos)", min_value=1, value=10, key="hiet_tr")
        dur_h = c2.number_input("Duração total da chuva (min)", min_value=5.0,
                                value=float(max(60.0, 2 * round(tc or 0))), step=5.0, key="hiet_dur")
        dt_h = c3.number_input("Intervalo de tempo (min)", min_value=1.0, value=10.0, step=1.0, key="hiet_dt")
        if caixa.button("Gerar Hietograma", type="primary"):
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
            m1, m2, m3 = st.columns(3)
            m1.metric("Chuva total", f"{num(h['Altura (mm)'].sum(), 1)} mm")
            m2.metric("Bloco mais intenso", f"{num(h['Altura (mm)'].max(), 1)} mm",
                      help=f"Intensidade de {num(h['Intensidade (mm/h)'].max(), 1)} mm/h no intervalo central.")
            m3.metric("Intervalos", f"{len(h)} × {dt_h:g} min")
            fig_h = go.Figure(go.Bar(x=(h["Início (min)"] + h["Fim (min)"]) / 2, y=h["Altura (mm)"],
                                     width=dt_h * 0.95, marker_color="#1F6FB2",
                                     hovertemplate="%{x:.0f} min: %{y:.2f} mm<extra></extra>"))
            fig_h.update_layout(xaxis_title="Tempo (min)", yaxis_title="Chuva no intervalo (mm)", height=380,
                                margin=dict(t=10, b=10, l=10, r=10),
                                template="plotly_white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_h, use_container_width=True, config={'displayModeBar': False})
            with st.expander("Ver a tabela do hietograma"):
                st.dataframe(tabela_br(h, 2), use_container_width=True, hide_index=True)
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
    i_calculada = st.session_state.get("intensidade_proj_result")
    col_dados, col_res = st.columns([3, 2])
    caixa = col_dados.container(border=True)
    caixa.markdown("**Dados**")
    if "vazao_origem_i" not in st.session_state:
        st.session_state["vazao_origem_i"] = "Calculada na aba Chuva de Projeto" if i_calculada else "Informar o valor"
    origem_i = caixa.segmented_control("Intensidade da chuva de projeto",
                                       ["Calculada na aba Chuva de Projeto", "Informar o valor"],
                                       key="vazao_origem_i") or "Informar o valor"
    if origem_i.startswith("Calculada"):
        intensidade_chuva = i_calculada
        if intensidade_chuva:
            caixa.markdown(f"Intensidade de projeto: **{num(intensidade_chuva)} mm/h**")
        else:
            caixa.warning("Calcule a intensidade da chuva na página 'Chuva de Projeto' primeiro, ou informe o valor.")
    else:
        intensidade_chuva = caixa.number_input("Intensidade (mm/h)", min_value=0.1, value=80.0, key="vazao_i_manual",
                                            help="Intensidade para a duração igual ao tempo de concentração e o "
                                                 "período de retorno do projeto, de uma equação ou curva IDF publicada.")

    with col_dados.expander("Calcular C ponderado pelas superfícies da bacia"):
        st.caption("Informe a área de cada tipo de superfície e o C adotado, dentro da faixa de referência. "
                   "C = Σ(Cᵢ·Aᵢ) / ΣAᵢ.")
        tabela_c = st.radio("Tabela de referência:", ["SUDERHSA (2002), Manual de Drenagem Urbana da RMC, Tab. 4.1",
                                                      "Faixas usuais (TxDOT Hydraulic Design Manual, Tab. 4-10)"],
                            key="c_tabela")
        if tabela_c.startswith("SUDERHSA"):
            ref = pd.DataFrame(C_SUDERHSA, columns=["Superfície", "C recomendado", "C mínimo", "C máximo"])
            base = ref.assign(**{"Área (ha)": 0.0, "C adotado": ref["C recomendado"]})
        else:
            ref = pd.DataFrame(C_REFERENCIA, columns=["Superfície", "C mínimo", "C máximo"])
            base = ref.assign(**{"Área (ha)": 0.0, "C adotado": ((ref["C mínimo"] + ref["C máximo"]) / 2).round(2)})
        editado = st.data_editor(base[["Superfície", "C mínimo", "C máximo", "C adotado", "Área (ha)"]],
                                 disabled=["Superfície", "C mínimo", "C máximo"], hide_index=True,
                                 use_container_width=True, key=f"c_editor_{tabela_c[:3]}")
        usadas = editado[editado["Área (ha)"] > 0]
        if not usadas.empty:
            Cp = c_ponderado(usadas["Área (ha)"], usadas["C adotado"])
            st.metric("C ponderado", f"{Cp:.3f}", help=f"Área total: {usadas['Área (ha)'].sum():.2f} ha")
            fora = usadas[(usadas["C adotado"] < usadas["C mínimo"]) | (usadas["C adotado"] > usadas["C máximo"])]
            if not fora.empty:
                st.warning("C adotado fora da faixa de referência em: " + ", ".join(fora["Superfície"]) + ".")
            if st.button("Usar este C e esta área"):
                st.session_state["C_input"] = round(float(Cp), 3)
                st.session_state["A_input"] = float(usadas["Área (ha)"].sum())
                st.session_state["c_ponderado_memoria"] = [
                    "C ponderado: C = Σ(Cᵢ·Aᵢ) / ΣAᵢ",
                    *[f"  {row['Superfície']}: C = {num(row['C adotado'])}, A = {num(row['Área (ha)'])} ha"
                      for _, row in usadas.iterrows()],
                    f"C = {num(Cp, 3)}; A total = {num(usadas['Área (ha)'].sum())} ha",
                ]
                st.rerun()
    st.session_state.setdefault("C_input", 0.6)
    st.session_state.setdefault("A_input", 5.0)
    c1, c2 = caixa.columns(2)
    C = c1.number_input("Coeficiente de escoamento (C)", min_value=0.05, max_value=1.0, key="C_input")
    A = c2.number_input("Área de contribuição (ha)", min_value=0.01, key="A_input")

    if caixa.button("Calcular Vazão de Projeto", type="primary"):
        if intensidade_chuva:
            Q = calcular_vazao_racional(C, intensidade_chuva, A)
            st.session_state.update({"q_projeto": Q, "vazao_C": C, "vazao_A": A,
                                     "vazao_memoria": (st.session_state.get("c_ponderado_memoria", []) if
                                                       st.session_state.get("C_input") == C else [])
                                                      + memoria_racional(C, intensidade_chuva, A, Q)})
        else:
            caixa.error("Não foi possível calcular. A intensidade da chuva não foi definida.")
    with col_res:
        if st.session_state.get("q_projeto"):
            with st.container(border=True):
                st.metric("Vazão de projeto", f"{num(st.session_state['q_projeto'], 3)} m³/s",
                          help=f"{num(st.session_state['q_projeto'] * 1000, 0)} L/s")
                st.caption("Segue como valor inicial para sarjetas, condutos, canais e cenários.")
            mostrar_memoria(st.session_state["vazao_memoria"], "Vazão de projeto")
        else:
            st.info("Informe a intensidade, C e a área e clique em calcular.")

# --- ABA: SARJETAS E BOCAS DE LOBO ---
elif pagina_selecionada == "Sarjetas e Bocas de Lobo":
    st.markdown("## <i class='fas fa-road'></i> Sarjetas e Bocas de Lobo", unsafe_allow_html=True)
    explicar(
        "Na microdrenagem, a água escoa primeiro pela **sarjeta**, junto ao meio-fio, até ser captada pelas **bocas "
        "de lobo** e levada às galerias. A sarjeta tem capacidade limitada pela largura de alagamento aceitável na "
        "via. Quando a vazão acumulada passa dessa capacidade, é preciso uma boca de lobo.\n\n"
        "**Capacidade da sarjeta** (seção triangular, equação de Manning modificada do HEC-22): "
        "Q = (0,376/n)·Sx^(5/3)·SL^(1/2)·T^(8/3), com Sx a declividade transversal da via, SL a longitudinal e T a "
        "largura de alagamento; a lâmina junto ao meio-fio é y = T·Sx. Na prática, a capacidade teórica é reduzida "
        "por um **fator** que depende de SL (obstruções e sedimentos em ruas planas; velocidade excessiva em ruas "
        "íngremes; DAEE/CETESB, 1980).\n\n"
        "**Boca de lobo de guia**: Q = 1,7·L·y^(3/2) (L, comprimento da abertura; y, lâmina na entrada), também "
        "multiplicada por uma fração que considera obstruções."
    )
    with st.container(border=True):
        st.markdown("##### Sarjeta")
        c1, c2, c3, c4 = st.columns(4)
        n_sj = c1.number_input("n de Manning", 0.010, 0.050, 0.016, format="%.3f", key="sj_n",
                               help="Asfalto liso 0,013; rugoso 0,016; vias públicas 0,017 (SUDERHSA, 2002).")
        Sx_sj = c2.number_input("Declividade transversal Sx (m/m)", 0.005, 0.10, 0.03, format="%.3f", key="sj_Sx")
        SL_sj = c3.number_input("Declividade longitudinal SL (m/m)", 0.001, 0.20, 0.01, format="%.3f", key="sj_SL")
        h_guia = c4.number_input("Altura do meio-fio (m)", 0.05, 0.30, 0.15, format="%.2f", key="sj_h")
        c1, c2 = st.columns(2)
        T_sj = c1.number_input("Largura de alagamento admitida T (m)", 0.1, 10.0, 2.0, step=0.1, key="sj_T",
                               help="Largura da faixa da pista que pode ficar alagada; definida pelo regulamento local.")
        Q_sj = c2.number_input("Vazão afluente à sarjeta (m³/s)", min_value=0.0, value=0.030, format="%.3f", key="sj_Q",
                               help="Vazão que chega à sarjeta no trecho analisado (Método Racional com a área que "
                                    "contribui até este ponto), não a vazão de toda a bacia.")
    y_sj = T_sj * Sx_sj
    Q_teor = capacidade_sarjeta(n_sj, Sx_sj, SL_sj, T_sj)
    f_red = fator_reducao_sarjeta(SL_sj)
    Q_adm = Q_teor * f_red
    c1, c2, c3 = st.columns(3)
    c1.metric("Lâmina junto ao meio-fio", f"{y_sj * 100:.1f} cm")
    c2.metric("Capacidade teórica", f"{Q_teor * 1000:.0f} L/s")
    c3.metric("Capacidade admissível", f"{Q_adm * 1000:.0f} L/s", help=f"Fator de redução {f_red:.2f} para SL = {SL_sj:.1%}.")
    if y_sj > h_guia:
        st.error("A lâmina passa da altura do meio-fio: reduza a largura de alagamento.")
    if Q_sj > 0:
        T_nec = largura_para_vazao(Q_sj / f_red, n_sj, Sx_sj, SL_sj)
        if Q_sj <= Q_adm:
            st.success(f"A sarjeta conduz a vazão afluente ({Q_sj * 1000:.0f} L/s); largura de alagamento resultante: "
                       f"{largura_para_vazao(Q_sj, n_sj, Sx_sj, SL_sj):.2f} m (sem redução).")
        else:
            st.warning(f"A vazão afluente ({Q_sj * 1000:.0f} L/s) passa da capacidade admissível. Seria preciso alagar "
                       f"{T_nec:.2f} m da pista; preveja uma boca de lobo antes deste ponto.")
    with st.expander("Fatores de redução pela declividade longitudinal (DAEE/CETESB, 1980)"):
        st.dataframe(pd.DataFrame([(f"{a * 100:g}%", f) for a, f in FATOR_SARJETA],
                                  columns=["Declividade longitudinal", "Fator de redução"]), hide_index=True)
        st.caption("Entre os valores tabelados, o PLUVIAH interpola linearmente. Fonte: DAEE/CETESB (1980), "
                   "reproduzido em SUDERHSA (2002), Tabela 6.3.")

    with st.container(border=True):
        st.markdown("##### Boca de lobo de guia")
        c1, c2, c3 = st.columns(3)
        L_bl = c1.number_input("Comprimento da abertura L (m)", 0.3, 5.0, 1.0, step=0.1, key="bl_L")
        y_bl = c2.number_input("Lâmina na entrada y (m)", 0.01, 0.30, float(round(min(y_sj, h_guia), 3)), format="%.3f", key="bl_y")
        tipo_bl = c3.selectbox("Localização e tipo", [f"{a} — {b}" for a, b, _ in REDUCAO_BOCA_LOBO.itertuples(index=False)
                                                      if "guia" in b.lower()], key="bl_tipo")
        frac = float(REDUCAO_BOCA_LOBO[[f"{a} — {b}" == tipo_bl for a, b, _ in REDUCAO_BOCA_LOBO.itertuples(index=False)]]
                     ["Fração da capacidade teórica"].iloc[0])
        Q_bl = boca_de_lobo_guia(L_bl, y_bl)
        c1, c2 = st.columns(2)
        c1.metric("Capacidade teórica", f"{Q_bl * 1000:.0f} L/s")
        c2.metric("Capacidade de projeto", f"{Q_bl * frac * 1000:.0f} L/s", help=f"Fração {frac:.0%} (DAEE/CETESB, 1980).")
        if Q_sj > 0:
            n_bl = int(np.ceil(Q_sj / (Q_bl * frac)))
            st.caption(f"Para captar {Q_sj * 1000:.0f} L/s seriam necessárias {n_bl} boca(s) de lobo como esta.")
        if y_bl > h_guia:
            st.warning("A fórmula vale para lâmina até a altura da abertura.")
        with st.expander("Frações da capacidade teórica das bocas de lobo (DAEE/CETESB, 1980)"):
            st.dataframe(REDUCAO_BOCA_LOBO, hide_index=True, use_container_width=True)
    mostrar_memoria([
        "Sarjeta (HEC-22): Q = (0,376/n)·Sx^(5/3)·SL^(1/2)·T^(8/3)",
        f"Q = (0,376/{num(n_sj, 3)}) × {num(Sx_sj, 3)}^(5/3) × {num(SL_sj, 3)}^(1/2) × {num(T_sj, 2)}^(8/3) = {num(Q_teor, 4)} m³/s",
        f"Lâmina y = T·Sx = {num(y_sj, 3)} m; fator de redução para SL = {num(SL_sj * 100, 1)}%: {num(f_red)}; "
        f"capacidade admissível = {num(Q_adm, 4)} m³/s",
        f"Boca de lobo de guia: Q = 1,7·L·y^(3/2) = 1,7 × {num(L_bl, 2)} × {num(y_bl, 3)}^(3/2) = {num(Q_bl, 4)} m³/s; "
        f"× {num(frac)} = {num(Q_bl * frac, 4)} m³/s",
    ], "Sarjeta e boca de lobo")

# --- ABA: HIDROGRAMA (SCS) ---
elif pagina_selecionada == "Hidrograma (SCS)":
    st.markdown("## <i class='fas fa-chart-area'></i> Hidrograma de Projeto — Método SCS", unsafe_allow_html=True)
    explicar(
        "O Método Racional dá só a **vazão de pico** e vale para bacias pequenas. O método do SCS (atual NRCS) "
        "dá o **hidrograma** inteiro, em duas etapas:\n\n"
        "1. **Chuva efetiva** pelo número de curva CN, que resume o tipo de solo e a cobertura: "
        "S = 25400/CN − 254 (mm), Ia = 0,2·S e Q = (P − Ia)²/(P − Ia + S). CN alto (áreas impermeáveis) gera "
        "mais escoamento.\n"
        "2. **Hidrograma unitário triangular**: tp = Δt/2 + 0,6·tc, qp = 0,208·A/tp (m³/s por mm de chuva efetiva, "
        "A em km²) e tempo de base 2,67·tp. O hidrograma de projeto é a convolução da chuva efetiva de cada "
        "intervalo do hietograma com esse hidrograma unitário.\n\n"
        "Valores de CN por tipo de solo e cobertura estão no NEH 630, cap. 9, e no TR-55 do NRCS."
    )
    eq = eq_atual()
    if not eq:
        st.warning("Defina uma equação de chuvas intensas na aba Equação IDF primeiro.")
    else:
        tc = st.session_state.get("tc_min")
        caixa = st.container(border=True)
        c1, c2, c3 = caixa.columns(3)
        with caixa.expander("Escolher o CN pela tabela (SUDERHSA, 2002, Tab. 4.3)"):
            e1, e2 = st.columns([3, 2])
            uso_cn = e1.selectbox("Uso do solo", list(CN_SUDERHSA["Uso do solo"]), key="cn_uso")
            grupo_cn = e2.selectbox("Grupo hidrológico do solo", list(GRUPOS_SOLO), format_func=GRUPOS_SOLO.get, key="cn_grupo")
            cn_tab = int(CN_SUDERHSA.loc[CN_SUDERHSA["Uso do solo"] == uso_cn, grupo_cn].item())
            st.caption(f"CN = {cn_tab}. Para áreas com usos diferentes, use a média dos CN ponderada pela área.")
            if st.button("Usar este CN"):
                st.session_state["scs_CN"] = float(cn_tab)
                st.rerun()
            st.dataframe(CN_SUDERHSA, hide_index=True, use_container_width=True)
        st.session_state.setdefault("scs_CN", 80.0)
        CN_s = c1.number_input("Número de curva (CN)", min_value=30.0, max_value=100.0, key="scs_CN")
        A_s = c2.number_input("Área da bacia (km²)", min_value=0.001,
                              value=float(st.session_state.get("vazao_A") or 5.0) / 100.0, format="%.3f", key="scs_A")
        tc_s = c3.number_input("Tempo de concentração (min)", min_value=1.0,
                               value=float(round(tc, 1)) if tc else 30.0, key="scs_tc")
        c1, c2, c3 = caixa.columns(3)
        tr_s = c1.number_input("Período de retorno (anos) ", min_value=1, value=10, key="scs_tr")
        dt_rec = max(1.0, round(0.133 * tc_s))
        dt_s = c2.number_input("Intervalo de tempo Δt (min)", min_value=1.0, value=float(dt_rec), step=1.0, key="scs_dt",
                               help=f"O NEH 630 recomenda Δt ≈ 0,133·tc ({0.133 * tc_s:.1f} min) e não mais que 0,25·tp.")
        dur_s = c3.number_input("Duração da chuva (min)", min_value=5.0, value=float(max(60.0, 2 * round(tc_s))),
                                step=5.0, key="scs_dur")
        if caixa.button("Calcular Hidrograma", type="primary"):
            try:
                hiet = hietograma_blocos_alternados(eq["K"], eq["a"], eq["b"], eq["c"], tr_s, dur_s, dt_s)
                hid, res = hidrograma_scs(hiet["Altura (mm)"].values, CN_s, A_s, tc_s / 60.0, dt_s / 60.0)
                st.session_state["scs"] = {"hiet": hiet, "hid": hid, "res": res, "params": (CN_s, A_s, tc_s, tr_s, dt_s, dur_s)}
            except ValueError as e:
                st.error(str(e))
        if st.session_state.get("scs"):
            d = st.session_state["scs"]
            res, hid, hiet = d["res"], d["hid"], d["hiet"]
            CN_s, A_s, tc_s, tr_s, dt_s, dur_s = d["params"]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Vazão de pico", f"{num(res['Vazão de pico (m³/s)'], 3)} m³/s",
                      help=f"Aos {num(res['Tempo do pico (min)'], 0)} min.")
            c2.metric("Chuva total", f"{num(res['P total (mm)'], 1)} mm")
            c3.metric("Chuva efetiva", f"{num(res['Chuva efetiva (mm)'], 1)} mm",
                      help=f"{num(100 * res['Chuva efetiva (mm)'] / res['P total (mm)'], 0)}% da chuva total escoa.")
            c4.metric("Volume escoado", f"{res['Volume escoado (m³)']:,.0f} m³".replace(",", "."))
            if dt_s > 0.25 * res["tp (h)"] * 60:
                st.warning(f"Δt maior que 0,25·tp ({0.25 * res['tp (h)'] * 60:.1f} min): reduza o intervalo (NEH 630, cap. 16).")
            ip = st.session_state.get("intensidade_proj_result")
            if st.session_state.get("vazao_C") and ip:
                q_rac = st.session_state["vazao_C"] * ip * A_s * 100 / 360.0
                st.caption(f"Para comparação: o Método Racional com C = {num(st.session_state['vazao_C'])} e a intensidade "
                           f"de projeto ({num(ip, 1)} mm/h) daria {num(q_rac, 3)} m³/s para {num(A_s * 100, 1)} ha.")
            centro = (hiet["Início (min)"] + hiet["Fim (min)"]) / 2
            fig = go.Figure()
            fig.add_trace(go.Bar(x=centro, y=hiet["Altura (mm)"], name="Chuva total (mm)", marker_color="#B0B8C4",
                                 width=dt_s * 0.9, yaxis="y2"))
            fig.add_trace(go.Bar(x=centro, y=res["chuva_efetiva"], name="Chuva efetiva (mm)", marker_color="#1F6FB2",
                                 width=dt_s * 0.9, yaxis="y2"))
            fig.add_trace(go.Scatter(x=hid["Tempo (min)"], y=hid["Vazão (m³/s)"], name="Vazão (m³/s)",
                                     line=dict(color="#D55E00", width=3)))
            p_max = float(hiet["Altura (mm)"].max())
            fig.update_layout(template="plotly_white", height=440, barmode="overlay", xaxis_title="Tempo (min)",
                              margin=dict(t=10, b=10, l=10, r=10),
                              yaxis=dict(title="Vazão (m³/s)", range=[0, 1.6 * float(hid["Vazão (m³/s)"].max())]),
                              yaxis2=dict(title="Chuva no intervalo (mm)", overlaying="y", side="right",
                                          range=[2.5 * p_max, 0], showgrid=False, tickformat=".1f", nticks=5),
                              paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                              legend=dict(orientation="h", y=1.08, x=0))
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
            if st.button("Usar a vazão de pico como vazão de projeto"):
                st.session_state["q_projeto"] = res["Vazão de pico (m³/s)"]
                st.success("Vazão de projeto atualizada para os condutos e canais.")
            with st.expander("Ver a tabela do hidrograma"):
                st.dataframe(tabela_br(hid, {"Tempo (min)": 0, "Vazão (m³/s)": 4}), use_container_width=True, hide_index=True)
                botoes_exportar(hid.round(4), "hidrograma_scs")
            mostrar_memoria([
                f"S = 25400/CN − 254 = 25400/{num(CN_s, 0)} − 254 = {num(res['S (mm)'], 1)} mm; Ia = 0,2·S = {num(res['Ia (mm)'], 1)} mm",
                f"Chuva total ({num(dur_s, 0)} min, TR {tr_s} anos, blocos alternados) = {num(res['P total (mm)'], 1)} mm; "
                f"chuva efetiva Q = (P − Ia)²/(P − Ia + S) = {num(res['Chuva efetiva (mm)'], 1)} mm",
                f"HU triangular: tp = Δt/2 + 0,6·tc = {num(dt_s / 120, 3)} + 0,6 × {num(tc_s / 60, 3)} = {num(res['tp (h)'], 3)} h",
                f"qp = 0,208·A/tp = 0,208 × {num(A_s, 3)} / {num(res['tp (h)'], 3)} = {num(res['qp do HU (m³/s/mm)'], 4)} m³/s por mm; "
                f"tb = 2,67·tp = {num(res['tb (h)'], 3)} h",
                f"Convolução da chuva efetiva com o HU: vazão de pico = {num(res['Vazão de pico (m³/s)'], 3)} m³/s "
                f"aos {num(res['Tempo do pico (min)'], 0)} min",
            ], "Hidrograma SCS")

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
    col_dados, col_res = st.columns([2, 3])
    with col_dados.container(border=True):
        st.markdown("**Dados**")
        Q = st.number_input("Vazão de Projeto Q (m³/s)", min_value=0.0, value=Q_default, format="%.3f")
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

    if col_dados.button("Dimensionar Conduto", type="primary"):
        with col_res:
            if Q > 0:
                d_teorico = diametro_teorico_circular(Q, n, S)
                dn_mm, Q_calc = dimensionar_conduto_circular(Q, n, S, d_min_mm=d_min_mm, criterio_yD=criterio_yD)
                # DN que bastaria so pela capacidade a secao cheia, para informar quando o y/D exige um maior
                dn_capacidade, _ = dimensionar_conduto_circular(Q, n, S, d_min_mm=d_min_mm, criterio_yD=None)

                if dn_mm:
                    d_rec = dn_mm / 1000.0
                    st.markdown(f"**Diâmetro comercial adotado: DN {dn_mm}** (teórico mínimo: {num(d_teorico * 1000, 0)} mm)")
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

                    c1, c2, c3 = st.columns(3)
                    c1.metric("Diâmetro adotado", f"DN {dn_mm}")
                    c2.metric("Velocidade", f"{num(V)} m/s", help=f"Na vazão de projeto, com a lâmina parcial do DN {dn_mm}.")
                    c3.metric("Enchimento y/D", num(razao_yD) if razao_yD is not None else "—")
                    st.dataframe(pd.DataFrame([
                        ("Diâmetro teórico mínimo (cálculo contínuo)", f"{num(d_teorico * 1000, 0)} mm"),
                        (f"Capacidade do DN {dn_mm} a seção cheia", f"{num(Q_calc, 3)} m³/s"),
                        ("Área da seção cheia", f"{num(A_cheia, 3)} m²"),
                        ("Tensão de arraste média (seção cheia)", f"{num(tau)} Pa"),
                    ], columns=["Grandeza", "Valor"]), hide_index=True, use_container_width=True)

                    if V < V_MIN_GALERIA:
                        st.warning(f"Velocidade abaixo da mínima de autolimpeza usual ({V_MIN_GALERIA:.2f} m/s em galerias de "
                                   "concreto; SUDERHSA, 2002): risco de sedimentação. Considere maior declividade.")
                    elif V > V_MAX_GALERIA:
                        st.warning(f"Velocidade acima da máxima usual ({V_MAX_GALERIA:.1f} m/s em galerias de concreto; "
                                   "SUDERHSA, 2002): risco de erosão. Considere poços de queda ou menor declividade.")
                    else:
                        st.caption(f"Velocidade dentro da faixa usual para galerias de concreto ({V_MIN_GALERIA:.2f} a "
                                   f"{V_MAX_GALERIA:.1f} m/s; SUDERHSA, 2002). Recobrimento mínimo usual sem proteção "
                                   "estrutural: 1,0 m.")
                    if razao_yD is not None:
                        if dentro_criterio:
                            st.success(f"Enchimento dentro do critério de projeto (y/D ≤ {num(criterio_yD)}).")
                        else:
                            st.warning(f"Enchimento acima do critério de projeto (y/D ≤ {num(criterio_yD)}).")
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

    else:
        col_res.info("Informe a vazão e os parâmetros do conduto e clique em dimensionar.")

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
        st.markdown("**Seção e rugosidade**")
        tipo = st.segmented_control("Tipo de seção", ["Trapezoidal", "Retangular", "Triangular"], default="Trapezoidal",
                                    key="canal_tipo") or "Trapezoidal"
        c1, c2, c3, c4 = st.columns(4)
        S_canal = c1.number_input("Declividade do canal (S)", value=0.001, format="%.4f", key="canal_S")
        mat = c2.selectbox("Material (rugosidade típica)", list(MATERIAIS_MANNING.keys()), index=0, key="canal_mat")
        n_canal = c2.number_input("Coeficiente de Manning (n)", value=float(MATERIAIS_MANNING[mat]), format="%.3f", key="canal_n")
        b = 0.0
        z = 0.0
        if tipo == "Trapezoidal":
            b = c3.number_input("Largura da base (b)", value=1.0, key="canal_b_trap")
            z = c4.number_input("Talude (z)", value=1.5, key="canal_z_trap", help="Horizontal por vertical (z:1).")
        elif tipo == "Retangular":
            b = c3.number_input("Largura (b)", value=1.0, key="canal_b_ret")
        elif tipo == "Triangular":
            z = c3.number_input("Talude (z)", value=1.5, key="canal_z_tri", help="Horizontal por vertical (z:1).")

    aba_y, aba_q, aba_b = st.tabs(["Profundidade normal para uma vazão", "Capacidade da seção",
                                   "Largura da base para uma vazão"])

    with aba_y:
        col_dados, col_res = st.columns([2, 3])
        q_dim_y = col_dados.number_input("Vazão de Projeto (Q)", min_value=0.0, value=st.session_state.get("q_projeto", 0.0),
                                         format="%.3f", key="q_dim_y")
        if col_dados.button("Calcular Profundidade (y)", type="primary"):
            if q_dim_y > 0:
                yn = y_normal(q_dim_y, b, z, S_canal, n_canal)
                if yn:
                    yc = y_critico(q_dim_y, b, z)
                    A, P, T = geom_trapezio(b, z, yn)
                    Fr = froude(q_dim_y, A, T)
                    regime = "Subcrítico" if yn > yc else "Supercrítico"
                    st.session_state.update({'canal_V': q_dim_y / A if A > 0 else None, 'canal_Fr': Fr,
                                             'canal_yn': yn, 'canal_yc': yc, 'canal_regime': regime,
                                             'canal_memoria': memoria_canal(q_dim_y, b, z, S_canal, n_canal, yn, A, P, T, yc, Fr)})
                else:
                    col_dados.error("Não foi possível encontrar a profundidade.")
                    st.session_state.pop('canal_yn', None)
            else:
                col_dados.warning("Informe uma vazão de projeto > 0.")
        with col_res:
            if st.session_state.get('canal_yn'):
                c1, c2, c3 = st.columns(3)
                c1.metric("Profundidade normal", f"{num(st.session_state['canal_yn'], 3)} m")
                c2.metric("Profundidade crítica", f"{num(st.session_state['canal_yc'], 3)} m")
                c3.metric("Regime", st.session_state['canal_regime'],
                          help=f"Froude = {num(st.session_state.get('canal_Fr') or 0)}")
                V_canal = st.session_state.get('canal_V')
                if V_canal:
                    c1, c2 = st.columns([1, 2])
                    c1.metric("Velocidade média", f"{num(V_canal)} m/s")
                    rev = c2.selectbox("Revestimento (velocidade máxima admissível, DNIT IPR-724, Tab. 31)",
                                       list(V_MAX_REVESTIMENTO), index=list(V_MAX_REVESTIMENTO).index("Concreto de cimento Portland"),
                                       key="canal_rev")
                    v_lo, v_hi = V_MAX_REVESTIMENTO[rev]
                    faixa = f"{num(v_hi)} m/s" if v_lo == v_hi else f"{num(v_lo)} a {num(v_hi)} m/s"
                    if V_canal > v_hi:
                        st.warning(f"Velocidade acima da máxima admissível para {rev.lower()} ({faixa}): risco de erosão.")
                    elif V_canal > v_lo:
                        st.info(f"Velocidade dentro da faixa-limite para {rev.lower()} ({faixa}): verifique as condições locais.")
                    else:
                        st.success(f"Velocidade abaixo da máxima admissível para {rev.lower()} ({faixa}).")
                mostrar_memoria(st.session_state['canal_memoria'], "Canal aberto")
            else:
                st.info("Informe a vazão e clique em calcular.")

    with aba_q:
        col_dados, col_res = st.columns([2, 3])
        y_verif = col_dados.number_input("Profundidade (y) para verificação", value=0.5, key="y_verif")
        if col_dados.button("Verificar Vazão", type="primary"):
            A, P, T = geom_trapezio(b, z, y_verif)
            Q_calc = manning_Q(A, P, S_canal, n_canal)
            col_res.metric("Capacidade de vazão do canal", f"{num(Q_calc, 3)} m³/s",
                           help=f"Área molhada {num(A, 3)} m²; perímetro molhado {num(P, 3)} m.")

    with aba_b:
        col_dados, col_res = st.columns([2, 3])
        q_dim_b = col_dados.number_input("Vazão de Projeto (Q)", min_value=0.0, value=st.session_state.get("q_projeto", 0.0),
                                         format="%.3f", key="q_dim_b")
        y_proj = col_dados.number_input("Profundidade de projeto (y)", value=0.5, key="y_proj_b")
        if tipo == "Triangular":
            col_res.info("O dimensionamento de largura não se aplica a canais triangulares (b = 0).")
        elif col_dados.button("Calcular Largura (b)", type="primary"):
            if q_dim_b > 0:
                b_sol = b_para_Q(q_dim_b, z, y_proj, S_canal, n_canal)
                if b_sol:
                    col_res.metric("Largura da base necessária", f"{num(b_sol, 3)} m")
                else:
                    col_res.error("Não foi possível encontrar a largura.")
            else:
                col_res.warning("Informe uma vazão de projeto > 0.")

# --- ABA: DETENÇÃO ---
elif pagina_selecionada == "Detenção":
    st.markdown("## <i class='fas fa-box'></i> Pré-dimensionamento de Reservatório de Detenção", unsafe_allow_html=True)
    explicar(
        "Um reservatório de detenção guarda temporariamente o excesso de escoamento e o libera com uma **vazão "
        "de saída limitada** — em geral a vazão que a área gerava antes da urbanização. No **método da curva "
        "envelope** (Silveira e Goldenfum, 2007), para cada duração t calcula-se o volume que entra, "
        "C·i(TR, t)·A·t, e o que sai, Qs·t; o volume do reservatório é a **maior diferença** entre os dois, que "
        "ocorre na **duração crítica**. É um pré-dimensionamento: o projeto final verifica o amortecimento com "
        "o hidrograma e a curva do dispositivo de saída."
    )
    eq = eq_atual()
    if not eq:
        st.warning("Defina uma equação de chuvas intensas na aba Equação IDF primeiro.")
    else:
        caixa = st.container(border=True)
        c1, c2, c3 = caixa.columns(3)
        A_d = c1.number_input("Área de contribuição (ha) ", min_value=0.01,
                              value=float(st.session_state.get("vazao_A") or 5.0), key="det_A")
        C_d = c2.number_input("C após a urbanização", 0.05, 1.0, float(st.session_state.get("vazao_C") or 0.8), key="det_C")
        tr_d = c3.number_input("Período de retorno (anos)  ", min_value=1, value=10, key="det_tr")
        modo_qs = caixa.segmented_control("Vazão de saída (Qs)", ["Vazão de pré-urbanização (Método Racional)",
                                                    "Vazão específica de regulamento (L/s·ha)", "Valor informado"],
                           default="Vazão de pré-urbanização (Método Racional)",
                           key="det_modo") or "Vazão de pré-urbanização (Método Racional)"
        if modo_qs.startswith("Vazão de pré"):
            c1, c2 = caixa.columns(2)
            C_pre = c1.number_input("C antes da urbanização", 0.05, 1.0, 0.25, key="det_Cpre")
            tc_pre = c2.number_input("Tempo de concentração antes da urbanização (min)", min_value=1.0,
                                     value=float(round(st.session_state.get("tc_min") or 30.0, 1)), key="det_tcpre")
            i_pre = float(intensidade_equacao(eq["K"], eq["a"], eq["b"], eq["c"], tr_d, tc_pre))
            Qs = calcular_vazao_racional(C_pre, i_pre, A_d)
            caixa.caption(f"Qs = C·i·A/360 = {C_pre:.2f} × {i_pre:.1f} × {A_d:.2f} / 360 = **{Qs:.3f} m³/s** "
                       f"(i para t = {tc_pre:g} min e TR = {tr_d} anos).")
        elif modo_qs.startswith("Vazão específica"):
            opcoes_qe = list(VAZAO_RESTRICAO) + ["Outro valor"]
            c1, c2 = caixa.columns(2)
            reg = c1.selectbox("Regulamento", opcoes_qe, key="det_reg")
            if reg == "Outro valor":
                qe = c2.number_input("Vazão específica (L/s·ha)", min_value=0.0, value=20.0, key="det_qe")
            else:
                qe = VAZAO_RESTRICAO[reg][0]
                c2.caption(f"Fonte: {VAZAO_RESTRICAO[reg][1]}. Confira o regulamento vigente do seu município.")
            Qs = qe * A_d / 1000.0
            caixa.caption(f"Qs = {qe:g} L/(s·ha) × {A_d:.2f} ha = **{Qs:.3f} m³/s**.")
        else:
            Qs = caixa.number_input("Vazão de saída Qs (m³/s)", min_value=0.0, value=0.1, format="%.3f", key="det_Qs")
        if caixa.button("Calcular Volume", type="primary"):
            curva, res = volume_curva_envelope(eq, tr_d, C_d, A_d, Qs)
            st.session_state["detencao"] = {"curva": curva, "res": res, "params": (A_d, C_d, tr_d, Qs)}
        if st.session_state.get("detencao"):
            d = st.session_state["detencao"]
            curva, res = d["curva"], d["res"]
            A_d, C_d, tr_d, Qs = d["params"]
            c1, c2, c3 = st.columns(3)
            c1.metric("Volume de detenção", f"{res['Volume de detenção (m³)']:,.0f} m³".replace(",", "."))
            c2.metric("Duração crítica", f"{res['Duração crítica (min)']:.0f} min")
            c3.metric("Volume por hectare", f"{res['Volume de detenção (m³)'] / A_d:,.0f} m³/ha".replace(",", "."),
                      help=f"Vazão de saída: {num(Qs, 3)} m³/s.")
            if res["no_limite"]:
                st.warning("O volume máximo ocorreu no limite de 24 h: a vazão de saída é pequena demais para a área "
                           "e o volume calculado é só um limite inferior.")
            if res["Duração crítica (min)"] > eq["t_max"] or res["Duração crítica (min)"] < eq["t_min"]:
                st.warning(f"A duração crítica está fora da faixa de validade da equação ({eq['t_min']:g} a {eq['t_max']:g} min).")
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=curva["Duração (min)"], y=curva["Volume afluente (m³)"], name="Volume afluente",
                                     line=dict(color="#1F6FB2")))
            fig.add_trace(go.Scatter(x=curva["Duração (min)"], y=curva["Volume efluente (m³)"], name="Volume efluente",
                                     line=dict(color="#D55E00", dash="dash")))
            fig.add_trace(go.Scatter(x=curva["Duração (min)"], y=curva["Diferença (m³)"].clip(lower=0), name="Diferença (volume a reservar)",
                                     line=dict(color="#009E73"), fill="tozeroy", fillcolor="rgba(0,158,115,0.12)"))
            fig.add_vline(x=res["Duração crítica (min)"], line_dash="dot", line_color="#5A6270")
            x_max = min(1440.0, max(4 * res["Duração crítica (min)"], 120.0))
            visivel = curva[curva["Duração (min)"] <= x_max]
            fig.update_xaxes(range=[0, x_max])
            fig.update_yaxes(range=[0, 1.1 * visivel[["Volume afluente (m³)", "Volume efluente (m³)"]].max().max()])
            fig.update_layout(template="plotly_white", height=440, xaxis_title="Duração (min)", yaxis_title="Volume (m³)",
                              margin=dict(t=10, b=10, l=10, r=10), legend=dict(orientation="h", y=1.1, x=0),
                              paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.markdown("**Curva envelope** — o volume do reservatório é a maior distância entre as curvas")
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
            botoes_exportar(curva.round(2), "curva_envelope")
            mostrar_memoria([
                "Método da curva envelope (Silveira e Goldenfum, 2007): V(t) = [C·i(TR, t)·A/360 − Qs]·60·t",
                f"C = {num(C_d)}; A = {num(A_d)} ha; TR = {tr_d} anos; Qs = {num(Qs, 3)} m³/s",
                f"Duração crítica t* = {num(res['Duração crítica (min)'], 0)} min, com i = "
                f"{num(res['Intensidade na duração crítica (mm/h)'], 1)} mm/h",
                f"V = [{num(C_d)} × {num(res['Intensidade na duração crítica (mm/h)'], 1)} × {num(A_d)} / 360 − {num(Qs, 3)}] × 60 × "
                f"{num(res['Duração crítica (min)'], 0)} = {num(res['Volume de detenção (m³)'], 0)} m³",
            ], "Reservatório de detenção")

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
        padroes = {"TR": "2; 5; 10; 25; 50; 100", "C": "0,3; 0,5; 0,7; 0,9", "n": "0,011; 0,013; 0,015; 0,017",
                   "S": "0,002; 0,005; 0,01; 0,02"}
        param = st.segmented_control("Parâmetro a variar", list(PARAMETROS.keys()), default="TR",
                                     format_func=lambda p: PARAMETROS[p], key="cen_param") or "TR"
        c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
        valores_txt = c1.text_input("Valores (separados por ponto e vírgula)", value=padroes[param], key=f"cen_vals_{param}")
        if c2.button("Comparar Cenários", type="primary", use_container_width=True):
            try:
                partes = valores_txt.split(";") if ";" in valores_txt else valores_txt.split(" ")
                valores = [float(v.strip().replace(",", ".")) for v in partes if v.strip()]
                base = {"TR": tr_c, "C": C_c, "A_ha": A_c, "n": n_c, "S": S_c}
                st.session_state["cenarios"] = (param, tabela_cenarios(eq, tc_c, base, param, valores))
            except ValueError:
                st.error("Valores inválidos: use números separados por ponto e vírgula (ex.: 0,5; 0,7).")
        if st.session_state.get("cenarios") and st.session_state["cenarios"][0] == param:
            tab = st.session_state["cenarios"][1]
            col_x = PARAMETROS[param]
            st.dataframe(tabela_br(tab, 3), use_container_width=True, hide_index=True)
            fig_c = go.Figure(go.Scatter(x=tab[col_x], y=tab["Q (m³/s)"], mode="lines+markers+text",
                                         text=tab["DN adotado"], textposition="top center", line=dict(color="#1F6FB2")))
            fig_c.update_layout(xaxis_title=col_x, yaxis_title="Vazão de projeto (m³/s)", template="plotly_white",
                                margin=dict(t=10, b=10, l=10, r=10), height=380,
                                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.markdown("**Vazão de projeto e DN adotado em cada cenário**")
            st.plotly_chart(fig_c, use_container_width=True, config={'displayModeBar': False})
            botoes_exportar(tab.round(4), f"cenarios_{param}")

# --- ABA: SOBRE ---
elif pagina_selecionada == "Sobre":
    st.markdown("## <i class='fas fa-circle-info'></i> Sobre o PLUVIAH", unsafe_allow_html=True)
    st.markdown(f"**PLUVIAH — Plataforma de Análise Pluviométrica e Hidráulica**, versão {VERSAO}")
    st.markdown(
        "Software livre, escrito em Python, para o estudo de hidrologia e drenagem urbana: análise de séries de "
        "chuva, curvas IDF, equação de chuvas intensas, tempo de concentração, vazão de projeto e dimensionamento "
        "hidráulico, com explicação e memória de cálculo em cada etapa. É resultado de pesquisa sobre ferramentas "
        "computacionais para o ensino e a prática da engenharia, voltado a estudantes, professores e profissionais "
        "que desejam aprender ou revisar esses cálculos."
    )
    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### Autores")
        st.markdown(
            "- **Alexandro Gularte Schäfer** — Universidade Federal do Pampa (UNIPAMPA), Campus Bagé · "
            "[ORCID](https://orcid.org/0000-0001-8700-0860)\n"
            "- **Heduardo Witkoski Barcelos da Rocha** — Universidade Federal do Pampa (UNIPAMPA), Campus Bagé · "
            "[ORCID](https://orcid.org/0009-0009-6776-2652)"
        )
        st.markdown("##### Registro")
        st.markdown(
            "Programa de computador registrado no INPI sob o número **BR512026004361-1** "
            "(titular: Fundação Universidade Federal do Pampa; certificado expedido em 16/06/2026)."
        )
        st.markdown("##### Versão online")
        st.markdown("[https://pluviah.streamlit.app](https://pluviah.streamlit.app), sem instalação.")
        st.markdown("##### Código-fonte e licença")
        st.markdown(
            "Código aberto sob a licença MIT: [github.com/Alexandrogschafer/PLUVIAH]"
            "(https://github.com/Alexandrogschafer/PLUVIAH). O manual dos métodos e o histórico de versões estão no "
            "repositório (`docs/manual.md` e `CHANGELOG.md`)."
        )
    with c2:
        st.markdown("##### Como citar")
        st.code(
            "SCHÄFER, A. G.; ROCHA, H. W. B. PLUVIAH: Plataforma de Análise Pluviométrica e Hidráulica. "
            f"Versão {VERSAO}. Bagé: UNIPAMPA, 2026. Disponível em: https://github.com/Alexandrogschafer/PLUVIAH. "
            "Versão online: https://pluviah.streamlit.app.",
            language="text", wrap_lines=True)
        st.caption("A versão 1.0.0 está arquivada no Zenodo (DOI 10.5281/zenodo.21195629). Os metadados completos "
                   "estão no arquivo CITATION.cff do repositório.")
        st.markdown("##### Contato, sugestões e erros")
        st.markdown(
            "E-mail: [alexandro.schafer@unipampa.edu.br](mailto:alexandro.schafer@unipampa.edu.br)\n\n"
            "Problemas e sugestões de melhoria também podem ser registrados como *issue* em "
            "[github.com/Alexandrogschafer/PLUVIAH/issues](https://github.com/Alexandrogschafer/PLUVIAH/issues)."
        )
        st.markdown("##### Construído com")
        st.caption("Python, Streamlit, NumPy, SciPy, pandas, Plotly, Matplotlib e fpdf2. Série de exemplo: INMET, "
                   "estação automática A827 (Bagé-RS).")
    st.divider()
    st.warning(
        "**Aviso.** O PLUVIAH é uma ferramenta de apoio ao estudo e ao pré-dimensionamento. Os resultados dependem "
        "dos dados e dos métodos escolhidos pelo usuário e devem ser verificados por profissional habilitado antes "
        "de serem usados em projeto. Normas técnicas e regulamentos municipais prevalecem sobre os valores usuais "
        "apresentados no software."
    )

# --- ABA: NORMAS E REFERÊNCIAS ---
elif pagina_selecionada == "Normas e Referências" and subpagina_normas == "Tabelas de referência":
    st.markdown("## <i class='fas fa-table'></i> Tabelas de Referência", unsafe_allow_html=True)
    st.caption(
        "Valores de uso diário em projetos de drenagem, com a fonte de cada tabela. São os mesmos que o PLUVIAH "
        "oferece nas abas de cálculo. Regulamentos do seu município prevalecem sobre os valores usuais da literatura."
    )
    tabs = st.tabs(["Período de retorno", "Coeficiente C", "Número de curva (CN)", "Manning (n)", "Velocidades",
                    "Critérios de rede"])
    with tabs[0]:
        st.dataframe(TR_RECOMENDADO, hide_index=True, use_container_width=True)
    with tabs[1]:
        st.markdown("**SUDERHSA (2002), Manual de Drenagem Urbana da RMC, Tabela 4.1**")
        st.dataframe(pd.DataFrame(C_SUDERHSA, columns=["Superfície", "C recomendado", "C mínimo", "C máximo"]),
                     hide_index=True, use_container_width=True)
        st.markdown("**Faixas usuais (reproduzidas no TxDOT Hydraulic Design Manual, Tabela 4-10)**")
        st.dataframe(pd.DataFrame(C_REFERENCIA, columns=["Superfície", "C mínimo", "C máximo"]),
                     hide_index=True, use_container_width=True)
    with tabs[2]:
        st.markdown("**SUDERHSA (2002), Tabela 4.3** — bacias urbanas e suburbanas, condição de umidade média")
        st.dataframe(CN_SUDERHSA, hide_index=True, use_container_width=True)
        st.caption(" · ".join(GRUPOS_SOLO.values()))
    with tabs[3]:
        st.dataframe(N_MANNING_REF, hide_index=True, use_container_width=True)
    with tabs[4]:
        st.markdown(f"**Galerias de concreto:** mínima {V_MIN_GALERIA:.2f} m/s (autolimpeza) e máxima "
                    f"{V_MAX_GALERIA:.1f} m/s (SUDERHSA, 2002); bueiros de concreto: máxima 4,5 m/s (DNIT, 2006).")
        st.markdown("**Canais e valas — velocidade máxima admissível (DNIT, 2006, IPR-724, Tabela 31)**")
        st.dataframe(pd.DataFrame([(k, f"{a:.2f}" if a == b else f"{a:.2f} a {b:.2f}") for k, (a, b) in V_MAX_REVESTIMENTO.items()],
                                  columns=["Revestimento", "Velocidade máxima (m/s)"]), hide_index=True, use_container_width=True)
    with tabs[5]:
        st.dataframe(CRITERIOS_REDE, hide_index=True, use_container_width=True)

elif pagina_selecionada == "Normas e Referências":
    st.markdown("## <i class='fas fa-book'></i> Normas e Legislação", unsafe_allow_html=True)
    st.caption(
        "Leis, normas técnicas, especificações e manuais mais usados em drenagem urbana. A situação das normas foi "
        "conferida em dezembro de 2026; antes de usar em projeto, confirme a edição vigente no catálogo da ABNT "
        "e os regulamentos do seu município."
    )
    grupos = [("Legislação federal", "Legislação"), ("Norma ABNT", "Normas ABNT"), ("Especificação DNIT", "Especificações DNIT"),
              ("Manual técnico", "Manuais técnicos"), ("Norma internacional", "Normas internacionais"),
              ("Guia internacional", "Guias internacionais")]
    tabs = st.tabs([f"{rotulo} ({(NORMAS['Tipo'] == tipo).sum()})" for tipo, rotulo in grupos])
    for aba_n, (tipo, _) in zip(tabs, grupos):
        with aba_n:
            st.dataframe(NORMAS[NORMAS["Tipo"] == tipo].drop(columns="Tipo"), hide_index=True, use_container_width=True,
                         column_config={"Documento": st.column_config.TextColumn(width="small"),
                                        "Título ou objeto": st.column_config.TextColumn(width="large"),
                                        "Uso em drenagem": st.column_config.TextColumn(width="large")})
    botoes_exportar(NORMAS, "normas_e_legislacao")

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
            "scs": ({k: v for k, v in st.session_state["scs"]["res"].items() if k != "chuva_efetiva"}
                    | {"CN": st.session_state["scs"]["params"][0], "A_km2": st.session_state["scs"]["params"][1]}
                    if st.session_state.get("scs") else None),
            "detencao": (st.session_state["detencao"]["res"] | {"Qs": st.session_state["detencao"]["params"][3]}
                         if st.session_state.get("detencao") else None),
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
