import networkx as nx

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