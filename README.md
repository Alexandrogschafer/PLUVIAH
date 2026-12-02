<p align="center">
  <img src="docs/imagens/logo.png" alt="PLUVIAH logo" width="250"/>
</p>

# PLUVIAH

Plataforma de Análise Pluviométrica e Hidráulica

**Versão 1.1.0**: veja as novidades e as mudanças que alteram resultados em relação à v1.0.0 no [CHANGELOG](CHANGELOG.md).

O **PLUVIAH** é um software acadêmico-institucional desenvolvido em Python (Streamlit) para apoiar professores, estudantes, engenheiros e profissionais já formados que queiram estudar hidrologia e hidráulica.

Ele integra, em um único ambiente, com a explicação de cada etapa e a memória de cálculo:

* Leitura de séries horárias (estações automáticas do INMET) e diárias (BDMEP), com tratamento explícito de falhas; série de exemplo de Bagé-RS incluída
* Curvas IDF (Intensidade–Duração–Frequência) com as distribuições Gumbel, Log-Pearson III e GEV, testes de aderência, gráfico de probabilidade com faixa de confiança, valores atípicos (Grubbs-Beck), tendência (Mann-Kendall) e consistência entre durações
* Correção de intervalo fixo (Weiss) e desagregação de chuvas diárias (DAEE/CETESB)
* Equação de chuvas intensas (ajustada à série ou digitada), chuva de projeto, risco de falha ao longo da vida útil e hietograma (blocos alternados)
* Tempo de concentração por Kirpich, Giandotti e comparação de 18 fórmulas (Silveira, 2005)
* Vazão de projeto pelo Método Racional (com C ponderado) e hidrograma pelo método SCS (CN e hidrograma unitário triangular)
* Dimensionamento de condutos circulares (diâmetros comerciais) e canais abertos (Manning)
* Pré-dimensionamento de reservatório de detenção (curva envelope)
* Capacidade de sarjetas e bocas de lobo
* Aba de normas e referências (leis, normas ABNT, manuais) e tabelas de uso diário com fonte: TR, C, CN, n de Manning, velocidades e critérios de rede
* Comparação de cenários, exportação das tabelas (CSV e Excel) e relatório em PDF

### Uso sem série de chuva

A página **Início** explica o que o software faz e por onde começar. Nem tudo depende de carregar um arquivo CSV:

* **Precisam da série:** Série de Chuva, Curvas IDF e o ajuste da equação de chuvas intensas.
* **Funcionam sem a série:** basta digitar uma equação de chuvas intensas publicada para seguir até a chuva de projeto, o hietograma, a vazão, o hidrograma, a detenção e os cenários. Tempo de concentração, condutos, canais, sarjetas e bocas de lobo e a página de normas e referências não precisam de equação nem de série.

A página **Sobre** traz a versão, os autores, o registro, a licença, a forma de citar e o contato.

---

## Aplicações

Ensino e pesquisa
Ideal para disciplinas de Hidrologia/Hidráulica, permitindo demonstrar todo o fluxo — do dado bruto de chuva até o dimensionamento de condutos ou canais.

Estudos preliminares / dimensionamento pontual
Permite verificar rapidamente a seção de um trecho (tubo, galeria, canal trapezoidal em ponto crítico).

Relatórios técnicos simplificados
Gera relatórios consolidados de forma automática, úteis em TCCs, dissertações e pareceres técnicos iniciais.

Padronização de cálculos
Reduz erros em planilhas e cálculos manuais, garantindo clareza e reprodutibilidade.

### Limitações

* O PLUVIAH calcula seções pontuais de condutos e canais.
* Não realiza o dimensionamento automático de uma rede completa de drenagem.
* É mais indicado para fins didáticos, acadêmicos e análises preliminares.

---

## Versão online

O PLUVIAH pode ser usado direto no navegador, sem instalar nada: **[https://pluviah.streamlit.app](https://pluviah.streamlit.app)**.

No plano gratuito do Streamlit Community Cloud, o site entra em espera depois de alguns dias sem acesso; quem abrir depois clica em um botão para reativá-lo e aguarda cerca de um minuto.

## Instalação e Uso

1. Clone o repositório:

   ```bash
   git clone https://github.com/Alexandrogschafer/PLUVIAH.git
   cd PLUVIAH
   ```

2. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

3. Execute o dashboard:

   ```bash
   streamlit run pluviah/dashboard.py
   ```

   Rode o comando a partir da pasta raiz do repositório. O PLUVIAH foi testado com Python 3.12 e 3.13.

4. (Opcional) Rode os testes automatizados:

   ```bash
   pip install -r requirements-dev.txt
   pytest
   ```

---

## Estrutura do Repositório

```
pluviah/              # Código-fonte (dashboard.py e um módulo por cálculo)
pluviah/tests/        # Testes unitários dos cálculos
tests/                # Teste de importação do pacote
dados/                # Série de exemplo (INMET A827, Bagé-RS, 2007–2025)
docs/                 # Manual (manual.md), exemplos e imagens
assets/               # Ícone e logotipo usados no dashboard
.streamlit/           # Tema da interface
requirements.txt      # Dependências do projeto
requirements-dev.txt  # Dependências para testes e desenvolvimento
CITATION.cff          # Metadados para citação
CHANGELOG.md          # Histórico de versões
LICENSE               # Licença MIT
```

---

## Licença

Este projeto está licenciado sob a MIT License.



## Registro e citação

O PLUVIAH possui registro de programa de computador no INPI, número BR512026004361-1 (titular: Fundação Universidade Federal do Pampa; autores: Alexandro Gularte Schafer e Heduardo Witkoski Barcelos da Rocha).

A versão 1.0.0 está arquivada no Zenodo: [10.5281/zenodo.21195629](https://doi.org/10.5281/zenodo.21195629). Para citar, use os metadados do arquivo `CITATION.cff`.

## Contato

Alexandro Gularte Schäfer — [alexandro.schafer@unipampa.edu.br](mailto:alexandro.schafer@unipampa.edu.br). Problemas e sugestões também podem ser registrados nas [issues](https://github.com/Alexandrogschafer/PLUVIAH/issues) do repositório.
