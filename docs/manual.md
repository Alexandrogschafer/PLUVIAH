# Manual do PLUVIAH

## Tempo de concentração

### Faixas de aplicabilidade

Os métodos de tempo de concentração são empíricos e valem para o tipo de bacia em que foram ajustados. O PLUVIAH compara os dados informados com as faixas abaixo e exibe um alerta quando algum deles está fora. O alerta **não bloqueia o cálculo**: o resultado é apresentado e cabe ao usuário avaliá-lo.

| Método | Grandeza | Faixa |
|---|---|---|
| Kirpich (1940) | área da bacia | 0,005 a 0,45 km² |
| Kirpich (1940) | declividade | 0,03 a 0,10 m/m |
| Kirpich (1940) | comprimento do curso d'água | até 1,2 km |
| Giandotti (1934) | área da bacia | 170 a 70.000 km² |

Fontes: para Kirpich, as características das bacias de origem compiladas por Silveira (2005), RBRH v.10, n.1, p.5-23 (Tabela 7 e texto: bacias de Ramser com 0,5 a 45 ha, declividade de 3 a 10% e talvegue menor que 1,2 km). Para Giandotti, Grimaldi, Petroselli, Nardi e Tauro (2010), *Analisi critica dei metodi di stima del tempo di corrivazione*, XXXII Convegno Nazionale di Idraulica e Costruzioni Idrauliche, Palermo. Silveira (2005) registra que as condições de obtenção da fórmula de Giandotti não são documentadas nas fontes que consultou. Os limites ficam em `pluviah/config.py`.

A área da bacia não entra na fórmula de Kirpich; a aba a solicita apenas para essa verificação.

O método de Giandotti foi desenvolvido para bacias maiores e está fora do escopo de microdrenagem. Ele permanece no PLUVIAH para comparação didática, e a aba informa isso.

### Método de Giandotti

O PLUVIAH calcula o tempo de concentração de Giandotti (1934) pela expressão:

```
Tc (h) = (4·√A + 1,5·L) / (0,8·√H)
```

| Símbolo | Significado | Unidade |
|---|---|---|
| `A` | área da bacia | km² |
| `L` | comprimento do talvegue principal | km |
| `H` | altitude média da bacia menos a cota do exutório | m |

No painel, `H` é obtido de dois campos: **altitude média da bacia** e **cota do exutório**. O cálculo só é feito se `H > 0`. O resultado é apresentado em minutos (`Tc (h) × 60`).

Exemplo: A = 10 km², L = 5 km, H = 100 m.

```
Tc = (4·√10 + 1,5·5) / (0,8·√100) = (12,649 + 7,5) / 8 = 2,519 h = 151,1 min
```

### Correção em relação à v1.0.0

A v1.0.0 calculava o método de Giandotti com uma **fórmula incorreta**, corrigida na v1.1.0:

```
v1.0.0 (incorreta):  Tc (h) = (4·A + 1,5·L) / (0,8·ΔH)
v1.1.0 (corrigida):  Tc (h) = (4·√A + 1,5·L) / (0,8·√H)
```

Os erros da v1.0.0 eram três:

1. a área entrava sem a raiz quadrada (`4·A` em vez de `4·√A`);
2. a altura entrava sem a raiz quadrada (`0,8·ΔH` em vez de `0,8·√H`);
3. a altura usada era o desnível total da bacia (cota máxima menos cota mínima), e não a altitude média menos a cota do exutório.

**Os resultados mudam.** Tempos de concentração de Giandotti obtidos na v1.0.0 devem ser recalculados. Comparação com a mesma altura nas duas expressões:

| A (km²) | L (km) | Altura (m) | v1.0.0, incorreta (min) | v1.1.0, corrigida (min) |
|---|---|---|---|---|
| 0,5 | 1 | 50 | 5,2 | 45,9 |
| 10 | 5 | 100 | 35,6 | 151,1 |
| 200 | 30 | 300 | 211,2 | 439,8 |

Nesses casos a v1.0.0 subestimava o tempo de concentração. Como um tempo de concentração menor leva a uma intensidade de chuva maior, a vazão de projeto pelo Método Racional ficava superestimada.

A comparação acima isola o efeito da expressão. Na prática a diferença depende também do dado de entrada, porque o campo de altura mudou de significado (item 3).

## Curvas IDF

### Máximas anuais e falhas na série

Para cada duração D (1, 2, 3, 6, 12 ou 24 h), o PLUVIAH calcula a soma móvel da precipitação em janelas de D horas de relógio e toma o maior valor de cada ano civil. Só entram janelas completas, isto é, com todos os registros esperados para a duração (o intervalo de registro é inferido da série, normalmente 1 h). Horas ausentes no arquivo ou com valor vazio são tratadas como falha: não contam como chuva zero e não completam uma janela.

Por isso, **não preencha falhas com zero** antes de carregar o arquivo. Uma falha preenchida com zero vira "hora sem chuva" e pode esconder a máxima do ano. No banco do INMET as falhas aparecem como campo vazio ou -9999; o PLUVIAH trata campo vazio e qualquer valor negativo como falha.

A máxima de um ano com muitas falhas é só um limite inferior da verdadeira máxima. Por isso o PLUVIAH calcula a **cobertura** de cada ano civil (percentual de horas com dado em relação ao total de horas do ano) e, por padrão, só usa no ajuste os anos com pelo menos **90%** de cobertura. O valor fica na aba "Curvas IDF" e pode ser alterado; com 0 todos os anos entram. O painel mostra quantos anos entraram, quais foram excluídos e a tabela de cobertura e máxima de cada ano; o relatório PDF registra a mesma informação. Anos incompletos no início ou no fim da série (por exemplo, uma estação instalada em julho) ficam com cobertura baixa e são excluídos pelo mesmo critério.

### GEV com séries curtas

A GEV tem três parâmetros, e o de forma (ξ) é o mais difícil de estimar: com poucas máximas anuais ele varia muito de uma amostra para outra, e um ξ alto produz quantis muito grandes para períodos de retorno altos. Quando a GEV é ajustada com menos de 30 anos, o PLUVIAH exibe um aviso no painel e no relatório. O limite de 30 anos é uma referência prática adotada pelo programa (constante `N_MIN_GEV` em `config.py`), não um valor normativo. Nesses casos, compare a GEV com Gumbel e Log-Pearson III antes de adotá-la.

### Testes de aderência

Para cada distribuição ajustada (Gumbel, Log-Pearson III e GEV) o PLUVIAH apresenta o p-valor de dois testes de aderência: **Kolmogorov-Smirnov (K-S)** e **Anderson-Darling (A-D)**. O A-D dá mais peso às caudas da distribuição, que é a região de interesse para chuvas de projeto.

**Procedimento.** Os p-valores são obtidos por simulação de Monte Carlo, com `scipy.stats.goodness_of_fit`:

1. calcula-se a estatística do teste (K-S ou A-D) entre a série observada e a distribuição ajustada pelo PLUVIAH;
2. sorteiam-se 199 amostras sintéticas, do mesmo tamanho da série, a partir da distribuição ajustada;
3. em cada amostra sintética os parâmetros são **reestimados** (por máxima verossimilhança) e a estatística é recalculada contra essa nova distribuição;
4. o p-valor é a fração de amostras sintéticas com estatística maior ou igual à observada, calculada como `(k + 1) / (N + 1)`.

**Por que reestimar os parâmetros.** Os parâmetros são estimados na mesma série que depois é testada, então a distribuição ajustada fica naturalmente próxima dos dados. Os p-valores tabelados do K-S supõem parâmetros conhecidos de antemão e, nessa situação, saem otimistas (altos demais). Reestimar os parâmetros em cada amostra simulada reproduz esse efeito na distribuição de referência e corrige o p-valor.

**Reprodutibilidade.** A semente do gerador é fixa: a mesma série produz sempre os mesmos p-valores. O número de amostras (`N_MC_ADERENCIA = 199`) e a semente (`SEMENTE_ADERENCIA = 42`) ficam em `pluviah/config.py`.

**Leitura do resultado.** Adota-se o nível de significância de 5%: p-valor acima de 0,05 é apresentado como "Boa aderência" no painel e "Aceito" no relatório. Com 199 amostras o p-valor tem resolução de 0,005 e o menor valor possível é 0,005, o que basta para a decisão a 5%. O número foi escolhido para manter o cálculo das curvas IDF abaixo de um minuto por duração, viável em aula; para análises em que se queira mais precisão no p-valor, basta aumentar `N_MC_ADERENCIA` em `pluviah/config.py` (999 amostras levam cerca de 3 minutos por duração).

**Observações.**

- Na Log-Pearson III o teste é feito sobre o log10 da série, que é o espaço em que a distribuição é ajustada. Os parâmetros usados nos quantis vêm do método dos momentos; nas amostras simuladas a reestimação é por máxima verossimilhança.
- O cálculo leva em torno de 40 segundos por duração, quase todo gasto nos ajustes da GEV e da Log-Pearson III. O resultado fica em cache para a mesma série e duração.

**Mudança em relação à v1.0.0.** A v1.0.0 apresentava apenas o K-S de Gumbel, com o p-valor tabelado (parâmetros tratados como conhecidos). Os p-valores da v1.1.0 são calculados pelo procedimento acima e, por isso, diferem dos da v1.0.0 para a mesma série.


## Correção de intervalo fixo (séries horárias)

Uma série horária registra totais por hora de relógio (das 14 h às 15 h, por exemplo). A chuva mais intensa raramente começa na hora cheia, e a maior soma de horas de relógio subestima a maior chuva em uma janela contínua da mesma duração. Por padrão, o PLUVIAH multiplica as máximas anuais de séries horárias pelo fator de Weiss (1964):

`fator = n / (n − 1/8)`

em que n é o número de intervalos de registro contidos na duração (n = 1 em 1 h numa série horária).

| Duração | 1 h | 2 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|---|
| Fator | 1,143 | 1,067 | 1,043 | 1,021 | 1,010 | 1,005 |

A correção pode ser desligada na barra lateral ("Corrigir máximas de intervalo fixo"). Ela multiplica as máximas por uma constante e não altera os p-valores dos testes de aderência. Em séries diárias, o papel equivalente é o do coeficiente 24 h/1 dia (1,14).

Uma série horária não informa sobre durações menores que 1 h. A máxima de 30 min é obtida multiplicando a máxima de 1 h, já corrigida, pela razão 30 min/1 h = 0,74 (DAEE/CETESB, 1980). Abaixo de 30 min, o PLUVIAH não estima chuvas a partir de séries horárias.

## Séries diárias e desagregação

Pluviômetros registram a chuva de 1 dia (das 7 h às 7 h), e a maior parte das séries longas do Brasil é desse tipo. Para obter chuvas de menor duração, o PLUVIAH multiplica a máxima anual de 1 dia pelos coeficientes de desagregação do DAEE/CETESB (1980):

| Relação | Coeficiente |
|---|---|
| 24 h / 1 dia | 1,14 |
| 12 h / 24 h | 0,85 |
| 10 h / 24 h | 0,82 |
| 8 h / 24 h | 0,78 |
| 6 h / 24 h | 0,72 |
| 1 h / 24 h | 0,42 |
| 30 min / 1 h | 0,74 |

Os coeficientes são médias obtidas em estações brasileiras e podem não representar o local. Quando houver uma série horária próxima, compare: em Bagé, nos 15 anos de 2007 a 2023 com as duas séries válidas, a chuva de 1 h e TR = 10 anos (Gumbel) foi de 63,5 mm pela série diária desagregada (estação 83980) e de 45,4 mm pela série horária (estação A827), 40% a mais. As razões locais foram 0,37 para 1 h/24 h e 1,05 para 24 h/1 dia. Parte da diferença vem da própria série horária: a máxima por hora de relógio subestima a máxima em 60 minutos contínuos (fator de Weiss, 1964, de 1,14 para um intervalo).

## Equação de chuvas intensas

`i = K · TR^a / (t + b)^c`, com i em mm/h, TR em anos e t em minutos.

O PLUVIAH calcula, com a distribuição escolhida, a intensidade de cada duração disponível (30 min a 24 h, tanto para séries horárias quanto para diárias) e de cada TR (2, 5, 10, 25, 50 e 100 anos). Para um valor fixo de b, `ln i = ln K + a·ln TR − c·ln(t + b)` é linear e K, a e c saem por mínimos quadrados; b é escolhido entre 0 e 120 min pelo menor resíduo. O painel informa o R² (em ln i) e o maior desvio relativo entre a equação e as curvas.

A equação só vale na faixa de durações e TR em que foi ajustada (de 30 min a 24 h). Com tempos de concentração menores que 30 min, a intensidade é extrapolada, e o painel avisa.

## Gráfico de probabilidade e faixa de confiança

As máximas anuais são ordenadas da maior para a menor; a de ordem m recebe o período de retorno empírico de Weibull, `TR = (n + 1) / m`. Uma distribuição adequada passa perto dos pontos, sobretudo dos maiores.

A faixa de confiança de 90% é obtida por bootstrap paramétrico: 200 séries do mesmo tamanho são simuladas com a distribuição ajustada, a distribuição é reajustada a cada uma e tomam-se os percentis 5% e 95% de cada quantil. A faixa mostra a incerteza devida só ao tamanho da amostra.

## Hietograma pelo método dos blocos alternados

Para a duração total D e o intervalo Δt, calcula-se pela equação a altura acumulada `P(k·Δt) = i(TR, k·Δt) · k·Δt / 60`, k = 1, ..., D/Δt. Os incrementos `P(k·Δt) − P((k−1)·Δt)` são ordenados: o maior vai para o bloco central e os demais, em ordem decrescente, alternadamente à direita e à esquerda (Chow, Maidment e Mays, 1988).

## Risco de falha ao longo da vida útil

O período de retorno TR não é um intervalo garantido entre eventos: a chuva de projeto tem probabilidade 1/TR de ser igualada ou superada em um ano qualquer. Supondo anos independentes, a probabilidade de que isso aconteça pelo menos uma vez em n anos de vida útil é

`R = 1 − (1 − 1/TR)^n`

e o período de retorno que resulta em um risco aceito R ao longo de n anos é `TR = 1 / (1 − (1 − R)^(1/n))` (Chow, Maidment e Mays, 1988). Uma obra dimensionada para TR = 10 anos tem 65,1% de chance de ser superada pelo menos uma vez em 10 anos; para um risco de 10% em 50 anos, é preciso TR ≈ 475 anos. A calculadora fica na página Chuva de Projeto e não depende de série de chuva.

## Referências desta seção

- CHOW, V. T.; MAIDMENT, D. R.; MAYS, L. W. *Applied Hydrology*. New York: McGraw-Hill, 1988.
- DAEE/CETESB. *Drenagem urbana: manual de projeto*. São Paulo: DAEE/CETESB, 1980.
- WEISS, L. L. Ratio of true to fixed-interval maximum rainfall. *Journal of the Hydraulics Division*, v. 90, n. 1, p. 77–82, 1964.

## Diagnósticos da série de máximas

**Valores atípicos (Grubbs-Beck).** Em escala log10, com média m e desvio-padrão s das máximas, os limites são `10^(m ± K_N·s)`, com `K_N = −0,9043 + 3,345·√(log N) − 0,4046·log N` (nível de 10%, aproximação do Bulletin 17B válida de 10 a 149 anos). Um valor fora dos limites deve ser conferido nos registros originais; o PLUVIAH não o exclui automaticamente.

**Tendência (Mann-Kendall).** `S = Σ sinal(xⱼ − xᵢ)` sobre todos os pares de anos, com variância corrigida para empates e correção de continuidade; o p-valor é bilateral. A declividade de Sen é a mediana das inclinações entre todos os pares (mm/ano). p-valor abaixo de 0,05 indica tendência e põe em dúvida a hipótese de estacionariedade da análise de frequência.

**Consistência entre durações.** Para cada distribuição e TR, a precipitação estimada deve crescer com a duração. O botão "Verificar consistência entre durações", na aba Curvas IDF, ajusta as três distribuições em todas as durações e lista os casos em que isso não ocorre. Na série de exemplo, a GEV falha entre 2 h e 3 h.

## Comparação de fórmulas de tempo de concentração

A opção "Comparar métodos (Silveira, 2005)" calcula o Tc por 18 fórmulas na forma uniformizada de Silveira (2005, Tabela 1): Tc em horas, A em km², L em km (do divisor de águas ao exutório) e S em m/m (desnível entre cabeceira e exutório dividido por L). São elas: Kirpich, Ven te Chow, Corps of Engineers, Dooge, Johnstone, Giandotti, Pasini, Ventura, Picking, SCS Lag (CN), DNOS (fator k da Tabela 2), George Ribeiro (fração com mata), Onda Cinemática (n de Manning e intensidade de referência), Kerby-Hathaway (retardância N da Tabela 4), FAA (C), Schaake, Carter e Desbordes (fração impermeável).

A tabela informa a origem de cada fórmula (parcela, rural ou urbana), a faixa das bacias de origem (Tabela 7), se a bacia informada está dentro dela e as recomendações do autor (Tabela 11): para bacias rurais, Corps of Engineers, Ven te Chow, Onda Cinemática e Kirpich, nessa ordem; para bacias urbanas, Carter (até 1.100 ha), Schaake (até 62 ha), Kirpich (até 2.700 ha) e Desbordes (até 5.100 ha). A forma de Giandotti de Silveira usa S; a opção "Giandotti" da aba usa a altitude média da bacia, e os resultados podem diferir.

## C ponderado

`C = Σ(Cᵢ·Aᵢ) / ΣAᵢ`. A tabela de referência traz as faixas usuais de C por superfície encontradas em textos de hidrologia (reproduzidas no TxDOT Hydraulic Design Manual, Tabela 4-10); o valor sugerido é o meio da faixa, e o usuário escolhe o C dentro dela.

## Hidrograma pelo método SCS

**Chuva efetiva.** `S = 25400/CN − 254` (mm), `Ia = 0,2·S` e `Q = (P − Ia)²/(P − Ia + S)` para P > Ia, aplicados à chuva acumulada do hietograma de blocos alternados; a chuva efetiva de cada intervalo é a diferença entre valores acumulados consecutivos (NRCS, NEH 630, cap. 10).

**Hidrograma unitário triangular.** `tp = Δt/2 + 0,6·tc`, `qp = 0,208·A/tp` (m³/s por mm de chuva efetiva, A em km², tp em h) e `tb = 2,67·tp` (NRCS, NEH 630, cap. 16; 0,208 é a forma métrica do fator 484). Recomenda-se Δt ≈ 0,133·tc e não mais que 0,25·tp. O hidrograma é a convolução da chuva efetiva com o hidrograma unitário.

## Reservatório de detenção

Método da curva envelope (Silveira e Goldenfum, 2007): `V(t) = [C·i(TR, t)·A/360 − Qs]·60·t` (m³), com i pela equação de chuvas intensas, A em ha e Qs, a vazão de saída, em m³/s. O volume é o máximo de V(t) entre 1 min e 24 h, e a duração em que ele ocorre é a duração crítica. Por padrão, Qs é a vazão de pré-urbanização, pelo Método Racional com o C e o tempo de concentração anteriores à urbanização. É um pré-dimensionamento: supõe saída constante e não substitui a verificação do amortecimento com o hidrograma e a curva do dispositivo de saída.

## Série de exemplo

O botão "Usar a série de exemplo", na página Início ou na aba Série de Chuva, carrega a série horária da estação A827 do INMET (Bagé-RS, 2007–2025), com as falhas preservadas (ver `dados/README.md`).

## Referências desta seção (continuação)

- INTERAGENCY ADVISORY COMMITTEE ON WATER DATA. *Guidelines for determining flood flow frequency*: Bulletin 17B. Reston: U.S. Geological Survey, 1982.
- KENDALL, M. G. *Rank correlation methods*. 4. ed. London: Charles Griffin, 1975.
- MANN, H. B. Nonparametric tests against trend. *Econometrica*, v. 13, n. 3, p. 245–259, 1945.
- SEN, P. K. Estimates of the regression coefficient based on Kendall's tau. *Journal of the American Statistical Association*, v. 63, n. 324, p. 1379–1389, 1968.
- SILVEIRA, A. L. L. Desempenho de fórmulas de tempo de concentração em bacias urbanas e rurais. *RBRH*, v. 10, n. 1, p. 5–23, 2005.
- SILVEIRA, A. L. L.; GOLDENFUM, J. A. Metodologia generalizada para pré-dimensionamento de dispositivos de controle pluvial na fonte. *RBRH*, v. 12, n. 2, p. 157–168, 2007.
- TEXAS DEPARTMENT OF TRANSPORTATION. *Hydraulic Design Manual*. Austin: TxDOT. Capítulo 4, Seção 12, Tabela 4-10.
- USDA-NRCS. *National Engineering Handbook*, Part 630 Hydrology, Chapter 10 (Estimation of direct runoff from storm rainfall) e Chapter 16 (Hydrographs). Washington, DC: USDA, 2007.

## Sarjetas e bocas de lobo

**Sarjeta.** Para seção triangular de declividade transversal uniforme, o PLUVIAH usa a equação de Manning modificada do HEC-22 (FHWA, 2009): `Q = (Ku/n)·Sx^(5/3)·SL^(1/2)·T^(8/3)`, com Ku = 0,376 (SI), Sx a declividade transversal, SL a longitudinal e T a largura de alagamento (m); a lâmina junto ao meio-fio é `y = T·Sx`. A capacidade admissível é a teórica multiplicada pelo fator de redução do DAEE/CETESB (1980), reproduzido em SUDERHSA (2002, Tabela 6.3): 0,50 para SL = 0,4%; 0,80 de 1 a 3%; 0,50 para 5%; 0,40 para 6%; 0,27 para 8%; 0,20 para 10%. Entre os valores, o fator é interpolado linearmente.

**Boca de lobo de guia.** `Q = 1,7·L·y^(3/2)` (SUDERHSA, 2002, eq. 6.5), com L o comprimento da abertura e y a lâmina na entrada, válida até a altura da abertura. A capacidade de projeto é uma fração da teórica (DAEE/CETESB, 1980; SUDERHSA, 2002, Tabela 6.4): 80% para bocas de guia.

## Tabelas de referência e verificações

Os valores abaixo aparecem na aba "Normas e Referências" e são usados nos cálculos:

- **Período de retorno** por tipo de obra (SUDERHSA, 2002, Tabela 3.1; DNIT IPR-715, 2005; Ministério das Cidades, Manual da Ação 00TK, que exige TR mínimo de 25 anos na verificação da linha piezométrica da macrodrenagem). Mostrados na aba Chuva de Projeto.
- **Coeficiente C** por superfície (SUDERHSA, 2002, Tabela 4.1), como alternativa às faixas do TxDOT no C ponderado.
- **Número de curva CN** por uso do solo e grupo hidrológico A a D (SUDERHSA, 2002, Tabela 4.3), selecionável na aba Hidrograma (SCS).
- **Coeficiente de Manning** para galerias e sarjetas (SUDERHSA, 2002, Tabela 6.2; DNIT IPR-724, 2006, Tabelas 26 e 27).
- **Velocidades em galerias de concreto**: mínima de 0,75 m/s e máxima de 5,0 m/s (SUDERHSA, 2002, seção 6.2.2). A aba Condutos Circulares avisa quando a velocidade na vazão de projeto sai dessa faixa.
- **Velocidades máximas em canais** por revestimento (DNIT IPR-724, 2006, Tabela 31). A aba Canais Abertos compara a velocidade calculada com a do revestimento escolhido.
- **Critérios de rede**: diâmetro mínimo de 0,40 m, recobrimento mínimo de 1,00 m, espaçamento de poços de visita e tempo de concentração inicial de 10 min (SUDERHSA, 2002, cap. 6; DAEE/CETESB, 1980).
- **Vazão de restrição** para o reservatório de detenção: 27 L/(s·ha) na Região Metropolitana de Curitiba (SUDERHSA, 2002) e 20,8 L/(s·ha) em Porto Alegre (PMPA/DEP, 2005; Decreto Municipal 15.371/2006).

A aba lista também as leis federais (Leis 11.445/2007, 14.026/2020, 9.433/1997, 10.257/2001, 12.608/2012, 12.651/2012 e 14.904/2024; Norma de Referência ANA nº 12/2025), as normas ABNT (NBR 10844:1989, 8890:2020, 15396:2018, 15645:2020, 16085:2020, 17015:2023 — que absorveu o conteúdo da NBR 12266:1992, sobre valas, cancelada em 30/08/2022 —, 15527:2019, 16416:2015, NBR ISO 21138:2021, 10160:2005 e 15073:2025), especificações do DNIT (030/2004-ES, 021/2023-ES, 093/2016-EM e o álbum de projetos-tipo IPR-736), normas e guias internacionais (EN 752:2017, EN 12056-3:2000, EN 17277:2019, ISO 748:2021, ISO 1100-2:2010, ASCE/EWRI 45-05 e os guias WMO-No. 168, 8 e 1045) e os manuais técnicos de referência. A situação das normas foi conferida em dezembro de 2026; confirme a edição vigente no catálogo da ABNT. Regulamentos municipais prevalecem sobre os valores usuais da literatura.

## Referências desta seção (continuação 2)

- BRASIL. Ministério das Cidades. *Manual para apresentação de propostas para sistemas de drenagem urbana sustentável e de manejo de águas pluviais*: Ação 00TK, PPA 2024–2027. Brasília, 2024.
- DNIT. *Manual de hidrologia básica para estruturas de drenagem*. 2. ed. Rio de Janeiro: IPR, 2005. Publicação IPR-715.
- DNIT. *Manual de drenagem de rodovias*. 2. ed. Rio de Janeiro: IPR, 2006. Publicação IPR-724.
- FHWA. *Urban drainage design manual*: Hydraulic Engineering Circular No. 22. 3. ed. Washington, DC: FHWA, 2009. FHWA-NHI-10-009.
- PMPA/DEP. *Plano diretor de drenagem urbana*: manual de drenagem urbana, v. VI. Porto Alegre: DEP/IPH-UFRGS, 2005.
- SUDERHSA. *Manual de drenagem urbana*: Região Metropolitana de Curitiba-PR. Versão 1.0. Curitiba: SUDERHSA/CH2M Hill, 2002.

## Organização do painel e uso sem série de chuva

O menu lateral segue o caminho de um projeto, em grupos: **Início**; **dados de chuva** (Série de Chuva, Curvas IDF, Equação IDF); **bacia e vazão** (Tempo de Concentração, Chuva de Projeto, Hietograma, Vazão de Projeto, Hidrograma SCS); **dimensionamento** (Sarjetas e Bocas de Lobo, Condutos Circulares, Canais Abertos, Detenção); **análise** (Cenários, Relatório PDF); e **consulta** (Sobre, Normas e Referências).

Sem um arquivo de chuva, o PLUVIAH funciona assim:

- **Com a equação de chuvas intensas** do município, digitada na aba Equação IDF: chuva de projeto, hietograma, hidrograma SCS, detenção e cenários.
- **Só com os dados da bacia ou da obra**: tempo de concentração, vazão de projeto (informando a intensidade), sarjetas e bocas de lobo, condutos e canais.
- **Consulta**: normas e tabelas de referência.

Só a análise da série, as curvas IDF e o ajuste da equação exigem um arquivo de chuva.
