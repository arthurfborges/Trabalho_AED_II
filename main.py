from estruturas.tabela_hash import tabelahash
from estruturas.trie import Trie
from estruturas.arvore_b import ArvoreB
from aquisicao.api_solar import obter_corpos
from modelos.corpoceleste import CorpoCeleste
from planejamento_missao_guloso import montar_candidatos, planejar_missao
from grafos.rede import (montar_grafo, menor_caminho, DEPENDENCIAS, montar_dependencias, ordem_missoes,
                         arvore_minima, TRANSPORTE, montar_transporte, fluxo_maximo, analisar_rede)
from otimizacao.mochila_dp import montar_destinos, planejar_com_pd
from otimizacao.roteiro_heldKarp import planejar_roteiro, LIMITE_DESTINOS

LIMITE_TABELA = 200

def carregar():
    corpos = [CorpoCeleste.from_api(d) for d in obter_corpos()]
    tabela = tabelahash()
    trie = Trie()
    arvore = ArvoreB()
    # o mesmo objeto vai pras 3 estruturas (cada uma guarda so uma referencia pra ele)
    for c in corpos:
        tabela.inserir(c.nome.lower(), c)
        trie.inserir(c.nome.lower(), c)
        arvore.inserir(c.dist_orbital, c)  # corpo sem distancia e ignorado pela arvore
    return tabela, trie, arvore


def metricas(t, arvore):
    print(f"Corpos na hash: {t.n} | Tamanho: {t.tam} | Rehashes: {t.rehashes}")
    print(f"Colisoes: {t.colisoes} | Load factor: {t.load_factor():.3f}")
    print(f"Arvore B (t={arvore.t}): {arvore.n} distancias | Altura: {arvore.altura()} | Splits: {arvore.total_splits()}")


def ler_numero(texto):
    valor = input(texto).strip()
    try:
        return float(valor)
    except ValueError:
        print("Valor invalido.")
        return None


def pesquisar_prefixo(trie):
    prefixo = input("Comeco do nome (ex: mar): ").strip().lower()
    achados = trie.buscar_prefixo(prefixo)
    for c in achados:
        print(" -", c)
    print(f"{len(achados)} resultado(s) | nos visitados na trie: {trie.nos_visitados()}")


def buscar_por_distancia(arvore):
    minimo = ler_numero("Distancia orbital minima (km): ")
    if minimo is None:
        return
    maximo = ler_numero("Distancia orbital maxima (km): ")
    if maximo is None:
        return
    if minimo > maximo:
        print("A minima precisa ser menor que a maxima.")
        return
    achados = arvore.buscar_faixa(minimo, maximo)
    for c in achados:
        centro = c.ao_redor_de if c.ao_redor_de else "Sol"
        print(f" - {c.nome}: {c.dist_orbital:,.0f} km (orbita: {centro})")
    print(f"{len(achados)} resultado(s)")


def remover_corpo(t, trie, arvore):
    nome = input("Nome exato do corpo a remover: ").strip().lower()
    no = t.buscar(nome)
    if no is None:
        print("Nao encontrado.")
        return
    c = no.valor

    t.remover(nome)
    trie.remover(nome)
    if c.dist_orbital is not None:
        # a arvore tira a distancia inteira -> se tinha outro corpo com a mesma distancia, coloca ele de volta
        mesma_distancia = arvore.buscar(c.dist_orbital)
        arvore.remover(c.dist_orbital)
        for outro in mesma_distancia:
            if outro is not c:
                arvore.inserir(outro.dist_orbital, outro)
    print(f"{c.nome} removido da hash, da trie e da arvore B.")


def consultar(t):
    nome = input("Nome exato (em ingles, ex: Earth): ").strip().lower()
    no = t.buscar(nome)
    if no is None:
        print("Nao encontrado.")
        return
    c = no.valor
    print(f"{c.nome} | tipo: {c.tipo} | massa: {c.massa} kg | gravidade: {c.gravidade} m/s2")
    print(f"raio: {c.raio} km | dist. orbital: {c.dist_orbital} km | orbita: {c.ao_redor_de}")
    print(f"temp. media: {c.temp_media} K | luas: {c.num_luas}")


def pesquisar(t):
    termo = input("Trecho do nome: ").strip().lower()
    achados = [c for c in t.valores() if termo in c.nome.lower()]
    for c in sorted(achados, key=lambda c: c.nome):
        print(" -", c)
    print(f"{len(achados)} resultado(s)")


def listar(t):
    tipo = input("Tipo (Planet, Moon, Asteroid, Comet, Dwarf Planet, Star): ").strip().lower()
    entrada = input("Gravidade minima (enter = sem filtro): ").strip()
    gmin = None
    if entrada:
        try:
            gmin = float(entrada)
        except ValueError:
            print("Valor invalido.")
            return
    achados = [c for c in t.valores()
               if c.tipo and c.tipo.lower() == tipo
               and (gmin is None or (c.gravidade or 0) >= gmin)]
    for c in sorted(achados, key=lambda c: c.nome):
        print(f" - {c.nome} (gravidade: {c.gravidade})")
    print(f"{len(achados)} resultado(s)")


def missao(t):
    orc = ler_numero("Orcamento de distancia total (km): ")
    if orc is None:
        return
    if orc <= 0:
        print("O orcamento precisa ser maior que zero.")
        return
    escolhidos, custo = planejar_missao(montar_candidatos(list(t.valores())), orc)
    for c in escolhidos:
        print(f" - {c.corpo.nome}: {c.distancia:,.0f} km | potencial: {c.potencial_cientifico:.2f} | razao: {c.razao():.3e}")
    print(f"{len(escolhidos)} destinos | Custo total: {custo:,.0f} km | Sobrou: {orc - custo:,.0f} km")

def comparar(t):
    a = t.buscar(input("Primeiro corpo: ").strip().lower())
    b = t.buscar(input("Segundo corpo: ").strip().lower())
    if a is None or b is None:
        print("Corpo nao encontrado.")
        return
    a, b = a.valor, b.valor
    print(f"{'':16}{a.nome:>20}{b.nome:>20}")
    for rotulo, attr in [("Tipo", "tipo"), ("Massa (kg)", "massa"),
                         ("Gravidade", "gravidade"), ("Raio (km)", "raio"),
                         ("Dist. orbital", "dist_orbital"),
                         ("Temp. media (K)", "temp_media"), ("Luas", "num_luas")]:
        print(f"{rotulo:16}{str(getattr(a, attr)):>20}{str(getattr(b, attr)):>20}")

def rotas(g):
    print("Corpos na rede:", ", ".join(g.nodes))
    origem = input("Origem: ").strip().lower()
    destino = input("Destino: ").strip().lower()
    achado = menor_caminho(g, origem, destino)
    if achado is None:
        print("Nao existe caminho (ou algum dos corpos nao esta na rede).")
        return
    caminho, total = achado
    print(" -> ".join(caminho))
    print(f"Distancia total: {total:,.0f} km")


def ordem(d):
    sequencia, ciclo = ordem_missoes(d)
    if sequencia is None:
        print("Tem ciclo nas dependencias, nao da pra ordenar:")
        for antes, depois in ciclo:
            print(f" - {antes} -> {depois}")
        return
    for i in range(len(sequencia)):
        print(f" {i + 1}. {sequencia[i]}")


def rede_minima(g):
    arestas, total = arvore_minima(g)
    for a, b, dist in arestas:
        print(f" - {a} - {b}: {dist:,.0f} km")
    print(f"{len(arestas)} rotas | Custo total: {total:,.0f} km")


def transferencia(d):
    print("Corpos na rede de transporte:", ", ".join(d.nodes))
    origem = input("Origem: ").strip().lower()
    destino = input("Destino: ").strip().lower()
    achado = fluxo_maximo(d, origem, destino)
    if achado is None:
        print("Origem ou destino invalido.")
        return
    valor, gargalos = achado
    print(f"Fluxo maximo: {valor} toneladas por janela")
    if valor == 0:
        print("Nao chega carga nenhuma nesse destino.")
        return
    print("Rotas que limitam o resultado:")
    for a, b, cap in gargalos:
        print(f" - {a} -> {b} (capacidade {cap})")


def analise(g):
    info = analisar_rede(g)
    print("Conexa:", "sim" if info["conexo"] else "nao", f"| Componentes: {info['componentes']}")
    print(f"Ciclos: {len(info['ciclos'])}")
    for ciclo in info["ciclos"]:
        print(" -", " -> ".join(ciclo))
    print("Graus:")
    for nome, grau in info["graus"]:
        print(f" - {nome}: {grau}")
    print("Corpos criticos (se sairem a rede se separa):", ", ".join(info["criticos"]))


def ler_inteiro(texto, maximo):
    valor = input(texto).strip()
    if not valor.isdigit():
        print("Informe um numero inteiro nao negativo.")
        return None
    numero = int(valor)
    if numero > maximo:
        print(f"Maximo de {maximo} (acima disso a tabela da PD fica grande demais).")
        return None
    return numero


def otimizar_recursos(g):
    destinos = montar_destinos(g)
    print(f"\n{len(destinos)} destinos candidatos (corpos da rede, partindo da Terra):")
    for d in sorted(destinos, key=lambda d: d.combustivel):
        print(" -", d)
    comb = ler_inteiro(f"\nCombustivel (1 unidade = 100 milhoes de km, max {LIMITE_TABELA}): ", LIMITE_TABELA)
    if comb is None:
        return
    orc = ler_inteiro(f"Orcamento (milhoes de creditos, max {LIMITE_TABELA}): ", LIMITE_TABELA)
    if orc is None:
        return
    escolhidos, usou_c, usou_o, valor = planejar_com_pd(destinos, comb, orc)
    if not escolhidos:
        print("Nenhum destino cabe nesses limites.")
        return
    print(f"\nMissao otima ({len(escolhidos)} destinos):")
    for d in escolhidos:
        print(" *", d)
    print(f"Combustivel: {usou_c}/{comb} | Orcamento: {usou_o}/{orc} | Potencial total: {valor:.2f}")


def roteiro(g):
    print("Corpos na rede:", ", ".join(g.nodes))
    base = input("Base de partida (ex: earth): ").strip().lower()
    entrada = input(f"Destinos separados por virgula (max {LIMITE_DESTINOS}): ").strip().lower()
    destinos = [d.strip() for d in entrada.split(",") if d.strip()]
    rota, custo, trajeto = planejar_roteiro(g, base, destinos)
    if rota is None:
        print(custo)  
        return
    print("\nOrdem de visita:", " -> ".join(rota))
    print(f"Custo total: {custo:,.0f} km")
    print("Trajeto real na rede:", " -> ".join(trajeto))

def menu_grafos(g, dependencias, transporte):
    while True:
        print("\n1-Menor caminho  2-Ordem das missoes  3-Rede de menor custo  4-Transferencia de carga  5-Analise da rede  0-Voltar")
        op = input("> ").strip()
        if op == "0":
            break
        if op == "1":
            rotas(g)
        elif op == "2":
            ordem(dependencias)
        elif op == "3":
            rede_minima(g)
        elif op == "4":
            transferencia(transporte)
        elif op == "5":
            analise(g)
        else:
            print("Opcao invalida.")


def main():
    t, trie, arvore = carregar()
    g = montar_grafo(t)
    dependencias = montar_dependencias(DEPENDENCIAS)
    transporte = montar_transporte(TRANSPORTE)
    metricas(t, arvore)
    acoes = {"1": consultar, "2": pesquisar, "3": listar, "4": missao, "6": comparar}
    while True:
        print("\n1-Consultar  2-Pesquisar por nome  3-Listar/filtrar  4-Planejar missao (guloso)  5-Metricas")
        print("6-Comparar corpos  7-Buscar por prefixo (trie)  8-Buscar por distancia (arvore B)  9-Remover corpo")
        print("10-Rotas (grafos)  11-Otimizar recursos (PD)  12-Roteiro multi-destino (Held-Karp)  0-Sair")
        op = input("> ").strip()
        if op == "0":
            break
        if op == "5":
            metricas(t, arvore)
        elif op == "7":
            pesquisar_prefixo(trie)
        elif op == "8":
            buscar_por_distancia(arvore)
        elif op == "9":
            remover_corpo(t, trie, arvore)
        elif op == "10":
            menu_grafos(g, dependencias, transporte)
        elif op == "11":
            otimizar_recursos(g)
        elif op == "12":
            roteiro(g)
        elif op in acoes:
            acoes[op](t)
        else:
            print("Opcao invalida.")


if __name__ == "__main__":
    main()
