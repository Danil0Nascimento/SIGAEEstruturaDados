class No:
    __slots__ = ("chave", "valor", "esquerda", "direita")

    def __init__(self, chave, valor):
        self.chave = chave
        self.valor = valor
        self.esquerda = None
        self.direita = None


class ArvoreBinariaBusca:
    def __init__(self):
        self.raiz = None
        self._tamanho = 0
        self.comparacoes = 0

    def __len__(self):
        return self._tamanho

    def inserir(self, chave, valor):
        if self.raiz is None:
            self.raiz = No(chave, valor)
            self._tamanho += 1
            return
        atual = self.raiz
        while True:
            self.comparacoes += 1
            if chave == atual.chave:
                atual.valor = valor
                return
            if chave < atual.chave:
                if atual.esquerda is None:
                    atual.esquerda = No(chave, valor)
                    break
                atual = atual.esquerda
            else:
                if atual.direita is None:
                    atual.direita = No(chave, valor)
                    break
                atual = atual.direita
        self._tamanho += 1

    def buscar(self, chave):
        atual = self.raiz
        while atual is not None:
            self.comparacoes += 1
            if chave == atual.chave:
                return atual.valor
            atual = atual.esquerda if chave < atual.chave else atual.direita
        return None

    def altura(self):
        if self.raiz is None:
            return -1
        nivel, h = [self.raiz], -1
        while nivel:
            h += 1
            prox = []
            for no in nivel:
                if no.esquerda is not None:
                    prox.append(no.esquerda)
                if no.direita is not None:
                    prox.append(no.direita)
            nivel = prox
        return h

