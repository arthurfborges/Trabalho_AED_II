from estruturas.interfaces import ArvoreBInterface

# chave = dist_orbital, valor = corpo celeste
# t = grau minimo -> cada no tem no maximo 2t-1 chaves e no minimo t-1 (menos a raiz)

class NoB:
    def __init__(self, folha):
        self.chaves = []
        self.valores = []  # valores[i] = lista de corpos com a chave chaves[i] (pode ter mais de um com a mesma distancia)
        self.filhos = []
        self.folha = folha

class ArvoreB(ArvoreBInterface):
    def __init__(self, t=3):
        self.t = t
        self.raiz = NoB(True)
        self.n = 0
        self.splits = 0

    def posicao(self, no, chave):
        # primeira posicao com chave >= a procurada
        i = 0
        while i < len(no.chaves) and no.chaves[i] < chave:
            i += 1
        return i

    def achar(self, chave):
        atual = self.raiz
        while True:
            i = self.posicao(atual, chave)
            if i < len(atual.chaves) and atual.chaves[i] == chave:
                return atual, i
            if atual.folha:
                return None
            atual = atual.filhos[i]

    def buscar(self, chave):
        achado = self.achar(chave)
        if achado is None:
            return None
        no, i = achado
        return no.valores[i]

    def dividir(self, pai, i):
        # pai.filhos[i] esta cheio -> a chave do meio sobe pro pai e a metade da direita vira outro no
        t = self.t
        cheio = pai.filhos[i]
        novo = NoB(cheio.folha)

        for j in range(t, 2 * t - 1):
            novo.chaves.append(cheio.chaves[j])
            novo.valores.append(cheio.valores[j])
        if not cheio.folha:
            for j in range(t, 2 * t):
                novo.filhos.append(cheio.filhos[j])

        pai.chaves.insert(i, cheio.chaves[t - 1])
        pai.valores.insert(i, cheio.valores[t - 1])
        pai.filhos.insert(i + 1, novo)

        # o cheio fica so com a metade da esquerda
        while len(cheio.chaves) > t - 1:
            cheio.chaves.pop()
            cheio.valores.pop()
        if not cheio.folha:
            while len(cheio.filhos) > t:
                cheio.filhos.pop()

        self.splits += 1

    def inserir(self, chave, valor):
        if chave is None:
            return

        # chave ja existe -> so coloca o corpo na lista dela
        achado = self.achar(chave)
        if achado is not None:
            no, i = achado
            no.valores[i].append(valor)
            return

        # raiz cheia -> divide e cria uma raiz nova em cima (unico jeito da arvore crescer)
        if len(self.raiz.chaves) == 2 * self.t - 1:
            nova = NoB(False)
            nova.filhos.append(self.raiz)
            self.raiz = nova
            self.dividir(nova, 0)

        atual = self.raiz
        while not atual.folha:
            i = self.posicao(atual, chave)
            # filho cheio -> divide antes de descer
            if len(atual.filhos[i].chaves) == 2 * self.t - 1:
                self.dividir(atual, i)
                if chave > atual.chaves[i]:
                    i += 1
            atual = atual.filhos[i]

        i = self.posicao(atual, chave)
        atual.chaves.insert(i, chave)
        atual.valores.insert(i, [valor])
        self.n += 1

    def buscar_faixa(self, minimo, maximo):
        corpos = []
        if minimo > maximo:
            return corpos
        self.rec_faixa(self.raiz, minimo, maximo, corpos)
        return corpos

    def rec_faixa(self, no, minimo, maximo, corpos):
        i = self.posicao(no, minimo)  # pula as chaves menores que o minimo
        while i < len(no.chaves) and no.chaves[i] <= maximo:
            if not no.folha:
                self.rec_faixa(no.filhos[i], minimo, maximo, corpos)
            for c in no.valores[i]:
                corpos.append(c)
            i += 1
        # o ultimo filho ainda pode ter chaves dentro da faixa
        if not no.folha:
            self.rec_faixa(no.filhos[i], minimo, maximo, corpos)

    def remover(self, chave):
        pass

    def total_splits(self):
        return self.splits

    def altura(self):
        if self.n == 0:
            return 0
        h = 1
        atual = self.raiz
        while not atual.folha:
            atual = atual.filhos[0]
            h += 1
        return h
