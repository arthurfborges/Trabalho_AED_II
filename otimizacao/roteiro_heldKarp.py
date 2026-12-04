from grafos.rede import menor_caminho

LIMITE_DESTINOS = 12

INFINITO = float("inf")


def montar_matriz(g, pontos):
    n = len(pontos)
    matriz = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            achado = menor_caminho(g, pontos[i], pontos[j])
            if achado is None:
                return None
            matriz[i][j] = achado[1]
    return matriz


def held_karp(matriz):
    n = len(matriz)
    if n == 1:
        return [0], 0.0
    if n == 2:
        return [0, 1, 0], matriz[0][1] + matriz[1][0]

    m = n - 1 #quantidade de destinos (sem a base)
    total_mascaras = 1 << m        

    dp = [[INFINITO] * m for _ in range(total_mascaras)]
    pai = [[-1] * m for _ in range(total_mascaras)]

    #caso base: sai da base e direto p destino j
    for j in range(m):
        dp[1 << j][j] = matriz[0][j + 1]

    for mascara in range(total_mascaras):
        for j in range(m):
            if not (mascara >> j) & 1:      
                continue
            if dp[mascara][j] == INFINITO:  
                continue
            for k in range(m):
                if (mascara >> k) & 1:       
                    continue
                nova = mascara | (1 << k)
                custo = dp[mascara][j] + matriz[j + 1][k + 1]
                if custo < dp[nova][k]:
                    dp[nova][k] = custo
                    pai[nova][k] = j

    completa = total_mascaras - 1
    melhor = INFINITO
    ultimo = -1
    for j in range(m):
        if dp[completa][j] == INFINITO:
            continue
        custo = dp[completa][j] + matriz[j + 1][0]
        if custo < melhor:
            melhor = custo
            ultimo = j

    if ultimo == -1:
        return None

    ordem = []
    mascara = completa
    j = ultimo
    while j != -1:
        ordem.append(j + 1)
        anterior = pai[mascara][j]
        mascara ^= (1 << j)
        j = anterior
    ordem.reverse()
    return [0] + ordem + [0], melhor


def planejar_roteiro(g, base, destinos):
    if base not in g:
        return None, f"A base '{base}' nao esta na rede.", None
    unicos = []
    for d in destinos:
        if d == base:
            return None, "A base nao pode ser tambem um destino.", None
        if d not in g:
            return None, f"'{d}' nao esta na rede.", None
        if d not in unicos:
            unicos.append(d)
    if len(unicos) == 0:
        return None, "Informe pelo menos um destino.", None
    if len(unicos) > LIMITE_DESTINOS:
        return None, f"Maximo de {LIMITE_DESTINOS} destinos (sao {len(unicos)}).", None

    pontos = [base] + unicos
    matriz = montar_matriz(g, pontos)
    if matriz is None:
        return None, "Algum destino nao tem caminho ate os outros.", None

    resultado = held_karp(matriz)
    if resultado is None:
        return None, "Nao existe roteiro fechado com esses destinos.", None
    ordem, custo = resultado

    roteiro = [pontos[i] for i in ordem]
    return roteiro, custo, expandir(g, roteiro)


def expandir(g, roteiro):
    trajeto = [roteiro[0]]
    for i in range(len(roteiro) - 1):
        achado = menor_caminho(g, roteiro[i], roteiro[i + 1])
        if achado is None:
            continue
        trajeto.extend(achado[0][1:])
    return trajeto