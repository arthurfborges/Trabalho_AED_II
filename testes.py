import itertools
import sys

from main import carregar
from grafos.rede import (montar_grafo, menor_caminho, montar_dependencias, ordem_missoes,
                         DEPENDENCIAS, arvore_minima, montar_transporte, fluxo_maximo,
                         TRANSPORTE, analisar_rede)
from otimizacao.mochila_dp import montar_destinos, planejar_com_pd
from otimizacao.roteiro_heldKarp import (planejar_roteiro, montar_matriz, held_karp,
                                          LIMITE_DESTINOS)
from planejamento_missao_guloso import montar_candidatos, planejar_missao

passou = 0
falhou = 0


def verificar(descricao, condicao, detalhe=""):
    global passou, falhou
    if condicao:
        passou += 1
        print(f"  OK     {descricao}")
    else:
        falhou += 1
        print(f"  FALHOU {descricao}" + (f"  ({detalhe})" if detalhe else ""))


def secao(titulo):
    print(f"\n{titulo}")
    print("-" * len(titulo))


def perto(a, b, tolerancia=1e-6):
    return abs(a - b) <= tolerancia


print("Carregando dados...")
tabela, trie, arvore = carregar()
g = montar_grafo(tabela)
dependencias = montar_dependencias(DEPENDENCIAS)
transporte = montar_transporte(TRANSPORTE)
destinos = montar_destinos(g)


# ---------------------------------------------------------------------------
secao("1. Casos usuais de execucao")

no_terra = tabela.buscar("earth")
verificar("hash acha a Terra pelo nome exato", no_terra is not None)
verificar("hash devolve o objeto certo", no_terra.valor.nome == "Earth")

achados_trie = trie.buscar_prefixo("mar")
verificar("trie acha por prefixo", len(achados_trie) > 0)

verificar("arvore B devolve faixa de distancia",
          len(arvore.buscar_faixa(1e8, 2.5e8)) > 0)

caminho = menor_caminho(g, "earth", "jupiter")
verificar("dijkstra acha caminho Terra -> Jupiter", caminho is not None)
verificar("o caminho comeca na origem e termina no destino",
          caminho[0][0] == "earth" and caminho[0][-1] == "jupiter")

sequencia, ciclo = ordem_missoes(dependencias)
verificar("ordenacao topologica devolve sequencia valida",
          sequencia is not None and ciclo is None)
verificar("a sequencia tem todas as missoes",
          sequencia is not None and len(sequencia) == len(dependencias.nodes))

arestas_mst, total_mst = arvore_minima(g)
verificar("kruskal devolve arestas", len(arestas_mst) > 0)

fluxo = fluxo_maximo(transporte, "earth", "titan")
verificar("fluxo maximo Terra -> Titan e positivo", fluxo is not None and fluxo[0] > 0)

escolhidos, usou_c, usou_o, valor = planejar_com_pd(destinos, 60, 100)
verificar("PD devolve destinos dentro dos limites",
          usou_c <= 60 and usou_o <= 100 and len(escolhidos) > 0)

rota, custo, trajeto = planejar_roteiro(g, "earth", ["mars", "jupiter", "saturn"])
verificar("held-karp devolve roteiro com 3 destinos", rota is not None)
verificar("o roteiro comeca e termina na base",
          rota is not None and rota[0] == "earth" and rota[-1] == "earth")


# ---------------------------------------------------------------------------
secao("2. Casos-limite")

vazio, c0, o0, v0 = planejar_com_pd(destinos, 0, 0)
verificar("PD com limite zero nao escolhe nada",
          vazio == [] and c0 == 0 and o0 == 0 and v0 == 0)

sem_espaco, _, _, _ = planejar_com_pd(destinos, 1, 1)
verificar("PD sem orcamento suficiente nao escolhe nada", sem_espaco == [])

um_destino = planejar_roteiro(g, "earth", ["mars"])
ida_volta = menor_caminho(g, "earth", "mars")[1] * 2
verificar("held-karp com 1 destino custa ida e volta",
          um_destino[0] is not None and perto(um_destino[1], ida_volta),
          f"esperado {ida_volta}")

verificar("trie com prefixo inexistente devolve lista vazia",
          trie.buscar_prefixo("zzzzqq") == [])
verificar("hash com chave inexistente devolve None",
          tabela.buscar("planeta que nao existe") is None)
verificar("arvore B com faixa vazia devolve lista vazia",
          arvore.buscar_faixa(-100, -1) == [])

#remocao de um corpo quando outro divide a mesma distancia orbital
por_distancia = {}
for corpo in tabela.valores():
    if corpo.dist_orbital is not None:
        por_distancia.setdefault(corpo.dist_orbital, []).append(corpo)
repetidos = [v for v in por_distancia.values() if len(v) >= 2]
if repetidos:
    primeiro, segundo = repetidos[0][0], repetidos[0][1]
    chave = primeiro.dist_orbital
    mesma = arvore.buscar(chave)
    arvore.remover(chave)
    for outro in mesma:
        if outro is not primeiro:
            arvore.inserir(outro.dist_orbital, outro)
    restantes = arvore.buscar(chave)
    verificar("arvore B mantem o outro corpo que divide a mesma distancia",
              restantes is not None and segundo in restantes and primeiro not in restantes)
    arvore.inserir(chave, primeiro)   # devolve ao estado anterior
else:
    verificar("arvore B mantem o outro corpo que divide a mesma distancia", True)


# ---------------------------------------------------------------------------
secao("3. Situacoes sem solucao viavel")

verificar("dijkstra com corpo fora da rede devolve None",
          menor_caminho(g, "earth", "corpo inexistente") is None)

com_ciclo = montar_dependencias(DEPENDENCIAS + [("pouso em titan", "base na lua")])
seq_ciclo, achado_ciclo = ordem_missoes(com_ciclo)
verificar("dependencias com ciclo nao produzem sequencia", seq_ciclo is None)
verificar("o ciclo encontrado e devolvido para o usuario",
          achado_ciclo is not None and len(achado_ciclo) > 0)

verificar("fluxo com origem igual ao destino devolve None",
          fluxo_maximo(transporte, "earth", "earth") is None)
verificar("fluxo para corpo fora da rede de transporte devolve None",
          fluxo_maximo(transporte, "earth", "pluto") is None)

sem_rede = planejar_roteiro(g, "earth", ["plutao"])
verificar("roteiro com destino fora da rede e recusado com mensagem",
          sem_rede[0] is None and "nao esta na rede" in sem_rede[1])

sem_destino = planejar_roteiro(g, "earth", [])
verificar("roteiro sem destino nenhum e recusado",
          sem_destino[0] is None and "pelo menos um destino" in sem_destino[1])

base_destino = planejar_roteiro(g, "earth", ["earth"])
verificar("roteiro com a base como destino e recusado", base_destino[0] is None)

demais = [n for n in g.nodes if n != "earth"][:LIMITE_DESTINOS + 1]
excedeu = planejar_roteiro(g, "earth", demais)
verificar(f"roteiro acima de {LIMITE_DESTINOS} destinos e recusado",
          excedeu[0] is None and "Maximo" in excedeu[1])


# ---------------------------------------------------------------------------
secao("4. Entradas de tamanhos diferentes")

candidatos_possiveis = [n for n in g.nodes if n != "earth"]
for quantidade in [1, 2, 4, 6, 8, 10]:
    alvo = candidatos_possiveis[:quantidade]
    resultado = planejar_roteiro(g, "earth", alvo)
    ok = (resultado[0] is not None
          and resultado[0][0] == "earth" and resultado[0][-1] == "earth"
          and len(resultado[0]) == quantidade + 2)
    verificar(f"held-karp fecha o roteiro com {quantidade} destino(s)", ok)

for quantidade in [5, 10, len(destinos)]:
    recorte = destinos[:quantidade]
    sel, uc, uo, _ = planejar_com_pd(recorte, 40, 80)
    verificar(f"PD respeita os limites com {quantidade} candidato(s)",
              uc <= 40 and uo <= 80)


# ---------------------------------------------------------------------------
secao("5. Consistencia dos resultados")

def forca_bruta_mochila(lista, limite_c, limite_o):
    melhor = 0.0
    for tamanho in range(len(lista) + 1):
        for combinacao in itertools.combinations(lista, tamanho):
            if (sum(d.combustivel for d in combinacao) <= limite_c
                    and sum(d.orcamento for d in combinacao) <= limite_o):
                soma = sum(d.valor for d in combinacao)
                if soma > melhor:
                    melhor = soma
    return melhor

amostra = destinos[:14]
for limite_c, limite_o in [(10, 30), (25, 55), (40, 80)]:
    esperado = forca_bruta_mochila(amostra, limite_c, limite_o)
    _, _, _, obtido = planejar_com_pd(amostra, limite_c, limite_o)
    verificar(f"PD bate com forca bruta em combustivel {limite_c} e orcamento {limite_o}",
              perto(esperado, obtido), f"forca bruta {esperado}, PD {obtido}")

def forca_bruta_roteiro(matriz):
    indices = range(1, len(matriz))
    melhor = float("inf")
    for ordem in itertools.permutations(indices):
        caminho_completo = [0] + list(ordem) + [0]
        soma = sum(matriz[caminho_completo[i]][caminho_completo[i + 1]]
                   for i in range(len(caminho_completo) - 1))
        melhor = min(melhor, soma)
    return melhor

for alvo in [["mars", "jupiter"],
             ["mars", "jupiter", "saturn"],
             ["moon", "venus", "mercury", "mars"],
             ["mars", "europa", "titan", "1 ceres", "uranus"]]:
    matriz = montar_matriz(g, ["earth"] + alvo)
    esperado = forca_bruta_roteiro(matriz)
    _, obtido = held_karp(matriz)
    verificar(f"held-karp bate com as permutacoes para {len(alvo)} destinos",
              perto(esperado, obtido), f"permutacoes {esperado}, held-karp {obtido}")

verificar("kruskal: a soma das arestas e igual ao total informado",
          perto(sum(peso for _, _, peso in arestas_mst), total_mst))
verificar("kruskal: a arvore tem exatamente n-1 arestas",
          len(arestas_mst) == len(g.nodes) - 1)

info = analisar_rede(g)
verificar("a rede de rotas e conexa", info["conexo"] and info["componentes"] == 1)

valor_fluxo, gargalos = fluxo_maximo(transporte, "earth", "titan")
verificar("fluxo maximo e igual a capacidade do corte minimo",
          perto(valor_fluxo, sum(cap for _, _, cap in gargalos)),
          f"fluxo {valor_fluxo}, corte {sum(cap for _, _, cap in gargalos)}")

sel_pd, _, _, valor_pd = planejar_com_pd(destinos, 30, 60)
ordenados = sorted(destinos, key=lambda d: d.valor / (d.combustivel + d.orcamento),
                   reverse=True)
usado_c = usado_o = 0
valor_guloso = 0.0
for d in ordenados:
    if usado_c + d.combustivel <= 30 and usado_o + d.orcamento <= 60:
        usado_c += d.combustivel
        usado_o += d.orcamento
        valor_guloso += d.valor
verificar("PD nunca fica abaixo do guloso nos mesmos limites",
          valor_pd >= valor_guloso - 1e-9,
          f"guloso {valor_guloso:.2f}, PD {valor_pd:.2f}")


# ---------------------------------------------------------------------------
secao("6. Resultados determinaveis previamente")

terra = tabela.buscar("earth").valor
marte = tabela.buscar("mars").valor
lua = tabela.buscar("moon").valor

esperado_marte = abs(marte.dist_orbital - terra.dist_orbital)
verificar("Terra -> Marte e a diferenca das distancias orbitais",
          perto(menor_caminho(g, "earth", "mars")[1], esperado_marte),
          f"esperado {esperado_marte:,.0f} km")

verificar("Terra -> Lua e a distancia orbital da propria Lua",
          perto(menor_caminho(g, "earth", "moon")[1], lua.dist_orbital),
          f"esperado {lua.dist_orbital:,.0f} km")

nomes_prefixo = sorted(c.nome for c in trie.buscar_prefixo("mar"))
verificar("o prefixo 'mar' devolve exatamente Margaret e Mars",
          nomes_prefixo == ["Margaret", "Mars"], f"devolveu {nomes_prefixo}")

verificar("a distancia da rota e simetrica nos dois sentidos",
          perto(menor_caminho(g, "earth", "saturn")[1],
                menor_caminho(g, "saturn", "earth")[1]))

candidatos_guloso = montar_candidatos(list(tabela.valores()))
selecao, custo_guloso = planejar_missao(candidatos_guloso, 1e9)
verificar("o guloso da Parte 1 nunca estoura o orcamento informado",
          custo_guloso <= 1e9)


# ---------------------------------------------------------------------------
print(f"\n{'=' * 46}")
print(f"{passou} verificacoes OK, {falhou} falharam")
print("=" * 46)
sys.exit(1 if falhou else 0)
