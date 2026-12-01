# relatorio.py

from fpdf import FPDF
import streamlit as st
import matplotlib
matplotlib.use("Agg")  # sem interface grafica: so gera arquivos
import matplotlib.pyplot as plt
from idf import aviso_gev_serie_curta
from memoria import para_pdf


def salvar_grafico_idf(df_idf, duracao, caminho):
    """Salva em PNG o grafico das alturas de chuva por periodo de retorno usado no relatorio PDF.

    Usa Matplotlib (e nao a exportacao de imagem do Plotly), para nao depender do Kaleido
    nem de um navegador instalado no sistema.
    """
    series = [
        (f"Gumbel_{duracao}h (mm)", "Gumbel", "#D55E00", "o"),
        (f"LP3_{duracao}h (mm)", "Log-Pearson III", "#0072B2", "s"),
        (f"GEV_{duracao}h (mm)", "GEV", "#009E73", "^"),
    ]
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    for coluna, rotulo, cor, marcador in series:
        if coluna in df_idf.columns:
            ax.plot(df_idf["TR (anos)"], df_idf[coluna], marker=marcador, color=cor, label=rotulo, linewidth=1.6)
    ax.set_xscale("log")
    ax.set_xticks(list(df_idf["TR (anos)"]))
    ax.set_xticklabels([str(int(t)) for t in df_idf["TR (anos)"]])
    ax.set_xlabel("Período de Retorno (anos)")
    ax.set_ylabel("Precipitação (mm)")
    ax.set_title(f"Precipitação estimada vs. período de retorno (duração: {duracao} h)")
    ax.grid(True, which="both", color="#DDDDDD", linewidth=0.6)
    ax.legend(loc="upper left", frameon=False)
    fig.tight_layout()
    fig.savefig(caminho)
    plt.close(fig)
    return caminho

class PDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, 'Relatório de Análise Pluviométrica e Hidráulica - PLUVIAH', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Página {self.page_no()}', 0, 0, 'C')

    def chapter_title(self, title):
        self.set_font('Arial', 'B', 14)
        self.cell(0, 10, title, 0, 1, 'L')
        self.ln(4)

    def chapter_body(self, content):
        self.set_font('Arial', '', 11)
        self.multi_cell(0, 6, content)
        self.ln()

    def create_table(self, df, title):
        self.set_font("Arial", 'B', 12)
        self.cell(0, 10, title, ln=True)
        self.set_font("Arial", '', 10)
        
        col_widths = [25] + [165 // (len(df.columns) -1)] * (len(df.columns)-1)
        headers = df.columns
        
        # Reduz a fonte do cabecalho ate o titulo mais largo caber na sua coluna
        tamanho_cabecalho = 10
        while tamanho_cabecalho > 5 and any(
            self.get_string_width(str(h)) > col_widths[i] - 2 for i, h in enumerate(headers)
        ):
            tamanho_cabecalho -= 0.5
            self.set_font("Arial", '', tamanho_cabecalho)

        self.set_fill_color(220, 220, 220)
        for i, header in enumerate(headers):
            self.cell(col_widths[i], 8, str(header), 1, 0, 'C', 1)
        self.ln()
        self.set_font("Arial", '', 10)

        for _, row in df.iterrows():
            for i, item in enumerate(row):
                text = f"{item:.2f}" if isinstance(item, float) else str(item)
                self.cell(col_widths[i], 8, text, 1, 0, 'C')
            self.ln()
        self.ln(10)


def _construir_pdf(dados_relatorio):
    pdf = PDF()
    pdf.add_page()
    
    # --- Secao 1: Curvas IDF ---
    if 'idf' in dados_relatorio:
        dados_idf = dados_relatorio['idf']
        pdf.chapter_title(f"Curvas IDF (Duração: {dados_idf['duracao']} horas)")
        
        if dados_idf.get('fig_path'):
            pdf.image(dados_idf['fig_path'], x=10, y=None, w=190)
            pdf.ln(5)
            
        selecao = dados_idf.get('selecao_anos')
        if selecao:
            usados, excluidos = selecao.get('anos_usados', []), selecao.get('anos_excluidos', [])
            texto_selecao = f"Série de máximas anuais: {len(usados)} anos"
            if usados:
                texto_selecao += f" ({min(usados)}-{max(usados)})"
            texto_selecao += f"; cobertura mínima exigida: {selecao.get('cobertura_minima', 0):.0f}% de horas com dado."
            if excluidos:
                texto_selecao += "\nAnos excluídos por cobertura insuficiente: " + ", ".join(str(a) for a in excluidos) + "."
            if selecao.get('fator_intervalo', 1.0) != 1.0:
                texto_selecao += (f"\nMáximas multiplicadas pelo fator de intervalo fixo {selecao['fator_intervalo']:.3f} "
                                  "(Weiss, 1964).")
            pdf.chapter_body(texto_selecao)

        if dados_idf.get('df_idf') is not None:
            pdf.create_table(dados_idf['df_idf'], "Tabela de Precipitações e Intensidades")

        if dados_idf.get('params_gumbel'):
            params = dados_idf['params_gumbel']
            texto_gumbel = (
                f"Distribuição Gumbel:\n"
                f"  - Parâmetro de Posição (mu): {params.get('mu', 0):.2f} mm\n"
                f"  - Parâmetro de Escala (beta): {params.get('beta', 0):.2f} mm\n"
                f"  - Teste K-S (p-valor): {params.get('ks_p', 0):.4f} "
                f"({'Aceito' if params.get('ks_p', 0) > 0.05 else 'Rejeitado'} a 5% de significância)\n"
                f"  - Teste Anderson-Darling (p-valor): {params.get('ad_p', 0):.4f} "
                f"({'Aceito' if params.get('ad_p', 0) > 0.05 else 'Rejeitado'} a 5% de significância)"
            )
            pdf.chapter_body(texto_gumbel)

        if dados_idf.get('params_lp3'):
            params = dados_idf['params_lp3']
            texto_lp3 = (
                f"Distribuição Log-Pearson III:\n"
                f"  - Média (log10): {params.get('mean_log', 0):.3f}\n"
                f"  - Desvio Padrão (log10): {params.get('std_log', 0):.3f}\n"
                f"  - Coef. de Assimetria (log10): {params.get('skew', 0):.3f}\n"
                f"  - Teste K-S (p-valor): {params.get('ks_p', 0):.4f} "
                f"({'Aceito' if params.get('ks_p', 0) > 0.05 else 'Rejeitado'} a 5% de significância)\n"
                f"  - Teste Anderson-Darling (p-valor): {params.get('ad_p', 0):.4f} "
                f"({'Aceito' if params.get('ad_p', 0) > 0.05 else 'Rejeitado'} a 5% de significância)"
            )
            pdf.chapter_body(texto_lp3)

        if dados_idf.get('params_gev'):
            params = dados_idf['params_gev']
            texto_gev = (
                f"Distribuição GEV (Generalizada de Valores Extremos):\n"
                f"  - Parâmetro de Posição (mu): {params.get('loc', 0):.2f} mm\n"
                f"  - Parâmetro de Escala (sigma): {params.get('scale', 0):.2f} mm\n"
                f"  - Parâmetro de Forma (xi): {params.get('xi', 0):.3f}\n"
                f"  - Teste K-S (p-valor): {params.get('ks_p', 0):.4f} "
                f"({'Aceito' if params.get('ks_p', 0) > 0.05 else 'Rejeitado'} a 5% de significância)\n"
                f"  - Teste Anderson-Darling (p-valor): {params.get('ad_p', 0):.4f} "
                f"({'Aceito' if params.get('ad_p', 0) > 0.05 else 'Rejeitado'} a 5% de significância)"
            )
            pdf.chapter_body(texto_gev)
            if selecao:
                aviso = aviso_gev_serie_curta(len(selecao.get('anos_usados', [])), params, simbolo_xi="xi")
                if aviso:
                    pdf.chapter_body(para_pdf("Aviso: " + aviso))
        pdf.add_page()

    # --- Equacao de chuvas intensas ---
    eq = dados_relatorio.get('equacao')
    if eq:
        pdf.chapter_title("Equação de Chuvas Intensas")
        texto_eq = (
            f"i = K . TR^a / (t + b)^c   (i em mm/h, TR em anos, t em minutos)\n"
            f"  - K = {eq['K']:.3f};  a = {eq['a']:.4f};  b = {eq['b']:.3f} min;  c = {eq['c']:.4f}\n"
            f"  - Origem: {eq.get('origem', '')}\n"
            f"  - Validade: durações de {eq['t_min']:g} a {eq['t_max']:g} min"
        )
        if eq.get('tr_min'):
            texto_eq += f" e TR de {eq['tr_min']:g} a {eq['tr_max']:g} anos"
        if eq.get('R2') is not None:
            texto_eq += (f"\n  - R² (em ln i): {eq['R2']:.4f}; maior desvio em relação às curvas IDF: "
                         f"{eq['erro_rel_max'] * 100:.1f}%")
        pdf.chapter_body(para_pdf(texto_eq))

    # --- Secao 2: Parametros de Projeto ---
    pdf.chapter_title("Parâmetros de Projeto")
    texto_params = ""
    if 'chuva_projeto' in dados_relatorio and dados_relatorio['chuva_projeto'].get('intensidade') is not None:
        dados = dados_relatorio['chuva_projeto']
        texto_params += (
            f"Chuva de Projeto:\n"
            f"  - Intensidade (i): {dados['intensidade']:.2f} mm/h\n"
            f"  - Chuva Total (P): {dados['chuva_total']:.2f} mm\n"
        )
        if dados.get('tr') is not None:
            texto_params += f"  - Período de retorno: {dados['tr']} anos; duração: {dados['duracao_min']:.1f} min\n"
        texto_params += "\n"
    if 'tc' in dados_relatorio and dados_relatorio['tc'].get('tc_min') is not None:
        dados = dados_relatorio['tc']
        metodo = f" ({dados['metodo']})" if dados.get('metodo') else ""
        texto_params += f"Tempo de Concentração (Tc){metodo}: {dados['tc_min']:.2f} minutos\n\n"
    if 'vazao' in dados_relatorio and dados_relatorio['vazao'].get('q_projeto') is not None:
        dados = dados_relatorio['vazao']
        texto_params += (
            f"Vazão de Projeto (Método Racional):\n"
            f"  - Coeficiente (C): {dados.get('C', 0):.2f}\n"
            f"  - Área (A): {dados.get('A', 0):.2f} ha\n"
            f"  - Vazão de Projeto (Q): {dados['q_projeto']:.3f} m³/s\n"
        )
    pdf.chapter_body(texto_params or "Nenhum parâmetro de projeto foi calculado.")

    # --- Secao 3: Dimensionamento Hidraulico ---
    pdf.chapter_title("Dimensionamento Hidráulico")
    texto_hidraulico = ""
    
    
    if 'conduto' in dados_relatorio and dados_relatorio['conduto'].get('diametro') is not None:
        dados = dados_relatorio['conduto']
        texto_hidraulico += (
            f"Conduto Circular:\n"
        )
        if dados.get('diametro_teorico') is not None:
            texto_hidraulico += f"  - Diâmetro Teórico Mínimo (cálculo contínuo): {dados['diametro_teorico'] * 1000:.0f} mm\n"
        if dados.get('dn_mm') is not None:
            texto_hidraulico += f"  - Diâmetro Comercial Adotado: DN {dados['dn_mm']} (ABNT NBR 8890)\n"
        else:
            texto_hidraulico += f"  - Diâmetro Recomendado: {dados['diametro']:.3f} m\n"
        texto_hidraulico += (
            f"  - Vazão de Capacidade (seção cheia): {dados['vazao_calc']:.3f} m³/s\n"
            f"  - Velocidade na Vazão de Projeto: {dados['velocidade']:.3f} m/s\n"
        )
        if dados.get('razao_yD') is not None:
            texto_hidraulico += (
                f"  - Razão de Enchimento na Vazão de Projeto (y/D): {dados['razao_yD']:.2f} "
                f"({'dentro' if dados.get('dentro_criterio') else 'acima'} do critério de projeto)\n"
            )
        texto_hidraulico += "\n"
        
    
    if 'canal' in dados_relatorio and dados_relatorio['canal'].get('yn') is not None:
        dados = dados_relatorio['canal']
        texto_hidraulico += (
            f"Canal Aberto ({dados.get('tipo', 'N/A')}):\n"
            f"  - Profundidade Normal (yn): {dados['yn']:.3f} m\n"
            f"  - Profundidade Crítica (yc): {dados['yc']:.3f} m\n"
            f"  - Regime: {dados.get('regime', 'N/A')}\n"
        )
    
    pdf.chapter_body(texto_hidraulico or "Nenhum dimensionamento hidráulico foi realizado.")

    # --- Hidrograma SCS e detencao ---
    scs = dados_relatorio.get('scs')
    det = dados_relatorio.get('detencao')
    if scs or det:
        pdf.chapter_title("Hidrograma e Detenção")
        texto = ""
        if scs:
            texto += (
                f"Hidrograma de projeto (SCS: CN e hidrograma unitário triangular):\n"
                f"  - CN = {scs['CN']:g}; área = {scs['A_km2']:.3f} km²\n"
                f"  - Chuva total: {scs['P total (mm)']:.1f} mm; chuva efetiva: {scs['Chuva efetiva (mm)']:.1f} mm\n"
                f"  - Vazão de pico: {scs['Vazão de pico (m³/s)']:.3f} m³/s aos {scs['Tempo do pico (min)']:.0f} min\n"
                f"  - Volume escoado: {scs['Volume escoado (m³)']:.0f} m³\n\n"
            )
        if det:
            texto += (
                f"Reservatório de detenção (curva envelope):\n"
                f"  - Vazão de saída: {det['Qs']:.3f} m³/s\n"
                f"  - Volume: {det['Volume de detenção (m³)']:.0f} m³; duração crítica: {det['Duração crítica (min)']:.0f} min\n"
            )
        pdf.chapter_body(para_pdf(texto))

    # --- Hietograma de projeto ---
    hiet = dados_relatorio.get('hietograma')
    if hiet is not None and len(hiet):
        pdf.add_page()
        pdf.chapter_title("Hietograma de Projeto (Blocos Alternados)")
        pdf.create_table(hiet.round(2), f"Altura total: {hiet['Altura (mm)'].sum():.1f} mm")

    # --- Memoria de calculo ---
    memoria = dados_relatorio.get('memoria') or {}
    if memoria:
        pdf.add_page()
        pdf.chapter_title("Memória de Cálculo")
        for etapa, linhas in memoria.items():
            pdf.set_font('Arial', 'B', 11)
            pdf.multi_cell(0, 7, para_pdf(etapa), new_x="LMARGIN", new_y="NEXT")
            pdf.chapter_body(para_pdf("\n".join(linhas)))

    return pdf

@st.cache_data
def gerar_pdf_bytes(dados_relatorio):
    pdf = _construir_pdf(dados_relatorio)
    return bytes(pdf.output(dest='S'))
