# idf.py

import pandas as pd
import numpy as np
from scipy.stats import gumbel_r, pearson3, genextreme, goodness_of_fit
from config import N_MC_ADERENCIA, SEMENTE_ADERENCIA, N_MIN_GEV

def _teste_aderencia(dist, dados, params_ajustados, n_mc):
    """
    Testes de aderencia K-S e Anderson-Darling por Monte Carlo (scipy.stats.goodness_of_fit).

    A estatistica dos dados e calculada contra a distribuicao ajustada (params_ajustados).
    Em cada amostra simulada os parametros sao reestimados, de modo que o p-valor leva em
    conta que eles foram estimados na propria amostra (sem isso o p-valor sai otimista).
    A semente e fixa (config.SEMENTE_ADERENCIA) para o resultado ser reprodutivel.
    """
    resultado = {}
    for estatistica in ("ks", "ad"):
        res = goodness_of_fit(
            dist, dados, fit_params=params_ajustados, guessed_params=params_ajustados,
            statistic=estatistica, n_mc_samples=n_mc, rng=SEMENTE_ADERENCIA
        )
        resultado[f"{estatistica}_stat"] = res.statistic
        resultado[f"{estatistica}_p"] = res.pvalue
    return resultado

def _passo_horas(indice):
    """
    Intervalo de registro da serie, em horas: o menor intervalo positivo entre registros
    (falhas so aumentam os intervalos, entao o menor e o passo do registrador).
    Retorna 1 h se nao der para inferir.
    """
    if len(indice) < 2:
        return 1.0
    difs = pd.Series(indice).diff().dropna()
    difs = difs[difs > pd.Timedelta(0)]
    return difs.min() / pd.Timedelta(hours=1) if len(difs) else 1.0

def calculate_annual_maxima(df, duration):
    """
    Calcula as maximas anuais para uma dada duracao (em horas).

    A janela movel e de tempo de relogio ("{duration}h"), nao de numero de linhas: quando a
    serie tem falhas (horas ausentes ou NaN), uma janela nunca junta registros separados pela
    falha. So entram janelas completas, isto e, com todos os registros esperados para a
    duracao, de acordo com o intervalo de registro da serie.
    """
    chuva = df["precipitacao"]
    n_esperado = max(1, int(round(duration / _passo_horas(chuva.index))))
    janela = chuva.rolling(f"{duration}h")
    accumulated = janela.sum().where(janela.count() >= n_esperado)
    annual_maxima = accumulated.groupby(chuva.index.year).max().dropna()
    return annual_maxima

def cobertura_anual(df):
    """
    Percentual de registros com dado em cada ano civil, em relacao ao total esperado
    para o ano inteiro com o intervalo de registro da serie (em geral 1 h).
    Anos incompletos no inicio ou no fim da serie aparecem com cobertura baixa.
    """
    chuva = df["precipitacao"].dropna()
    if chuva.empty:
        return pd.Series(dtype=float)
    passo = pd.Timedelta(hours=_passo_horas(chuva.index))
    contagem = chuva.groupby(chuva.index.year).count()
    esperado = pd.Series(
        [(pd.Timestamp(a + 1, 1, 1) - pd.Timestamp(a, 1, 1)) / passo for a in contagem.index],
        index=contagem.index,
    )
    return (contagem / esperado * 100).clip(upper=100.0)

def selecionar_anos(maximas, cobertura, cobertura_minima):
    """
    Separa as maximas anuais em (usadas, excluidas) pelo criterio de cobertura minima (%).
    Anos sem informacao de cobertura sao excluidos.
    """
    cob = cobertura.reindex(maximas.index)
    usar = cob >= cobertura_minima
    return maximas[usar], maximas[~usar]

def _ajustar_gev(dados, mu_gumbel, beta_gumbel):
    """
    Ajuste da GEV por maxima verossimilhanca a partir de mais de um ponto de partida.

    O otimizador do SciPy, partindo do chute padrao, as vezes para longe do maximo da
    verossimilhanca e devolve uma forma absurda (ex.: xi ~ 7, com quantis de milhoes de mm).
    Por isso o ajuste e feito tambem a partir da Gumbel ajustada (c = 0) e fica o resultado
    de maior log-verossimilhanca. Retorna (c, loc, scale) na convencao do SciPy (c = -xi).
    """
    candidatos = [genextreme.fit(dados)]
    try:
        candidatos.append(genextreme.fit(dados, 0.0, loc=mu_gumbel, scale=beta_gumbel))
    except Exception:
        pass

    def log_verossimilhanca(params):
        c, loc, scale = params
        valor = genextreme.logpdf(dados, c, loc=loc, scale=scale).sum()
        return valor if np.isfinite(valor) else -np.inf

    return max(candidatos, key=log_verossimilhanca)

def aviso_gev_serie_curta(n_anos, params_gev, n_min=N_MIN_GEV, simbolo_xi="ξ"):
    """
    Texto de aviso quando a GEV foi ajustada com menos de n_min anos (None se nao ha aviso).
    Com series curtas a forma (xi) e mal determinada e os quantis de TR alto podem ser irreais.
    """
    if not params_gev or n_anos is None or n_anos >= n_min:
        return None
    return (
        f"A GEV foi ajustada com {n_anos} anos (menos de {n_min}). Com séries curtas o parâmetro de "
        f"forma ({simbolo_xi} = {params_gev['xi']:.3f}) é pouco confiável e os quantis para períodos de retorno "
        "altos podem ficar irreais. Compare com Gumbel e Log-Pearson III antes de adotar a GEV."
    )

def calculate_idf_curves(series, duration, trs_np, n_mc=N_MC_ADERENCIA):
    """
    Ajusta as distribuicoes Gumbel, Log-Pearson III e GEV e retorna os parametros.
    n_mc e o numero de amostras de Monte Carlo dos testes de aderencia.
    """
    if len(series) < 5:
        return None, None, None, series, None, None, None, None

    # --- Gumbel ---
    mu_g, beta_g = gumbel_r.fit(series.values)
    aderencia_gumbel = _teste_aderencia(gumbel_r, series.values, {"loc": mu_g, "scale": beta_g}, n_mc)
    intensities_gumbel = [gumbel_r.ppf(1 - 1/tr, loc=mu_g, scale=beta_g) for tr in trs_np]
    
    # --- Log-Pearson III ---
    # Garante que nao haja valores <= 0 para o log
    dados_log = np.log10(series.values[series.values > 0])
    skew = pd.Series(dados_log).skew()
    mean_log = np.mean(dados_log)
    std_log = np.std(dados_log, ddof=1)
    lp3_dist = pearson3(skew, loc=mean_log, scale=std_log)
    intensities_lp3 = [10 ** lp3_dist.ppf(1 - 1/tr) for tr in trs_np]

    # Aderencia em escala log10, o espaco onde a LP3 foi ajustada
    aderencia_lp3 = _teste_aderencia(
        pearson3, dados_log, {"skew": skew, "loc": mean_log, "scale": std_log}, n_mc
    )

    # --- GEV (Generalizada de Valores Extremos) ---
    # Ajuste por maxima verossimilhanca. O SciPy usa o parametro de forma c = -xi;
    # aqui se reporta xi (convencao usual em hidrologia): xi > 0 cauda pesada (Frechet),
    # xi = 0 Gumbel, xi < 0 cauda limitada (Weibull).
    c_gev, loc_gev, scale_gev = _ajustar_gev(series.values, mu_g, beta_g)
    intensities_gev = [genextreme.ppf(1 - 1/tr, c_gev, loc=loc_gev, scale=scale_gev) for tr in trs_np]
    aderencia_gev = _teste_aderencia(
        genextreme, series.values, {"c": c_gev, "loc": loc_gev, "scale": scale_gev}, n_mc
    )

    df_idf = pd.DataFrame({
        "TR (anos)": trs_np,
        f"Gumbel_{duration}h (mm)": intensities_gumbel,
        f"LP3_{duration}h (mm)": intensities_lp3,
        f"GEV_{duration}h (mm)": intensities_gev,
        f"Intensidade_Gumbel_{duration}h (mm/h)": np.array(intensities_gumbel) / duration,
        f"Intensidade_LP3_{duration}h (mm/h)": np.array(intensities_lp3) / duration,
        f"Intensidade_GEV_{duration}h (mm/h)": np.array(intensities_gev) / duration
    })
    
    params_gumbel = {
        "mu": mu_g, "beta": beta_g, **aderencia_gumbel
    }
    params_lp3 = {
        "mean_log": mean_log, "std_log": std_log, "skew": skew, **aderencia_lp3
    }
    
    gumbel_params_tuple = (mu_g, beta_g)
    lp3_params_tuple = (mean_log, std_log, skew)

    params_gev = {
        "xi": -c_gev, "loc": loc_gev, "scale": scale_gev, **aderencia_gev
    }
    gev_params_tuple = (-c_gev, loc_gev, scale_gev)

    return (df_idf, params_gumbel, params_lp3, series, gumbel_params_tuple, lp3_params_tuple,
            params_gev, gev_params_tuple)

def calcular_chuva_projeto(tr, metodo, gumbel_params, lp3_params, gev_params=None):
    """Calcula a precipitacao de projeto a partir dos parametros ajustados."""
    if metodo == "Gumbel":
        if not gumbel_params:
            raise ValueError("Parametros Gumbel nao fornecidos.")
        mu, beta = gumbel_params
        return gumbel_r.ppf(1 - 1 / float(tr), loc=mu, scale=beta)
    
    elif metodo == "Log-Pearson III":
        if not lp3_params:
            raise ValueError("Parametros Log-Pearson III nao fornecidos.")
        mean_log, std_log, skew = lp3_params
        dist_lp3 = pearson3(skew, loc=mean_log, scale=std_log)
        return 10 ** dist_lp3.ppf(1 - 1 / float(tr))
    
    elif metodo == "GEV":
        if not gev_params:
            raise ValueError("Parametros GEV nao fornecidos.")
        xi, loc, scale = gev_params
        return genextreme.ppf(1 - 1 / float(tr), -xi, loc=loc, scale=scale)

    raise ValueError(f"Metodo de calculo '{metodo}' invalido.")


# =============================================================================
# Funções de apoio ao ensino: ajuste isolado, posições de plotagem e incerteza
# =============================================================================
DISTRIBUICOES = ("Gumbel", "Log-Pearson III", "GEV")


def ajustar_distribuicao(nome, dados):
    """
    Ajusta uma distribuição às máximas anuais, pelo mesmo método de calculate_idf_curves,
    e devolve os parâmetros no formato aceito por calcular_chuva_projeto:
    Gumbel (mu, beta); Log-Pearson III (média, desvio-padrão, assimetria de log10 P);
    GEV (xi, loc, scale).
    """
    dados = np.asarray(dados, dtype=float)
    mu_g, beta_g = gumbel_r.fit(dados)
    if nome == "Gumbel":
        return (mu_g, beta_g)
    if nome == "Log-Pearson III":
        dados_log = np.log10(dados[dados > 0])
        return (np.mean(dados_log), np.std(dados_log, ddof=1), pd.Series(dados_log).skew())
    if nome == "GEV":
        c, loc, scale = _ajustar_gev(dados, mu_g, beta_g)
        return (-c, loc, scale)
    raise ValueError(f"Distribuição '{nome}' inválida.")


def quantil(nome, params, tr):
    """Precipitação (mm) de período de retorno tr para a distribuição e os parâmetros dados."""
    return calcular_chuva_projeto(
        tr, nome,
        gumbel_params=params if nome == "Gumbel" else None,
        lp3_params=params if nome == "Log-Pearson III" else None,
        gev_params=params if nome == "GEV" else None,
    )


def posicoes_de_plotagem(maximas):
    """
    Máximas anuais em ordem decrescente com o período de retorno empírico pela fórmula
    de Weibull, TR = (n + 1) / m, em que m é a ordem (1 = maior valor) e n o número de anos.
    É o que se marca no papel de probabilidade para comparar com a distribuição ajustada.
    """
    valores = np.sort(np.asarray(maximas, dtype=float))[::-1]
    n = len(valores)
    m = np.arange(1, n + 1)
    tr = (n + 1) / m
    return pd.DataFrame({
        "Ordem (m)": m,
        "Precipitação (mm)": valores,
        "Probabilidade de excedência": m / (n + 1),
        "TR empírico (anos)": tr,
    })


def faixa_de_confianca(nome, dados, trs, nivel=0.90, n_boot=200, semente=SEMENTE_ADERENCIA):
    """
    Faixa de confiança dos quantis por bootstrap paramétrico: simula n_boot amostras do
    mesmo tamanho a partir da distribuição ajustada, reajusta cada uma pelo mesmo método
    e toma os percentis (1 - nivel)/2 e (1 + nivel)/2 dos quantis obtidos.
    Mostra quanto o quantil de cada TR poderia variar só pelo tamanho da amostra.
    Retorna (inferior, superior) como arrays alinhados a trs.
    """
    dados = np.asarray(dados, dtype=float)
    n = len(dados)
    params = ajustar_distribuicao(nome, dados)
    rng = np.random.default_rng(semente)
    if nome == "Gumbel":
        amostras = gumbel_r.rvs(loc=params[0], scale=params[1], size=(n_boot, n), random_state=rng)
    elif nome == "Log-Pearson III":
        m, s, g = params
        amostras = 10 ** pearson3.rvs(g, loc=m, scale=s, size=(n_boot, n), random_state=rng)
    else:
        xi, loc, scale = params
        amostras = genextreme.rvs(-xi, loc=loc, scale=scale, size=(n_boot, n), random_state=rng)

    quantis = []
    for amostra in amostras:
        try:
            p = ajustar_distribuicao(nome, amostra)
            q = [quantil(nome, p, tr) for tr in trs]
            if np.all(np.isfinite(q)):
                quantis.append(q)
        except Exception:
            continue
    quantis = np.array(quantis)
    alfa = (1 - nivel) / 2
    return np.quantile(quantis, alfa, axis=0), np.quantile(quantis, 1 - alfa, axis=0)
