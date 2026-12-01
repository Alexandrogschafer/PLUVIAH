# config.py

# Constantes Físicas e de Engenharia
G = 9.81      # Aceleração da gravidade (m/s²)
RHO = 1000.0  # Densidade da água (kg/m³)

# Testes de aderência (K-S e Anderson-Darling) por Monte Carlo, com os parâmetros
# reestimados em cada amostra simulada (scipy.stats.goodness_of_fit)
N_MC_ADERENCIA = 199     # número de amostras simuladas; o p-valor tem resolução de 1/(N+1) = 0,005
SEMENTE_ADERENCIA = 42   # semente fixa, para resultados reprodutíveis

# Seleção de anos para o ajuste das curvas IDF
COBERTURA_MINIMA_ANO = 90.0  # % mínimo de registros (horas) com dado para o ano entrar no ajuste; ajustável no painel
N_MIN_GEV = 30               # abaixo deste número de anos o painel avisa que a forma (ξ) da GEV é instável

# Faixas de aplicabilidade dos métodos de tempo de concentração (mínimo, máximo)
# Kirpich: características das bacias de origem segundo Silveira (2005), RBRH v.10, n.1,
#   p.5-23 (Tabela 7 e texto): bacias de Ramser de 0,5 a 45 ha, declividade de 3 a 10%,
#   talvegue < 1,2 km (sem limite inferior de comprimento na fonte).
# Giandotti: bacias de 170 a 70.000 km², segundo Grimaldi et al. (2010); Silveira (2005)
#   não informa a faixa de origem dessa fórmula.
KIRPICH_FAIXA_AREA_KM2 = (0.005, 0.45)
KIRPICH_FAIXA_DECLIVIDADE_M_M = (0.03, 0.10)
KIRPICH_FAIXA_COMPRIMENTO_KM = (0.0, 1.2)
GIANDOTTI_FAIXA_AREA_KM2 = (170.0, 70000.0)

# Diâmetros nominais comerciais de tubos de concreto para águas pluviais (mm)
# ABNT NBR 8890:2020 — conferir a lista no texto da norma
DIAMETROS_COMERCIAIS_CONCRETO_MM = [300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1500, 1750, 2000]

# Mapeamento de materiais para coeficiente de Manning (n)
MATERIAIS_MANNING = {
    "Canal de concreto acabado": 0.013,
    "Concreto rústico": 0.017,
    "PVC liso (calha aberta)": 0.009,
    "Terra alisada": 0.022,
    "Terra média": 0.025,
    "Terra irregular": 0.030,
    "Rochoso/encosto natural": 0.035,
    "Vegetação leve": 0.040,
    "Vegetação densa": 0.070,
    "Outro (personalizado)": 0.015,
}
