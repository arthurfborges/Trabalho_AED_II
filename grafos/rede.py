import networkx as nx
from networkx.algorithms.flow import edmonds_karp

# corpos que entram no grafo de rotas
NOMES = [
    "sun",
    "mercury",
    "venus",
    "earth", "moon",
    "mars",
    "1 ceres",
    "jupiter", "io", "europa", "ganymede", "callisto",
    "saturn", "titan",
    "uranus",
    "neptune",
    "pluto",
    "136108 haumea",
    "136472 makemake",
    "136199 eris",
]

def montar_grafo(tabela):
    g = nx.Graph()
    for nome in NOMES:
        no = tabela.buscar(nome)
        if no is None:
            print(f"Corpo nao encontrado, ficou fora do grafo: {nome}")
            continue
        g.add_node(nome, corpo=no.valor)

    # separa quem orbita o sol (o proprio sol entra junto, com distancia 0) das luas
    do_sol = []
    luas = []
    for nome in g.nodes:
        c = g.nodes[nome]["corpo"]
        if c.ao_redor_de is None:
            do_sol.append(nome)
        else:
            luas.append(nome)

    # cada corpo liga com o proximo -> NOMES ja esta em ordem de distancia do sol
    for i in range(len(do_sol) - 1):
        ligar(g, do_sol[i], do_sol[i + 1])

    # cada lua liga com o planeta dela e com a proxima lua do mesmo planeta
    for i in range(len(luas)):
        lua = g.nodes[luas[i]]["corpo"]
        for nome in do_sol:
            if g.nodes[nome]["corpo"].id == lua.ao_redor_de:
                ligar(g, nome, luas[i])
        if i + 1 < len(luas):
            proxima = g.nodes[luas[i + 1]]["corpo"]
            if proxima.ao_redor_de == lua.ao_redor_de:
                ligar(g, luas[i], luas[i + 1])

    return g


def ligar(g, a, b):
    g.add_edge(a, b, weight=distancia(g.nodes[a]["corpo"], g.nodes[b]["corpo"]))


def distancia(a, b):
    # aproximacao: tudo numa reta, cada corpo na sua distancia do centro
    # lua e o planeta dela -> distancia orbital da lua
    if b.ao_redor_de == a.id:
        return b.dist_orbital
    if a.ao_redor_de == b.id:
        return a.dist_orbital
    # mesmo centro (dois planetas ou duas luas do mesmo planeta) -> diferenca das distancias
    return abs(a.dist_orbital - b.dist_orbital)

# -------------------------------------------------------------------------------------------
# 5.1 menor caminho (dijkstra)

def menor_caminho(g, origem, destino):
    # devolve (caminho, distancia) ou None se nao tiver caminho
    if origem not in g or destino not in g:
        return None
    if not nx.has_path(g, origem, destino):
        return None
    caminho = nx.dijkstra_path(g, origem, destino, weight="weight")
    total = nx.dijkstra_path_length(g, origem, destino, weight="weight")
    return caminho, total

# -------------------------------------------------------------------------------------------
# 5.2 ordem das missoes (ordenacao topologica)

# (antes, depois) -> a missao da esquerda precisa estar pronta antes da da direita
DEPENDENCIAS = [
    ("base na lua", "base em marte"),
    ("base na lua", "estacao em ceres"),
    ("base em marte", "estacao em ceres"),
    ("estacao em ceres", "sonda em jupiter"),
    ("sonda em jupiter", "pouso em europa"),
    ("sonda em jupiter", "pouso em ganymede"),
    ("sonda em jupiter", "sonda em saturno"),
    ("sonda em saturno", "pouso em titan"),
    ("pouso em ganymede", "pouso em titan"),
]

def montar_dependencias(pares):
    d = nx.DiGraph()
    for antes, depois in pares:
        d.add_edge(antes, depois)
    return d

def ordem_missoes(d):
    # devolve (ordem, None) se der certo ou (None, ciclo) se tiver ciclo
    if not nx.is_directed_acyclic_graph(d):
        ciclo = nx.find_cycle(d)
        return None, ciclo
    ordem = list(nx.topological_sort(d))
    return ordem, None

# -------------------------------------------------------------------------------------------
# 5.3 rede de menor custo (arvore geradora minima com kruskal)

def arvore_minima(g):
    # devolve a lista de arestas (a, b, distancia) e o custo total
    arvore = nx.minimum_spanning_tree(g, weight="weight", algorithm="kruskal")
    arestas = []
    total = 0
    for a, b, dados in arvore.edges(data=True):
        arestas.append((a, b, dados["weight"]))
        total += dados["weight"]
    return arestas, total

# -------------------------------------------------------------------------------------------
# 5.4 transferencia de recursos (fluxo maximo com edmonds-karp)

# (de, para, capacidade) -> toneladas de carga por janela de lancamento (valores definidos por nos)
TRANSPORTE = [
    ("earth", "moon", 50),
    ("earth", "mars", 30),
    ("moon", "mars", 20),
    ("mars", "1 ceres", 25),
    ("mars", "jupiter", 15),
    ("1 ceres", "jupiter", 20),
    ("jupiter", "europa", 10),
    ("jupiter", "ganymede", 25),
    ("europa", "ganymede", 8),
    ("jupiter", "saturn", 12),
    ("saturn", "titan", 12),
]

def montar_transporte(trios):
    d = nx.DiGraph()
    for de, para, capacidade in trios:
        d.add_edge(de, para, capacity=capacidade)
    return d

def fluxo_maximo(d, origem, destino):
    # devolve (valor, arestas que limitam) ou None se origem/destino nao existir
    if origem not in d or destino not in d or origem == destino:
        return None
    valor, particao = nx.minimum_cut(d, origem, destino, flow_func=edmonds_karp)
    lado_origem, lado_destino = particao
    # as arestas que limitam sao as que vao do lado da origem pro lado do destino (corte minimo)
    gargalos = []
    for a in lado_origem:
        for b in d.successors(a):
            if b in lado_destino:
                gargalos.append((a, b, d[a][b]["capacity"]))
    return valor, gargalos

# -------------------------------------------------------------------------------------------
# 5.5 analise da rede (ciclos, conectividade, componentes e graus)

def analisar_rede(g):
    info = {}
    info["ciclos"] = nx.cycle_basis(g)
    info["conexo"] = nx.is_connected(g)
    info["componentes"] = nx.number_connected_components(g)
    graus = []
    for nome in g.nodes:
        graus.append((nome, g.degree(nome)))
    info["graus"] = graus
    # corpo critico: se ele sair, a rede se separa
    info["criticos"] = list(nx.articulation_points(g))
    return info