def calcular_vazao_racional(C, i_mm_h, A_ha):
    """Calcula a vazao de projeto pelo Metodo Racional. Retorna Q em m³/s."""
    if C <= 0 or i_mm_h <= 0 or A_ha <= 0:
        return 0.0
    # Fator de conversao 360 para (mm/h * ha) -> m³/s
    return (C * i_mm_h * A_ha) / 360.0


# Valores típicos de C para o Método Racional (faixas usuais em textos de hidrologia; reproduzidas
# em TxDOT, Hydraulic Design Manual, Tabela 4-10). O usuário escolhe o valor dentro da faixa.
C_REFERENCIA = [
    ("Ruas: asfalto", 0.85, 0.95),
    ("Ruas: concreto", 0.90, 0.95),
    ("Ruas: paralelepípedo ou tijolo", 0.70, 0.85),
    ("Passeios e acessos", 0.75, 0.95),
    ("Telhados", 0.75, 0.95),
    ("Gramados, solo arenoso, plano (2%)", 0.05, 0.10),
    ("Gramados, solo arenoso, médio (2–7%)", 0.10, 0.15),
    ("Gramados, solo arenoso, íngreme (> 7%)", 0.15, 0.20),
    ("Gramados, solo argiloso, plano (2%)", 0.13, 0.17),
    ("Gramados, solo argiloso, médio (2–7%)", 0.18, 0.22),
    ("Gramados, solo argiloso, íngreme (> 7%)", 0.25, 0.35),
    ("Parques e cemitérios", 0.10, 0.25),
    ("Residencial unifamiliar", 0.30, 0.50),
    ("Comercial, centro", 0.70, 0.95),
    ("Industrial leve", 0.30, 0.80),
    ("Industrial pesado", 0.60, 0.90),
]


def c_ponderado(areas, coeficientes):
    """C médio ponderado pela área: C = Σ(Cᵢ·Aᵢ) / ΣAᵢ."""
    areas = [float(a) for a in areas]
    total = sum(areas)
    if total <= 0:
        raise ValueError("A soma das áreas deve ser positiva.")
    return sum(c * a for c, a in zip(coeficientes, areas)) / total
