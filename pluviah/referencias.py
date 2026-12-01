# referencias.py
"""
Tabelas de uso corrente em projetos de drenagem e lista de normas e manuais de referência.

Cada tabela traz a fonte de onde os valores foram transcritos. Siglas das fontes:
- SUDERHSA (2002): Manual de Drenagem Urbana — Região Metropolitana de Curitiba-PR, versão 1.0,
  SUDERHSA/CH2M Hill/IPH-UFRGS, dez. 2002.
- DAEE/CETESB (1980): Drenagem urbana: manual de projeto (citado nas tabelas da SUDERHSA, 2002).
- DNIT (2006): Manual de Drenagem de Rodovias, 2. ed., Publicação IPR-724.
- DNIT (2005): Manual de Hidrologia Básica para Estruturas de Drenagem, 2. ed., Publicação IPR-715.
- FHWA (2009): Urban Drainage Design Manual, HEC-22, 3. ed., FHWA-NHI-10-009.
"""
import pandas as pd

# -----------------------------------------------------------------------------
# Período de retorno
# -----------------------------------------------------------------------------
TR_RECOMENDADO = pd.DataFrame([
    ("Microdrenagem — residencial", "2 a 5", "2", "SUDERHSA (2002), Tab. 3.1"),
    ("Microdrenagem — comercial", "2 a 5", "2", "SUDERHSA (2002), Tab. 3.1"),
    ("Áreas de prédios públicos", "2 a 5", "2", "SUDERHSA (2002), Tab. 3.1"),
    ("Áreas comerciais e avenidas", "2 a 10", "2", "SUDERHSA (2002), Tab. 3.1"),
    ("Aeroporto", "5 a 10", "5", "SUDERHSA (2002), Tab. 3.1"),
    ("Macrodrenagem", "10 a 50", "10", "SUDERHSA (2002), Tab. 3.1"),
    ("Zoneamento de áreas ribeirinhas", "5 a 100", "50", "SUDERHSA (2002), Tab. 3.1"),
    ("Macrodrenagem — verificação da linha piezométrica (não pode passar as tampas dos PVs)",
     "mínimo 25", "25", "Ministério das Cidades, Manual da Ação 00TK (PPA 2024–2027), item 9.1.1.3"),
    ("Bueiros rodoviários", "10 a 20", "10 (verificar remanso com 20 ou 25)", "DNIT (2005), IPR-715, p. 19–20"),
    ("Pontes", "50 a 100", "—", "DNIT (2005), IPR-715, p. 19"),
], columns=["Obra ou ocupação", "Faixa (anos)", "Valor usual (anos)", "Fonte"])

# -----------------------------------------------------------------------------
# Coeficiente de escoamento C (SUDERHSA, 2002, Tabela 4.1)
# -----------------------------------------------------------------------------
C_SUDERHSA = [
    ("Concreto, asfalto e telhado", 0.95, 0.90, 0.95),
    ("Paralelepípedo", 0.70, 0.58, 0.81),
    ("Blocos intertravados (blockets)", 0.78, 0.70, 0.89),
    ("Concreto e asfalto porosos", 0.03, 0.02, 0.05),
    ("Solo compactado", 0.66, 0.59, 0.79),
    ("Matas, parques e campos de esporte", 0.10, 0.05, 0.20),
    ("Grama, solo arenoso", 0.10, 0.08, 0.18),
    ("Grama, solo argiloso", 0.20, 0.15, 0.30),
]

# -----------------------------------------------------------------------------
# Número de curva CN (SUDERHSA, 2002, Tabela 4.3; grupos hidrológicos de solo A a D)
# -----------------------------------------------------------------------------
CN_SUDERHSA = pd.DataFrame([
    ("Zonas cultivadas — sem conservação do solo", 72, 81, 88, 91),
    ("Zonas cultivadas — com conservação do solo", 62, 71, 78, 81),
    ("Pastagens ou terrenos baldios — más condições", 68, 79, 86, 89),
    ("Pastagens ou terrenos baldios — boas condições", 39, 61, 74, 80),
    ("Prado em boas condições", 30, 58, 71, 78),
    ("Bosques — cobertura ruim", 45, 66, 77, 83),
    ("Bosques — cobertura boa", 25, 55, 70, 77),
    ("Espaços abertos, relvados (> 75% com relva)", 39, 61, 74, 80),
    ("Espaços abertos, relvados (50 a 75% com relva)", 49, 69, 79, 84),
    ("Zonas comerciais e de escritórios", 89, 92, 94, 95),
    ("Zonas industriais", 81, 88, 91, 93),
    ("Residencial, lote < 500 m² (65% impermeável)", 77, 85, 90, 92),
    ("Residencial, lote de 1.000 m² (38% impermeável)", 61, 75, 83, 87),
    ("Residencial, lote de 1.300 m² (30% impermeável)", 57, 72, 81, 86),
    ("Residencial, lote de 2.000 m² (25% impermeável)", 54, 70, 80, 85),
    ("Residencial, lote de 4.000 m² (20% impermeável)", 51, 68, 79, 84),
    ("Estacionamentos, telhados, viadutos", 98, 98, 98, 98),
    ("Arruamentos asfaltados com drenagem pluvial", 98, 98, 98, 98),
    ("Arruamentos em paralelepípedo", 76, 85, 89, 91),
    ("Arruamentos em terra", 72, 82, 87, 89),
], columns=["Uso do solo", "A", "B", "C", "D"])

GRUPOS_SOLO = {
    "A": "A — solos arenosos profundos, alta infiltração",
    "B": "B — solos menos profundos ou menos permeáveis que A",
    "C": "C — solos argilosos, infiltração baixa",
    "D": "D — solos rasos ou muito argilosos, infiltração muito baixa",
}

# -----------------------------------------------------------------------------
# Coeficiente de Manning
# -----------------------------------------------------------------------------
N_MANNING_REF = pd.DataFrame([
    ("Galeria de concreto pré-moldado, bom acabamento", "0,011 a 0,014", "SUDERHSA (2002), Tab. 6.2"),
    ("Galeria moldada no local, fôrma metálica simples", "0,012 a 0,014", "SUDERHSA (2002), Tab. 6.2"),
    ("Galeria moldada no local, fôrma de madeira", "0,015 a 0,020", "SUDERHSA (2002), Tab. 6.2"),
    ("Tubos e células de concreto (projeto rodoviário)", "0,015", "DNIT (2006), Tab. 26"),
    ("Sarjeta — asfalto liso", "0,013", "SUDERHSA (2002), Tab. 6.2"),
    ("Sarjeta — asfalto rugoso", "0,016", "SUDERHSA (2002), Tab. 6.2"),
    ("Sarjeta — concreto liso com pavimento asfáltico", "0,014", "SUDERHSA (2002), Tab. 6.2"),
    ("Sarjeta — concreto rugoso com pavimento asfáltico", "0,015", "SUDERHSA (2002), Tab. 6.2"),
    ("Sarjeta — pavimento de concreto", "0,014 a 0,016", "SUDERHSA (2002), Tab. 6.2"),
    ("Sarjeta — pedra", "0,016", "SUDERHSA (2002), Tab. 6.2"),
    ("Vias públicas (sarjeta e pista)", "0,017", "SUDERHSA (2002), seção 6.4.1"),
    ("Metálico corrugado 68 × 13 mm", "0,019", "DNIT (2006), Tab. 27"),
    ("Metálico corrugado 76 × 25 mm", "0,021", "DNIT (2006), Tab. 27"),
    ("Metálico corrugado 152 × 51 mm", "0,024", "DNIT (2006), Tab. 27"),
], columns=["Material ou superfície", "n", "Fonte"])

# -----------------------------------------------------------------------------
# Velocidades
# -----------------------------------------------------------------------------
# Galerias de concreto (SUDERHSA, 2002, seção 6.2.2): mínima 0,75 m/s, máxima 5,0 m/s
# (até 7 m/s em terrenos muito íngremes, verificando os poços de queda).
V_MIN_GALERIA = 0.75
V_MAX_GALERIA = 5.0

# Velocidades máximas admissíveis em canais e valas (DNIT, 2006, IPR-724, Tabela 31), m/s
V_MAX_REVESTIMENTO = {
    "Grama comum firmemente implantada": (1.50, 1.80),
    "Tufos de grama com solo exposto": (0.60, 1.20),
    "Argila": (0.80, 1.30),
    "Argila coloidal": (1.30, 1.80),
    "Lodo": (0.35, 0.85),
    "Areia fina": (0.30, 0.40),
    "Areia média": (0.35, 0.45),
    "Cascalho fino": (0.50, 0.80),
    "Silte": (0.70, 1.20),
    "Alvenaria de tijolos": (2.50, 2.50),
    "Concreto de cimento Portland": (4.50, 4.50),
    "Aglomerados consistentes": (2.00, 2.00),
    "Revestimento betuminoso": (3.00, 4.00),
}

# -----------------------------------------------------------------------------
# Critérios de rede de microdrenagem (SUDERHSA, 2002, cap. 6)
# -----------------------------------------------------------------------------
CRITERIOS_REDE = pd.DataFrame([
    ("Diâmetro mínimo de galerias", "0,40 m", "SUDERHSA (2002), seção 6.2.1"),
    ("Velocidade mínima (concreto)", "0,75 m/s", "SUDERHSA (2002), seção 6.2.2"),
    ("Velocidade máxima (concreto)", "5,0 m/s (até 7 m/s em terreno muito íngreme)", "SUDERHSA (2002), seção 6.2.2"),
    ("Velocidade máxima em tubos de concreto (bueiros)", "4,5 m/s", "DNIT (2006), p. 44"),
    ("Recobrimento mínimo sem proteção estrutural", "1,00 m", "SUDERHSA (2002), seção 6.2.1"),
    ("Espaçamento máximo de PVs — DN 300", "120 m", "DAEE/CETESB (1980), em SUDERHSA (2002), Tab. 6.1"),
    ("Espaçamento máximo de PVs — DN 500 a 900", "150 m", "DAEE/CETESB (1980), em SUDERHSA (2002), Tab. 6.1"),
    ("Espaçamento máximo de PVs — DN ≥ 1000", "180 m", "DAEE/CETESB (1980), em SUDERHSA (2002), Tab. 6.1"),
    ("Degrau entre geratrizes que exige poço de queda", "> 0,70 m", "SUDERHSA (2002), seção 6.2"),
    ("Espaçamento máximo de bocas de lobo sem análise da sarjeta", "60 m", "SUDERHSA (2002), seção 6.2"),
    ("Ligação de boca de lobo: declividade e diâmetro mínimos", "15%; 0,40 m", "SUDERHSA (2002), seção 6.2"),
    ("Tempo de concentração inicial (trechos de cabeceira)", "10 min, usualmente adotado", "SUDERHSA (2002), seção 6.3.2"),
], columns=["Critério", "Valor", "Fonte"])

# -----------------------------------------------------------------------------
# Sarjetas e bocas de lobo (DAEE/CETESB, 1980, reproduzidas em SUDERHSA, 2002)
# -----------------------------------------------------------------------------
# Fator de redução da capacidade teórica da sarjeta pela declividade longitudinal (Tab. 6.3)
FATOR_SARJETA = [(0.004, 0.50), (0.01, 0.80), (0.03, 0.80), (0.05, 0.50), (0.06, 0.40), (0.08, 0.27), (0.10, 0.20)]

# Fração da capacidade teórica das bocas de lobo a adotar (Tab. 6.4)
REDUCAO_BOCA_LOBO = pd.DataFrame([
    ("Ponto baixo", "De guia", 0.80),
    ("Ponto baixo", "Com grelha", 0.50),
    ("Ponto baixo", "Combinada", 0.65),
    ("Ponto intermediário", "De guia", 0.80),
    ("Ponto intermediário", "Grelha longitudinal", 0.60),
    ("Ponto intermediário", "Grelha transversal ou longitudinal com barras transversais", 0.50),
    ("Ponto intermediário", "Combinada (grelha longitudinal)", 0.66),
    ("Ponto intermediário", "Combinada (barras transversais)", 0.55),
], columns=["Localização", "Tipo", "Fração da capacidade teórica"])

# -----------------------------------------------------------------------------
# Vazão de restrição (pré-urbanização) adotada por regulamentos locais
# -----------------------------------------------------------------------------
VAZAO_RESTRICAO = {
    "Região Metropolitana de Curitiba — 27 L/(s·ha)": (27.0, "SUDERHSA (2002), cap. 3 e seção 5.9"),
    "Porto Alegre — 20,8 L/(s·ha)": (20.8, "PMPA/DEP (2005), Manual de Drenagem Urbana, v. VI; Decreto Municipal 15.371/2006"),
}

# -----------------------------------------------------------------------------
# Normas, leis e manuais
# -----------------------------------------------------------------------------
# Situação conferida em dezembro de 2026 em catálogos de normas e nos sites oficiais;
# confirme a edição vigente no catálogo da ABNT antes de usar em projeto.
NORMAS = pd.DataFrame([
    # Legislação
    ("Legislação federal", "Lei nº 11.445/2007", "Diretrizes nacionais para o saneamento básico, que inclui a drenagem e o manejo das águas pluviais urbanas",
     "Define o serviço de drenagem urbana e a obrigação dos planos municipais de saneamento"),
    ("Legislação federal", "Lei nº 14.026/2020", "Novo marco legal do saneamento básico (altera a Lei 11.445/2007)",
     "Atribui à ANA a edição de normas de referência para os serviços, incluindo drenagem"),
    ("Legislação federal", "Resolução ANA nº 245/2025 — Norma de Referência nº 12/2025",
     "Estruturação dos serviços públicos de drenagem e manejo de águas pluviais urbanas",
     "Planejamento, projeto, operação e manutenção dos serviços municipais de drenagem"),
    ("Legislação federal", "Lei nº 9.433/1997", "Política Nacional de Recursos Hídricos",
     "Outorga e gestão por bacia hidrográfica (lançamentos em cursos d'água)"),
    ("Legislação federal", "Lei nº 10.257/2001", "Estatuto da Cidade", "Plano diretor e uso do solo urbano, que determinam a impermeabilização"),
    ("Legislação federal", "Lei nº 12.608/2012", "Política Nacional de Proteção e Defesa Civil", "Mapeamento de áreas de risco de inundação"),
    ("Legislação federal", "Lei nº 12.651/2012", "Código Florestal", "Áreas de preservação permanente ao longo de cursos d'água"),
    ("Legislação federal", "Lei nº 14.904/2024", "Diretrizes para os planos de adaptação à mudança do clima",
     "Adaptação a eventos extremos de chuva"),
    # ABNT
    ("Norma ABNT", "ABNT NBR 10844:1989", "Instalações prediais de águas pluviais — Procedimento",
     "Calhas, condutores e intensidade de projeto em edificações (confirmada pela ABNT em 2023)"),
    ("Norma ABNT", "ABNT NBR 8890:2020", "Tubo de concreto de seção circular para água pluvial e esgoto sanitário — Requisitos e métodos de ensaios",
     "Diâmetros nominais e classes de tubos de concreto (série de DN usada pelo PLUVIAH)"),
    ("Norma ABNT", "ABNT NBR 15396:2018", "Aduelas (galerias celulares) de concreto armado pré-moldadas — Requisitos e métodos de ensaios",
     "Galerias de seção retangular"),
    ("Norma ABNT", "ABNT NBR 15645:2020", "Execução de obras utilizando tubos e aduelas pré-moldados em concreto",
     "Assentamento, berço e reaterro de tubos e aduelas"),
    ("Norma ABNT", "ABNT NBR 16085:2020", "Poços de visita e inspeção pré-moldados em concreto armado para sistemas enterrados — Requisitos e métodos de ensaio",
     "Poços de visita"),
    ("Norma ABNT", "ABNT NBR 17015:2023", "Execução de obras lineares para transporte de água bruta e tratada, esgoto sanitário e drenagem urbana, utilizando tubos rígidos, semirrígidos e flexíveis",
     "Valas, assentamento e reaterro em redes de drenagem. Publicada em 08/2022 (edição atual 07/2023), quando a "
     "NBR 12266:1992 (valas) e a NBR 9814:1987 foram canceladas; o texto delas serviu de base à nova norma"),
    ("Norma ABNT", "ABNT NBR 15527:2019", "Aproveitamento de água de chuva de coberturas para fins não potáveis — Requisitos",
     "Reservatórios de aproveitamento (controle na fonte)"),
    ("Norma ABNT", "ABNT NBR 16416:2015", "Pavimentos permeáveis de concreto — Requisitos e procedimentos",
     "Pavimentos permeáveis (controle na fonte); confira se há edição em partes mais recente"),
    ("Norma ABNT", "ABNT NBR ISO 21138-1, -2 e -3:2021", "Sistemas de tubulação plástica subterrânea não pressurizada para drenagem e esgoto — Sistemas de tubulação com parede estruturada de PVC-U, PP e PE",
     "Tubos plásticos corrugados (PEAD, PP) para galerias; série alternativa aos tubos de concreto"),
    ("Norma ABNT", "ABNT NBR 10160:2005", "Tampões e grelhas de ferro fundido dúctil — Requisitos e métodos de ensaio",
     "Tampões de poços de visita e grelhas de bocas de lobo"),
    ("Norma ABNT", "ABNT NBR 15073:2025", "Tubos corrugados de PVC e PE para drenagem subterrânea agrícola",
     "Drenos subterrâneos"),
    # Especificações DNIT
    ("Especificação DNIT", "DNIT 030/2004-ES", "Drenagem — Dispositivos de drenagem pluvial urbana — Especificação de serviço",
     "Execução de sarjetas, bocas de lobo, galerias e poços de visita em vias urbanas"),
    ("Especificação DNIT", "DNIT 021/2023-ES", "Drenagem — Entradas e descidas d'água — Especificação de serviço", "Drenagem superficial em taludes"),
    ("Especificação DNIT", "DNIT 093/2016-EM", "Tubo dreno corrugado de polietileno de alta densidade-PEAD para drenagem rodoviária — Especificação de material",
     "Tubos de PEAD"),
    ("Especificação DNIT", "DNIT IPR-736", "Álbum de projetos-tipo de dispositivos de drenagem (atualizado com a emenda 4, 2025)", "Desenhos-tipo de sarjetas, valetas, bocas de lobo e caixas"),
    # Internacionais
    ("Norma internacional", "EN 752:2017", "Drain and sewer systems outside buildings — Sewer system management",
     "Referência europeia para critérios de desempenho de redes pluviais (frequência de projeto e de inundação)"),
    ("Norma internacional", "EN 12056-3:2000", "Gravity drainage systems inside buildings — Part 3: Roof drainage, layout and calculation",
     "Calhas e condutores (equivalente europeu da NBR 10844)"),
    ("Norma internacional", "EN 17277:2019", "Hydrometry — Measurement requirements and classification of rainfall intensity measuring instruments",
     "Qualidade dos pluviômetros e pluviógrafos que geram as séries de chuva"),
    ("Norma internacional", "ISO 748:2021", "Hydrometry — Measurement of liquid flow in open channels — Velocity area methods using point velocity measurements",
     "Medição de vazão em canais e rios (molinete)"),
    ("Norma internacional", "ISO 1100-2:2010", "Hydrometry — Measurement of liquid flow in open channels — Part 2: Determination of the stage-discharge relationship",
     "Curva-chave de postos fluviométricos"),
    ("Norma internacional", "ASCE/EWRI 45-05 (2006)", "Standard guidelines for the design of urban stormwater systems",
     "Diretrizes norte-americanas para projeto de sistemas pluviais urbanos"),
    ("Guia internacional", "WMO-No. 168", "Guide to Hydrological Practices (v. I, ed. 2020; v. II)",
     "Práticas de medição, análise de frequência e estimativa de cheias"),
    ("Guia internacional", "WMO-No. 8 (ed. provisória 2024)", "Guide to Instruments and Methods of Observation",
     "Medição de precipitação e instalação de pluviômetros"),
    ("Guia internacional", "WMO-No. 1045 (2009)", "Manual on Estimation of Probable Maximum Precipitation (PMP)",
     "Precipitação máxima provável para obras de alto risco (barragens)"),
    # Manuais
    ("Manual técnico", "DAEE/CETESB (1980)", "Drenagem urbana: manual de projeto",
     "Coeficientes de desagregação, critérios de sarjetas, bocas de lobo e poços de visita"),
    ("Manual técnico", "DNIT IPR-715 (2005)", "Manual de Hidrologia Básica para Estruturas de Drenagem, 2. ed.",
     "Períodos de retorno de bueiros e pontes, métodos hidrológicos"),
    ("Manual técnico", "DNIT IPR-724 (2006)", "Manual de Drenagem de Rodovias, 2. ed.",
     "Coeficientes de Manning e velocidades máximas por revestimento"),
    ("Manual técnico", "SUDERHSA (2002)", "Manual de Drenagem Urbana — Região Metropolitana de Curitiba-PR, versão 1.0",
     "Períodos de retorno, C, CN, critérios de rede, sarjetas, controle na fonte"),
    ("Manual técnico", "PMPA/DEP (2005)", "Plano Diretor de Drenagem Urbana de Porto Alegre: Manual de Drenagem Urbana, v. VI",
     "Vazão de restrição e controle na fonte em Porto Alegre"),
    ("Manual técnico", "PMSP (2012)", "Manual de Drenagem e Manejo de Águas Pluviais, 3 v. — Prefeitura de São Paulo",
     "Gerenciamento, fundamentos e diretrizes de projeto"),
    ("Manual técnico", "Ministério das Cidades (2024)", "Manual para apresentação de propostas para sistemas de drenagem urbana sustentável e de manejo de águas pluviais — Ação 00TK, PPA 2024–2027",
     "Exigências para projetos financiados pela União (TR mínimo de 25 anos na verificação da macrodrenagem)"),
    ("Manual técnico", "USDA-NRCS — NEH Part 630", "National Engineering Handbook, Hydrology (caps. 10 e 16)",
     "Método do número de curva e hidrograma unitário triangular"),
    ("Manual técnico", "FHWA HEC-22 (2009)", "Urban Drainage Design Manual, 3. ed. (FHWA-NHI-10-009)",
     "Capacidade de sarjetas e bocas de lobo"),
], columns=["Tipo", "Documento", "Título ou objeto", "Uso em drenagem"])
