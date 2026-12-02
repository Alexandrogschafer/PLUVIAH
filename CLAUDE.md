# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

codigo_projeto: PLUVIAH

## What this is

PLUVIAH is a Streamlit dashboard (in Portuguese) for hydrology/hydraulics analysis: rainfall series processing, IDF curve fitting (Gumbel / Log-Pearson III / GEV, with Monte Carlo goodness-of-fit tests), design storm estimation, time of concentration (Kirpich / Giandotti, with applicability-range alerts), design discharge (Rational Method), and circular conduit (commercial diameters) / open channel sizing (Manning), ending in a consolidated PDF report.

Current version is 1.1.0 (see `CHANGELOG.md`, which lists the changes that alter numerical results relative to v1.0.0). User-facing method documentation lives in `docs/manual.md`; when a change alters a formula, a default, or a displayed result, update both files.

## Commands

```bash
# Install
pip install -r requirements.txt
pip install -r requirements-dev.txt   # pytest, black, ruff, mypy

# Run the dashboard (must run from repo root so relative asset paths like "assets/logo.png" resolve)
streamlit run pluviah/dashboard.py

# Run all tests (from repo root)
pytest

# Run a single test file / test
pytest pluviah/tests/test_tc.py
pytest pluviah/tests/test_tc.py::test_kirpich_calculo_correto
```

The full suite takes about 75 s, almost all of it in `pluviah/tests/test_idf.py` (Monte Carlo goodness-of-fit). `pytest.ini` sets `pythonpath = .` so that `tests/test_imports.py` can `import pluviah` under bare `pytest` as well as `python -m pytest`.

The UI theme (light) is set in `.streamlit/config.toml` at the repo root (Streamlit Community Cloud only reads it there, and the app must run from the repo root) and mirrored by the CSS variables at the top of `dashboard.py`; keep both in sync.

There is no lint/format config file checked in; `black`, `ruff`, `mypy` are listed as dev dependencies but have no project config, so run them with their defaults if needed.

## Architecture

**Import style is flat, not package-relative.** Modules under `pluviah/` (`data_handler.py`, `idf.py`, `tc.py`, `racional.py`, `manning.py`, `relatorio.py`, `config.py`) import each other with bare names, e.g. `from tc import calcular_tc_kirpich`, `from config import G, RHO` — never `from pluviah.tc import ...`. `pluviah/` has no `__init__.py`. This works because:
- `streamlit run pluviah/dashboard.py` puts `pluviah/` on `sys.path`.
- `pluviah/tests/` has an `__init__.py` but `pluviah/` does not, so pytest's import-mode walks up to `pluviah/` as the "rootpath" and inserts it onto `sys.path`, making `tc`, `config`, etc. importable as top-level modules from the test files too.

When adding a new module in `pluviah/`, follow this same flat-import convention rather than introducing `pluviah.`-qualified imports — mixing the two will break under one of the two run modes.

**Layered structure**: `dashboard.py` is the only Streamlit-aware orchestration layer — it holds all UI (`st.*` calls), page routing (one `elif pagina_selecionada == "..."` block per sidebar tab), and cross-page state via `st.session_state`. All hydrology/hydraulics math is kept in plain, Streamlit-independent functions in `data_handler.py`, `idf.py`, `chuvas_intensas.py`, `diagnosticos.py`, `tc.py`, `tc_metodos.py`, `racional.py`, `scs.py`, `risco.py`, `detencao.py`, `microdrenagem.py`, `referencias.py`, `manning.py`, `memoria.py`, `cenarios.py` and `exportar.py`, which is what makes those functions unit-testable in isolation (see `pluviah/tests/`). The one exception is `relatorio.py`, which imports `streamlit` directly (for `@st.cache_data` on `gerar_pdf_bytes`) even though it's otherwise a pure PDF-building module (subclasses `fpdf.FPDF`).

**Cross-tab data flow via `st.session_state`**: results computed on one dashboard page feed into later pages entirely through `session_state` keys (no other shared state mechanism). The sidebar menu is always visible (a published equation can be typed without loading a series). Tab order and keys:
0. "Início" (default page) → what the software does, how to start with or without data; `painel_carregar(chave)` (uploader + example button) is shared with "Série de Chuva". The menu is the `MENU` list of (label, icon) with "---" separators; `ir_para(pagina)` jumps to a page through `manual_select` (session key `ir_para`, menu key `menu_principal`). "Sobre" shows version (`config.VERSAO`), authors, INPI registration, license and citation.
1. "Série de Chuva" (formerly "Visão Geral") → loads `df` via `data_handler.load_data` (hourly or daily; `serie_diaria(df)` tells which), or the bundled example `dados/exemplo_A827_Bage_2007-2025.csv.gz` (`load_data` reads gzip).
2. "Curvas IDF" → annual maxima via `chuvas_intensas.maximas_anuais` (daily series: 1-day max × DAEE/CETESB coefficient; hourly series: clock-hour rolling max × Weiss fixed-interval factor n/(n − 1/8) when `corrigir_intervalo` — sidebar checkbox, session key `corrigir_intervalo`, default `CORRIGIR_INTERVALO_FIXO` — and 30 min = corrected 1 h × 0.74) + Gumbel/LP3/GEV fits → stores `idf_results` (the raw 8-tuple), `df_idf`, `gumbel_params_tuple`, `lp3_params_tuple`, `gev_params_tuple`, `params_gumbel`, `params_lp3`, `params_gev`, `duracao_idf_calculada`, `idf_selecao_anos` (minimum annual coverage, years used/excluded, `maximas_usadas` and the per-year coverage table; only years with coverage ≥ `COBERTURA_MINIMA_ANO`, default 90%, enter the fit), `grafico_path` (a temp PNG of the IDF chart drawn with Matplotlib by `relatorio.salvar_grafico_idf` — do not switch back to Plotly's `write_image`, which needs Kaleido plus a system browser). Also draws the probability plot (Weibull positions + optional bootstrap band, `idf.faixa_de_confianca`).
3. "Equação IDF" → stores `equacao_idf` (dict K, a, b, c, t_min, t_max, tr_min, tr_max, R2, erro_rel_max, origem, and `tabela` when fitted), either fitted by `chuvas_intensas.ajustar_equacao_idf` or typed by the user.
4. "Tempo de Concentração" → `tc_min`, `tc_metodo`, `tc_memoria`, `tc_alertas`; the "Comparar métodos" option stores `tc_comparacao` (18 formulas from `tc_metodos`, Silveira 2005 unified units: Tc h, A km², L km, S m/m).
5. "Chuva de Projeto" → from `equacao_idf` (duration defaults to `tc_min`) or from the param tuples (duration fixed to `duracao_idf_calculada`) → `chuva_proj_result`, `intensidade_proj_result`, `chuva_proj_tr`, `chuva_proj_duracao_min`, `chuva_proj_memoria`. The page also holds a stateless failure-risk calculator (`risco.py`: R = 1 − (1 − 1/TR)^n and its inverse) that works without a series.
6. "Hietograma" → `hietograma` (DataFrame), `hietograma_params`; needs `equacao_idf`.
7. "Vazão de Projeto" → reads `intensidade_proj_result` (or a typed intensity, radio `vazao_origem_i`), stores `q_projeto`, `vazao_C`, `vazao_A`, `vazao_memoria`; C and A inputs use widget keys `C_input` / `A_input` so the weighted-C helper (`racional.c_ponderado`) can fill them.
7b. "Hidrograma (SCS)" → `scs` (hiet, hid, res, params) from `scs.hidrograma`; can overwrite `q_projeto` with the peak.
8. "Condutos Circulares" / "Canais Abertos" → read `q_projeto` as the default. The conduit page stores `conduto_d_teorico`, `conduto_dn_mm`, `conduto_d_rec`, `conduto_Q_calc`, `conduto_V`, `conduto_razao_yD`, `conduto_dentro_criterio`, and removes all of them when no diameter satisfies the design, so a stale result never reaches the PDF. The channel page stores `canal_yn`, `canal_yc`, `canal_regime`, `canal_memoria`.
7c. "Sarjetas e Bocas de Lobo" → stateless (HEC-22 gutter equation and curb-inlet formula in `microdrenagem.py`).
8b. "Detenção" → `detencao` (curve, res, params) from `detencao.volume_curva_envelope`.
9. "Cenários" → `cenarios` = (parameter, DataFrame from `cenarios.tabela_cenarios`); needs `equacao_idf`.
9b. "Normas e Referências" (last menu item) → stateless; a second `option_menu` (key `submenu_normas`) appears in the sidebar below the main menu only on this page, with two subpages, "Normas e legislação" (NORMAS grouped by type in tabs) and "Tabelas de referência"; shows the tables in `referencias.py` (norms list and day-to-day design tables). Every table there carries its source; keep it that way and never add a value without a checked source.
10. "Relatório PDF" → enabled once anything was computed; assembles `dados_para_relatorio` (IDF section only when `df_idf` and `grafico_path` exist, plus `equacao`, `hietograma` and `memoria`) and passes it to `relatorio.gerar_pdf_bytes`.

Every page's calculation memory goes through `mostrar_memoria(linhas, etapa)`, which also stores it in `st.session_state["memoria"][etapa]` for the PDF; text built in `memoria.py` uses Unicode symbols and must go through `memoria.para_pdf` before reaching fpdf (latin-1 only). Table downloads use `exportar.csv_ptbr` / `exportar.excel`.

Because of this, changing a `session_state` key name in one page's block requires updating every downstream page that reads it, plus the `dados_para_relatorio` dict in the "Relatório PDF" block.

**IDF fitting and goodness of fit** (`idf.py`): `calculate_idf_curves(series, duration, trs_np, n_mc=N_MC_ADERENCIA)` returns an 8-tuple `(df_idf, params_gumbel, params_lp3, series, gumbel_params_tuple, lp3_params_tuple, params_gev, gev_params_tuple)` (all `None` except `series` when there are fewer than 5 years). Gumbel and GEV are fit by maximum likelihood; LP3 by moments of the log10 series. The GEV shape is reported as ξ, while SciPy's `genextreme` uses `c = -ξ` — convert at the boundary. Each `params_*` dict carries `ks_stat`, `ks_p`, `ad_stat`, `ad_p` from `_teste_aderencia`, which calls `scipy.stats.goodness_of_fit` with `fit_params` (statistic measured against PLUVIAH's own fit) and **without** `known_params`, so parameters are re-estimated on every Monte Carlo sample; sample count and seed are `N_MC_ADERENCIA` / `SEMENTE_ADERENCIA` in `config.py`. The default is 199 samples (p-value resolution 0.005), chosen so a full IDF fit with the three distributions stays under a minute in class; one call took ~3 min at 999 samples (the dashboard caches it), so tests must pass a small `n_mc` (see `N_MC_TESTE` in `test_idf.py`).

**Time of concentration** (`tc.py`): Giandotti is `Tc(h) = (4·√A + 1.5·L) / (0.8·√H)` with `H` = mean basin elevation minus outlet elevation (v1.0.0 had an incorrect formula without the square roots). `verificar_faixa_kirpich` / `verificar_faixa_giandotti` return a list of alert strings (empty when in range) against the `*_FAIXA_*` tuples in `config.py`; alerts are shown as warnings and never block the calculation.

**Circular conduit sizing** (`manning.py`): `dimensionar_conduto_circular(Q, n, S, diametros_mm, d_min_mm, criterio_yD)` returns `(dn_mm, q_capacidade)` for the smallest nominal diameter in `DIAMETROS_COMERCIAIS_CONCRETO_MM` that satisfies both full-section capacity ≥ Q and fill ratio y/D ≤ `criterio_yD` (`None` disables the second condition), or `(None, None)`. `diametro_teorico_circular` is the closed-form continuous minimum diameter, shown alongside the adopted DN. The velocity shown is for the design discharge at partial depth in the adopted DN, not the full-section velocity.

**Numerical solving pattern**: `manning.py`'s inverse hydraulic calculations (`y_normal`, `y_critico`, `b_para_Q`, and `razao_enchimento_conduto_circular` for the conduit fill ratio) are all root-finds of a closed-form forward function (`manning_Q`, `froude`) via the shared `bissecao` (bisection) helper — there's no `scipy.optimize` dependency for these paths. Any new "solve for X given Q" channel function should follow the same `def f(x): return forward_calc(...) - target; return bissecao(f, ...)` shape.

**Constants and lookups** (gravity, water density, Manning's n by material, commercial diameter series, Tc applicability ranges, Monte Carlo sample count and seed) (plus disaggregation coefficients, default durations and TRs) live in `config.py` as flat module-level constants/dicts — not a class or settings object.

**Two test roots**: `tests/test_imports.py` at repo root only smoke-tests that the `pluviah` namespace package imports; the real unit tests (one file per math module, using `pytest.approx` against hand-computed reference values) live in `pluviah/tests/`.
