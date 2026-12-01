# Dados de exemplo

`exemplo_A827_Bage_2007-2025.csv.gz` — precipitação horária da estação meteorológica automática A827 do INMET, em Bagé-RS (latitude −31,35°, longitude −54,01°, altitude 226 m), de 4 de janeiro de 2007 a 31 de dezembro de 2025.

- Fonte: arquivos anuais do portal de dados históricos do INMET (https://portal.inmet.gov.br/dadoshistoricos), obtidos em 1º de dezembro de 2026 e reunidos em um único arquivo.
- Colunas: `data` (AAAA-MM-DD), `hora` (HHMM, UTC) e `precipitacao` (mm).
- Falhas preservadas: horas sem registro (−9999 no arquivo original) ficam com o campo de precipitação vazio. Não há preenchimento.
- O PLUVIAH lê o arquivo compactado diretamente (botão "Usar a série de exemplo", na aba Visão Geral).

É a série do estudo de caso do artigo do PLUVIAH. Os dados são do INMET; cite a fonte ao usá-los.
