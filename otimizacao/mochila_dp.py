import math
from grafos.rede import menor_caminho

KM_POR_UNIDADE = 100_000_000

LIMITE_LUAS = 10

CUSTO_BASE = 5

class Destino:
    def __init__(self, corpo, combustivel, orcamento, valor):
        self.corpo = corpo
        self.combustivel = combustivel      # inteiro (unidades)
        self.orcamento = orcamento          # inteiro (milhoes de creditos)
        self.valor = valor                  # potencial cientifico

    def __str__(self):
        return (f"{self.corpo.nome}: {self.combustivel} comb. | "
                f"{self.orcamento} cred. | potencial {self.valor:.2f}")


def custo_combustivel(distancia_km):
    return max(1, math.ceil(distancia_km / KM_POR_UNIDADE))


def custo_equipamento(corpo):
    return CUSTO_BASE + round((corpo.gravidade or 0) * 1.5)


def valor_cientifico(corpo):
    #mesma ideia do potencial do guloso da pare 1
    #mudança: numero de luas satura em LIMITE_LUAS 
    valor = min(corpo.num_luas, LIMITE_LUAS)
    if corpo.tipo == "Dwarf Planet":
        valor += 1
    valor += (corpo.gravidade or 0) * 0.1
    return valor


def montar_destinos(g, base="earth"):
    destinos = []
    for nome in g.nodes:
        if nome == base:
            continue
        achado = menor_caminho(g, base, nome)
        if achado is None:
            continue                     #destino inalcancavel pela rede
        caminho, distancia = achado
        destinos.append(Destino(
            corpo=g.nodes[nome]["corpo"],
            combustivel=custo_combustivel(distancia),
            orcamento=custo_equipamento(g.nodes[nome]["corpo"]),
            valor=valor_cientifico(g.nodes[nome]["corpo"]),
        ))
    return destinos


def planejar_com_pd(destinos, limite_comb, limite_orc):
    #dp[i][f][o] 
    #recorrencia:
    #dp[i][f][o] = max( dp[i-1][f][o],        nao leva
    #dp[i-1][f-comb_i][o-orc_i] + valor_i )   leva
    #caso base: dp[0][f][o] = 0                sem destino nenhum nao ganha
    n = len(destinos)
    dp = [[[0.0] * (limite_orc + 1) for _ in range(limite_comb + 1)]
          for _ in range(n + 1)]

    for i in range(1, n + 1):
        d = destinos[i - 1]
        for f in range(limite_comb + 1):
            for o in range(limite_orc + 1):
                sem_levar = dp[i - 1][f][o]
                if d.combustivel <= f and d.orcamento <= o:
                    levando = dp[i - 1][f - d.combustivel][o - d.orcamento] + d.valor
                    dp[i][f][o] = levando if levando > sem_levar else sem_levar
                else:
                    dp[i][f][o] = sem_levar

    escolhidos = []
    f, o = limite_comb, limite_orc
    for i in range(n, 0, -1):
        if dp[i][f][o] != dp[i - 1][f][o]:
            d = destinos[i - 1]
            escolhidos.append(d)
            f -= d.combustivel
            o -= d.orcamento
    escolhidos.reverse()

    usou_comb = sum(d.combustivel for d in escolhidos)
    usou_orc = sum(d.orcamento for d in escolhidos)
    return escolhidos, usou_comb, usou_orc, dp[n][limite_comb][limite_orc]
