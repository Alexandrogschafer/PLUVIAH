# Changelog

Todas as mudanças relevantes do PLUVIAH são registradas neste arquivo.
O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto adota o [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [1.1.0] — em preparação

### Mudanças que alteram resultados em relação à v1.0.0

Quem tem resultados obtidos na v1.0.0 deve recalculá-los nos seis pontos abaixo.

- **Tempo de concentração de Giandotti: fórmula corrigida.** A v1.0.0 usava uma fórmula incorreta, `Tc(h) = (4·A + 1,5·L) / (0,8·ΔH)`. A v1.1.0 usa `Tc(h) = (4·√A + 1,5·L) / (0,8·√H)`, com `H` = altitude média da bacia menos a cota do exutório. Para A = 10 km², L = 5 km e altura de 100 m, o resultado passa de 35,6 min para 151,1 min. No painel, os campos "cota máxima" e "cota mínima" foram substituídos por "altitude média da bacia" e "cota do exutório".
- **Condutos circulares: diâmetros comerciais.** O diâmetro recomendado deixa de ser calculado em passos de 1 cm e passa a ser o menor diâmetro nominal da série comercial de tubos de concreto (DN 300 a DN 2000, ABNT NBR 8890) que atende à capacidade a seção cheia e ao enchimento máximo (y/D) configurado. Para Q = 0,3 m³/s, n = 0,013 e S = 0,01, o resultado passa de 0,460 m para DN 500.
- **Condutos circulares: velocidade exibida.** A velocidade apresentada passa a ser a da vazão de projeto na seção parcialmente cheia do diâmetro adotado. Na v1.0.0 era a velocidade a seção cheia, na vazão de capacidade. No mesmo exemplo, passa de 1,82 m/s para 2,13 m/s.
- **Testes de aderência: p-valores.** Os p-valores passam a ser calculados por Monte Carlo (199 amostras, semente fixa; resolução de 0,005), com os parâmetros reestimados em cada amostra simulada. O p-valor do teste K-S de Gumbel, único exibido na v1.0.0, era o tabelado, que trata os parâmetros como conhecidos e sai otimista; os valores da v1.1.0 diferem para a mesma série.
- **Curvas IDF: seleção de anos por cobertura.** Por padrão, só entram no ajuste os anos com pelo menos 90% das horas com dado (valor ajustável na aba "Curvas IDF"; 0 usa todos os anos). Na v1.0.0 todos os anos entravam, inclusive os com falhas longas, cuja máxima é só um limite inferior. Séries sem falhas não mudam.
- **Curvas IDF: correção de intervalo fixo.** Por padrão, as máximas anuais de séries horárias são multiplicadas pelo fator de Weiss (1964), n/(n − 1/8), com n = número de horas da duração (1,143 em 1 h; 1,005 em 24 h), porque totais por hora de relógio subestimam a máxima em janela contínua. A correção pode ser desligada na barra lateral. Na estação A827 (Bagé), a chuva de 1 h e TR = 10 anos passa de 45,1 para 51,5 mm (Gumbel).

### Adicionado

- Distribuição GEV (Generalizada de Valores Extremos) no ajuste das curvas IDF, no gráfico, na chuva de projeto e no relatório PDF. O parâmetro de forma é reportado como ξ.
- Testes de aderência K-S e Anderson-Darling para as três distribuições (Gumbel, Log-Pearson III e GEV), no painel e no relatório PDF.
- Verificação da razão de enchimento (y/D) em condutos circulares, com critério de projeto configurável (padrão 0,85).
- Diâmetro mínimo de projeto configurável (padrão DN 300) e exibição do diâmetro teórico mínimo ao lado do diâmetro comercial adotado.
- Aviso explícito quando nenhum diâmetro da série atende à vazão de projeto ou ao enchimento máximo.
- Alertas de faixa de aplicabilidade para os métodos de Kirpich (área, declividade e comprimento) e Giandotti (área), conforme Silveira (2005). Os alertas não bloqueiam o cálculo. A aba de Kirpich passa a pedir a área da bacia.
- Cobertura de cada ano (% de horas com dado) e critério de cobertura mínima para o ajuste IDF, com a lista de anos usados e excluídos no painel e no relatório PDF.
- Aviso quando a GEV é ajustada com menos de 30 anos (parâmetro de forma pouco confiável), no painel e no relatório PDF.
- Nota na aba de Giandotti: método para bacias maiores, incluído para comparação didática.
- **Equação de chuvas intensas** (nova aba "Equação IDF"): ajuste de `i = K·TR^a/(t+b)^c` às curvas IDF de todas as durações da série (mínimos quadrados em escala logarítmica, com R² e maior desvio em relação às curvas), ou entrada direta dos parâmetros de uma equação publicada — o que permite usar o PLUVIAH sem série de chuva.
- **Chuva de projeto pela equação**, com duração igual ao tempo de concentração por padrão e aviso quando a duração sai da faixa de validade da equação. O cálculo pela distribuição ajustada continua disponível.
- **Duração de 30 min em séries horárias**: máxima de 1 h (corrigida) × 0,74 (DAEE/CETESB, 1980), o que estende as curvas IDF e a equação de chuvas intensas até 30 min.
- **Séries diárias** (pluviômetros, arquivo do BDMEP): leitura direta e desagregação da máxima de 1 dia pelos coeficientes do DAEE/CETESB (1980) para 24 h, 12 h, 10 h, 8 h, 6 h, 1 h e 30 min. A leitura passa a aceitar também o CSV anual das estações automáticas do INMET sem tratamento.
- **Gráfico de probabilidade** na aba "Curvas IDF": máximas anuais com o período de retorno empírico de Weibull e as três distribuições ajustadas, com faixa de confiança de 90% opcional por bootstrap paramétrico.
- **Hietograma de projeto** pelo método dos blocos alternados (nova aba), a partir da equação de chuvas intensas.
- **Comparação de cenários** (nova aba): varia TR, C, n ou S e mostra o efeito sobre intensidade, vazão, diâmetro adotado e y/D.
- **Memória de cálculo** em cada etapa (chuva de projeto, tempo de concentração, vazão, conduto, canal, hietograma), com as fórmulas e os números substituídos, no painel e no relatório PDF.
- **Explicação de cada etapa** ("Entenda esta etapa"), para quem estuda o assunto por conta própria.
- **Série de exemplo** (INMET A827, Bagé-RS, 2007–2025, falhas preservadas) em `dados/`, carregada por um botão na Visão Geral.
- **Diagnósticos das máximas anuais** na aba Curvas IDF: valores atípicos pelo teste de Grubbs-Beck (Bulletin 17B) e tendência pelo teste de Mann-Kendall, com a declividade de Sen.
- **Consistência entre durações**: verificação, para as três distribuições, de que a precipitação cresce com a duração; aviso também na aba Equação IDF quando as curvas usadas no ajuste são inconsistentes.
- **Comparação de 18 fórmulas de tempo de concentração** na forma de Silveira (2005), com origem, faixa das bacias de origem, recomendações do autor e opção de adotar o Tc escolhido.
- **C ponderado** pelas superfícies da bacia, com tabela de faixas de referência, na aba Vazão de Projeto.
- **Hidrograma pelo método SCS** (nova aba): chuva efetiva pelo CN sobre o hietograma de blocos alternados e hidrograma unitário triangular do NRCS; a vazão de pico pode ser adotada como vazão de projeto.
- **Reservatório de detenção** (nova aba): volume pelo método da curva envelope (Silveira e Goldenfum, 2007), com vazão de saída de pré-urbanização ou informada.
- **Sarjetas e bocas de lobo** (nova aba): capacidade da sarjeta pela equação do HEC-22 com fator de redução por declividade e capacidade de bocas de lobo de guia (DAEE/CETESB, 1980).
- **Normas e Referências** (nova aba): leis federais, normas ABNT, especificações do DNIT, normas e guias internacionais (EN, ISO, ASCE, WMO) e manuais técnicos de drenagem, e as tabelas de uso diário com fonte — período de retorno, C, CN, n de Manning, velocidades e critérios de rede.
- **Tabelas de referência nos cálculos**: períodos de retorno na Chuva de Projeto; C da SUDERHSA (2002) no C ponderado; CN por uso e tipo de solo no Hidrograma (SCS); verificação de velocidade mínima e máxima em condutos e de velocidade máxima por revestimento em canais; vazão de restrição de regulamentos (Curitiba e Porto Alegre) na Detenção.
- **Página Início**, com o que o software faz, como começar (com ou sem série de chuva) e o carregamento do CSV ou da série de exemplo; a antiga aba Visão Geral passa a se chamar **Série de Chuva**.
- **Página Sobre**: versão, autores, registro no INPI, licença, como citar, contato e aviso de responsabilidade.
- **Menu agrupado** por etapa do projeto, com separadores.
- **Vazão de projeto sem série**: a intensidade pode ser informada diretamente.
- **Risco de falha ao longo da vida útil** (página Chuva de Projeto): R = 1 − (1 − 1/TR)ⁿ, o período de retorno necessário para um risco aceito e uma tabela de risco por TR e vida útil. Não depende de série de chuva.
- **Exportação** das tabelas (máximas anuais, cobertura, IDF, posições de plotagem, comparação equação × curvas, hietograma, cenários) em CSV (padrão brasileiro) e Excel (nova dependência: `openpyxl>=3.1`).
- Manual (`docs/manual.md`): método de Giandotti e sua correção, faixas de aplicabilidade e procedimento dos testes de aderência.
- Testes automatizados para `y_normal`, `y_critico`, `b_para_Q`, `calculate_idf_curves`, `calcular_chuva_projeto`, GEV, testes de aderência, alertas de faixa e dimensionamento de condutos (de 16 para 134 testes).

### Alterado

- O cálculo das curvas IDF leva cerca de 30 a 40 segundos por duração, por causa dos testes de aderência por Monte Carlo nas três distribuições (199 amostras; com 999 levaria cerca de 3 minutos). O resultado fica em cache para a mesma série e duração.
- A tabela IDF e o relatório PDF incluem as colunas da GEV; o cabeçalho da tabela no PDF ajusta a fonte à largura da coluna.
- `calculate_idf_curves` retorna oito valores (antes seis), com os parâmetros da GEV ao final.
- `dimensionar_conduto_circular` tem nova assinatura: recebe a série de diâmetros, o diâmetro mínimo e o critério de enchimento, e retorna o diâmetro nominal em milímetros.
- Dependência mínima: `scipy>=1.15`.
- Tema claro (fundo branco) no painel e nos gráficos, em `.streamlit/config.toml` (na raiz do repositório) e no CSS do `dashboard.py`.
- O gráfico das curvas IDF no relatório PDF passa a ser gerado com Matplotlib (nova dependência: `matplotlib>=3.8`).
- O menu lateral fica visível desde o início, e as abas seguem a ordem do projeto: Visão Geral, Curvas IDF, Equação IDF, Tempo de Concentração, Chuva de Projeto, Hietograma, Vazão de Projeto, Condutos Circulares, Canais Abertos, Cenários e Relatório PDF.
- O relatório PDF pode ser gerado sem curvas IDF (por exemplo, com uma equação digitada) e inclui a equação de chuvas intensas, o hietograma e a memória de cálculo.

### Corrigido

- `tests/test_imports.py` falhava com `pytest` puro (`No module named 'pluviah'`); corrigido com `pytest.ini`.
- Aviso de descontinuação do SciPy no teste de Anderson-Darling.
- A aba "Curvas IDF" falhava ao salvar o gráfico para o relatório PDF (`write_image` do Plotly exige o pacote Kaleido e um navegador instalado, ausentes do `requirements.txt`). O gráfico do PDF agora é gerado com Matplotlib.
- Máximas anuais em séries com falhas: a soma móvel contava linhas, e não horas, de modo que uma janela de "2 h" podia somar registros separados por dias de falha. A janela agora é de tempo de relógio e só entram janelas completas. Em séries sem falhas o resultado não muda.
- O cache das máximas anuais no painel ignorava a série (parâmetro `_df`): ao carregar outro CSV na mesma sessão, as máximas exibidas eram as do arquivo anterior.
- Valores negativos de precipitação (o INMET usa -9999 para falha) eram lidos como chuva; agora são tratados como falha.
- Faixas de aplicabilidade de Kirpich conferidas na fonte (Silveira, 2005, Tabela 7): declividade de 0,03 a 0,10 m/m (antes 0,02 a 0,09) e comprimento até 1,2 km (antes 0,10 a 1,19 km). A faixa de área de Giandotti (170 a 70.000 km²) passa a citar a fonte correta, Grimaldi et al. (2010); Silveira (2005) não a informa. Os alertas mudam; os valores de Tc não.
- Ajuste da GEV: partindo do chute padrão, o otimizador do SciPy às vezes parava longe do máximo da verossimilhança (com as máximas de 6 h de Bagé, ξ ≈ 6,9 e TR 5 anos com cerca de 12.600 mm). O ajuste agora parte também da Gumbel ajustada e fica com o resultado de maior verossimilhança.

## Planejado para a v1.2.0

- Persistência do projeto: exportar e importar os dados e resultados da sessão em arquivo JSON.

## [1.0.0] — 2026-07-04

- Primeira versão pública.
