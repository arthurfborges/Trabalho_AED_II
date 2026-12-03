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
        if self.achar(chave) is None:
            return False

        self.rec_remover(self.raiz, chave)
        self.n -= 1

        # raiz ficou sem chave -> o filho dela vira a raiz (unico jeito da arvore diminuir)
        if len(self.raiz.chaves) == 0 and not self.raiz.folha:
            self.raiz = self.raiz.filhos[0]
        return True

    def rec_remover(self, no, chave):
        # so desce pra um filho com pelo menos t chaves -> depois de tirar uma ele continua com o minimo
        t = self.t
        i = self.posicao(no, chave)

        if i < len(no.chaves) and no.chaves[i] == chave:
            if no.folha:
                # caso 1: esta na folha -> so tira
                no.chaves.pop(i)
                no.valores.pop(i)
            elif len(no.filhos[i].chaves) >= t:
                # caso 2a: troca pelo antecessor (maior chave da esquerda) e remove ele la de baixo
                ant = self.mais_a_direita(no.filhos[i])
                ultimo = len(ant.chaves) - 1
                no.chaves[i] = ant.chaves[ultimo]
                no.valores[i] = ant.valores[ultimo]
                self.rec_remover(no.filhos[i], no.chaves[i])
            elif len(no.filhos[i + 1].chaves) >= t:
                # caso 2b: troca pelo sucessor (menor chave da direita)
                suc = self.mais_a_esquerda(no.filhos[i + 1])
                no.chaves[i] = suc.chaves[0]
                no.valores[i] = suc.valores[0]
                self.rec_remover(no.filhos[i + 1], no.chaves[i])
            else:
                # caso 2c: os dois filhos estao no minimo -> junta os dois e remove de dentro
                self.juntar(no, i)
                self.rec_remover(no.filhos[i], chave)
        elif not no.folha:
            # caso 3: a chave esta mais embaixo -> se o filho estiver no minimo, completa ele antes de descer
            if len(no.filhos[i].chaves) == t - 1:
                i = self.completar_filho(no, i)
            self.rec_remover(no.filhos[i], chave)

    def mais_a_direita(self, no):
        while not no.folha:
            no = no.filhos[len(no.filhos) - 1]
        return no

    def mais_a_esquerda(self, no):
        while not no.folha:
            no = no.filhos[0]
        return no

    def completar_filho(self, no, i):
        # filho i esta com t-1 chaves -> pega emprestado de um irmao ou junta com ele
        # devolve a posicao do filho por onde continuar
        t = self.t
        if i > 0 and len(no.filhos[i - 1].chaves) >= t:
            self.emprestar_esquerda(no, i)
        elif i < len(no.filhos) - 1 and len(no.filhos[i + 1].chaves) >= t:
            self.emprestar_direita(no, i)
        elif i < len(no.filhos) - 1:
            self.juntar(no, i)
        else:
            # e o ultimo filho -> junta com o da esquerda
            self.juntar(no, i - 1)
            i -= 1
        return i

    def emprestar_esquerda(self, no, i):
        # chave do pai desce pro filho e a maior do irmao da esquerda sobe pro pai
        filho = no.filhos[i]
        irmao = no.filhos[i - 1]
        filho.chaves.insert(0, no.chaves[i - 1])
        filho.valores.insert(0, no.valores[i - 1])
        no.chaves[i - 1] = irmao.chaves.pop()
        no.valores[i - 1] = irmao.valores.pop()
        if not irmao.folha:
            filho.filhos.insert(0, irmao.filhos.pop())

    def emprestar_direita(self, no, i):
        # chave do pai desce pro filho e a menor do irmao da direita sobe pro pai
        filho = no.filhos[i]
        irmao = no.filhos[i + 1]
        filho.chaves.append(no.chaves[i])
        filho.valores.append(no.valores[i])
        no.chaves[i] = irmao.chaves.pop(0)
        no.valores[i] = irmao.valores.pop(0)
        if not irmao.folha:
            filho.filhos.append(irmao.filhos.pop(0))

    def juntar(self, no, i):
        # filho i + chave do pai + filho i+1 viram um no so
        esquerda = no.filhos[i]
        direita = no.filhos[i + 1]

        esquerda.chaves.append(no.chaves.pop(i))
        esquerda.valores.append(no.valores.pop(i))
        for j in range(len(direita.chaves)):
            esquerda.chaves.append(direita.chaves[j])
            esquerda.valores.append(direita.valores[j])
        for j in range(len(direita.filhos)):
            esquerda.filhos.append(direita.filhos[j])

        no.filhos.pop(i + 1)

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
