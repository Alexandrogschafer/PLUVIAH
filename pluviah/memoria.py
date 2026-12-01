# memoria.py
"""
Memória de cálculo: cada função devolve uma lista de linhas de texto com a equação usada,
os valores substituídos e o resultado, para o usuário conferir o cálculo à mão.
As linhas usam símbolos Unicode; para_pdf() troca os que a fonte do PDF não tem.
"""
import math

from scipy.stats import pearson3


def num(x, casas=2):
    """Número no formato brasileiro (vírgula decimal, ponto nos milhares)."""
    texto = f"{x:,.{casas}f}"
    return texto.replace(",", "§").replace(".", ",").replace("§", ".")


def para_pdf(texto):
    """Troca símbolos fora do Latin-1 (fonte padrão do relatório PDF)."""
    trocas = {"√": "raiz", "ξ": "xi", "μ": "mu", "β": "beta", "σ": "sigma", "−": "-", "≤": "<=",
              "≥": ">=", "→": "->", "Δ": "Delta", "≈": "~", "ᵀ": "T", "θ": "theta", "π": "pi",
              "–": "-", "—": "-", "’": "'"}
    for a, b in trocas.items():
        texto = texto.replace(a, b)
    return texto.encode("latin-1", "replace").decode("latin-1")


# -----------------------------------------------------------------------------
# Chuva de projeto
# -----------------------------------------------------------------------------
def memoria_quantil(distribuicao, params, tr, duracao_h, p_mm):
    """Precipitação P(TR) pela distribuição ajustada e intensidade média i = P / D."""
    linhas = []
    F = 1 - 1 / tr
    if distribuicao == "Gumbel":
        mu, beta = params
        linhas += [
            "Distribuição de Gumbel: P = μ − β · ln[−ln(1 − 1/TR)]",
            f"P = {num(mu)} − {num(beta)} × ln[−ln(1 − 1/{num(tr, 0)})] = {num(p_mm)} mm",
        ]
    elif distribuicao == "Log-Pearson III":
        m, s, g = params
        kt = pearson3.ppf(F, g)
        linhas += [
            "Distribuição Log-Pearson III: log10 P = m + K_T · s",
            f"K_T = fator de frequência da Pearson III para assimetria g = {num(g, 3)} e "
            f"probabilidade de não excedência 1 − 1/TR = {num(F, 4)}: K_T = {num(kt, 4)}",
            f"log10 P = {num(m, 4)} + {num(kt, 4)} × {num(s, 4)} = {num(m + kt * s, 4)}",
            f"P = 10^{num(m + kt * s, 4)} = {num(p_mm)} mm",
        ]
    elif distribuicao == "GEV":
        xi, loc, scale = params
        y = -math.log(F)
        if abs(xi) > 1e-9:
            linhas += [
                "Distribuição GEV: P = μ + (σ/ξ) · {[−ln(1 − 1/TR)]^(−ξ) − 1}",
                f"P = {num(loc)} + ({num(scale)} / {num(xi, 3)}) × {{[{num(y, 4)}]^({num(-xi, 3)}) − 1}} = {num(p_mm)} mm",
            ]
        else:
            linhas += ["GEV com ξ = 0 (equivale à Gumbel): P = μ − σ · ln[−ln(1 − 1/TR)]",
                       f"P = {num(loc)} − {num(scale)} × ln({num(y, 4)}) = {num(p_mm)} mm"]
    linhas.append(f"Intensidade média: i = P / D = {num(p_mm)} / {num(duracao_h, 2)} h = {num(p_mm / duracao_h)} mm/h")
    return linhas


def memoria_equacao(K, a, b, c, tr, t_min, i_mm_h):
    """Intensidade pela equação de chuvas intensas e altura correspondente."""
    p = i_mm_h * t_min / 60.0
    return [
        "Equação de chuvas intensas: i = K · TR^a / (t + b)^c   (i em mm/h, TR em anos, t em min)",
        f"i = {num(K, 3)} × {num(tr, 0)}^{num(a, 4)} / ({num(t_min, 1)} + {num(b, 3)})^{num(c, 4)} = {num(i_mm_h)} mm/h",
        f"Altura de chuva: P = i · t / 60 = {num(i_mm_h)} × {num(t_min, 1)} / 60 = {num(p)} mm",
    ]


# -----------------------------------------------------------------------------
# Tempo de concentração e vazão
# -----------------------------------------------------------------------------
def memoria_kirpich(L_m, S, tc_min):
    return [
        "Kirpich (1940): tc = 0,0195 · L^0,77 · S^(−0,385)   (tc em min, L em m, S em m/m)",
        f"tc = 0,0195 × {num(L_m, 1)}^0,77 × {num(S, 4)}^(−0,385) = {num(tc_min)} min",
    ]


def memoria_giandotti(A_km2, L_km, H_m, tc_min):
    tc_h = tc_min / 60.0
    return [
        "Giandotti (1934): tc = (4 · √A + 1,5 · L) / (0,8 · √H)   (tc em h, A em km², L em km, H em m)",
        f"tc = (4 × √{num(A_km2, 3)} + 1,5 × {num(L_km, 3)}) / (0,8 × √{num(H_m, 1)}) = {num(tc_h, 3)} h = {num(tc_min)} min",
    ]


def memoria_racional(C, i_mm_h, A_ha, Q):
    return [
        "Método Racional: Q = C · i · A / 360   (Q em m³/s, i em mm/h, A em ha)",
        f"Q = {num(C)} × {num(i_mm_h)} × {num(A_ha)} / 360 = {num(Q, 3)} m³/s",
    ]


# -----------------------------------------------------------------------------
# Hidráulica
# -----------------------------------------------------------------------------
def memoria_conduto(Q, n, S, d_teorico_m, dn_mm, Q_cheia, razao_yD, A_molhada, V):
    d = dn_mm / 1000.0
    linhas = [
        "Diâmetro teórico (Manning, seção plena): D = [4^(5/3) · n · Q / (π · S^0,5)]^(3/8)",
        f"D = [4^(5/3) × {num(n, 3)} × {num(Q, 3)} / (π × {num(S, 4)}^0,5)]^(3/8) = {num(d_teorico_m, 3)} m",
        f"Capacidade do DN {dn_mm} a seção plena: Q = (1/n) · A · R^(2/3) · S^0,5, com A = π·D²/4 e R = D/4",
        f"Q = (1/{num(n, 3)}) × {num(math.pi * d * d / 4, 4)} × {num(d / 4, 4)}^(2/3) × {num(S, 4)}^0,5 = {num(Q_cheia, 3)} m³/s",
    ]
    if razao_yD is not None:
        linhas += [
            "Razão de enchimento: y/D tal que a vazão de Manning na seção parcialmente cheia "
            "seja igual a Q (resolvida pelo método da bisseção)",
            f"y/D = {num(razao_yD)}  →  área molhada = {num(A_molhada, 4)} m²",
            f"Velocidade na vazão de projeto: V = Q / A = {num(Q, 3)} / {num(A_molhada, 4)} = {num(V, 3)} m/s",
        ]
    return linhas


def memoria_canal(Q, b, z, S, n, yn, A, P, T, yc, Fr):
    R = A / P if P > 0 else 0.0
    V = Q / A if A > 0 else 0.0
    return [
        "Geometria (trapézio; retângulo com z = 0; triângulo com b = 0): "
        "A = y·(b + z·y), P = b + 2·y·√(1 + z²), T = b + 2·z·y",
        f"Profundidade normal (Manning resolvido por bisseção): yn = {num(yn, 3)} m",
        f"A = {num(A, 4)} m², P = {num(P, 4)} m, R = A/P = {num(R, 4)} m, T = {num(T, 4)} m",
        f"Verificação: Q = (1/{num(n, 3)}) × {num(A, 4)} × {num(R, 4)}^(2/3) × {num(S, 4)}^0,5 = {num(Q, 3)} m³/s",
        f"Velocidade: V = Q / A = {num(V, 3)} m/s",
        f"Número de Froude: Fr = V / √(g · A/T) = {num(Fr, 3)}  →  "
        f"{'subcrítico (Fr < 1)' if Fr < 1 else 'supercrítico (Fr > 1)'}",
        f"Profundidade crítica (Fr = 1): yc = {num(yc, 3)} m",
    ]
