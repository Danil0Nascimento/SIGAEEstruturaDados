"""
Árvore Rubro-Negra (implementação própria, baseada na Aula RN 1).

Uso no SIGAE: ÍNDICE POR IDENTIFICADOR (pacientes/atendimentos e médicos).
    chave = ID (inteiro)  ->  valor = registro (objeto Paciente ou Medico)

Por que Rubro-Negra aqui?
    - Os IDs são gerados em ordem crescente (1, 2, 3, ...). Numa BST comum isso é o
      PIOR CASO: a árvore degenera em lista e a busca vira O(n).
    - A Rubro-Negra garante altura <= 2*log2(n+1), logo busca/inserção O(log n)
      mesmo com entradas totalmente ordenadas.
    - Comparada à AVL, faz menos rotações na inserção (no máximo 2 por inserção)
      e o índice por ID é dominado por inserções (todo cadastro gera um ID).
    - Registros nunca são apagados do índice (cancelar = mudar situação), por isso
      não implementamos a remoção da RN: a estrutura só precisa de
      inserir / buscar / percorrer em ordem.

Convenções (iguais às da aula):
    - Folhas NIL são representadas por None e são sempre NEGRAS.
    - Cada nó guarda: chave, valor, cor, esq, dir e pai.
"""

RUBRO = "RUBRO"
NEGRO = "NEGRO"


class NoRN:
    __slots__ = ("chave", "valor", "cor", "esq", "dir", "pai")

    def __init__(self, chave, valor):
        self.chave = chave
        self.valor = valor
        self.cor = RUBRO          # todo nó novo nasce RUBRO
        self.esq = None
        self.dir = None
        self.pai = None


def _cor(no):
    """A cor de uma folha NIL (None) é sempre NEGRA (Propriedade 3)."""
    return NEGRO if no is None else no.cor


class ArvoreRubroNegra:
    def __init__(self):
        self.raiz = None
        self._tamanho = 0
        self.rotacoes = 0          # contador didático (evidência nos testes)

    def __len__(self):
        return self._tamanho

    # ------------------------------------------------------------------ busca
    def buscar(self, chave):
        """Busca iterativa de ABB: O(log n) garantido pela altura da RN."""
        atual = self.raiz
        while atual is not None:
            if chave == atual.chave:
                return atual.valor
            atual = atual.esq if chave < atual.chave else atual.dir
        return None

    def contem(self, chave):
        return self.buscar(chave) is not None

    # --------------------------------------------------------------- rotações
    def _rotacao_esquerda(self, x):
        y = x.dir
        x.dir = y.esq
        if y.esq is not None:
            y.esq.pai = x
        y.pai = x.pai
        if x.pai is None:
            self.raiz = y
        elif x is x.pai.esq:
            x.pai.esq = y
        else:
            x.pai.dir = y
        y.esq = x
        x.pai = y
        self.rotacoes += 1

    def _rotacao_direita(self, y):
        x = y.esq
        y.esq = x.dir
        if x.dir is not None:
            x.dir.pai = y
        x.pai = y.pai
        if y.pai is None:
            self.raiz = x
        elif y is y.pai.dir:
            y.pai.dir = x
        else:
            y.pai.esq = x
        x.dir = y
        y.pai = x
        self.rotacoes += 1

    # ---------------------------------------------------------------- inserção
    def inserir(self, chave, valor):
        """
        1) Insere como numa ABB comum (nó novo RUBRO).
        2) Corrige as propriedades (recoloração / rotações).
        Se a chave já existir, apenas atualiza o valor (sem duplicar).
        """
        pai = None
        atual = self.raiz
        while atual is not None:
            pai = atual
            if chave == atual.chave:
                atual.valor = valor
                return
            atual = atual.esq if chave < atual.chave else atual.dir

        novo = NoRN(chave, valor)
        novo.pai = pai
        if pai is None:
            self.raiz = novo
        elif chave < pai.chave:
            pai.esq = novo
        else:
            pai.dir = novo
        self._tamanho += 1
        self._corrigir_insercao(novo)

    def _corrigir_insercao(self, z):
        # Enquanto houver dois rubros seguidos (violação da Propriedade 4)
        while z.pai is not None and z.pai.cor == RUBRO:
            avo = z.pai.pai
            if z.pai is avo.esq:
                tio = avo.dir
                if _cor(tio) == RUBRO:
                    # Caso 1: tio RUBRO -> recoloração e sobe para o avô
                    z.pai.cor = NEGRO
                    tio.cor = NEGRO
                    avo.cor = RUBRO
                    z = avo
                else:
                    if z is z.pai.dir:
                        # Caso 2: tio NEGRO e z em "cotovelo" -> rotação no pai
                        z = z.pai
                        self._rotacao_esquerda(z)
                    # Caso 3: tio NEGRO e z em "linha reta" -> recolore e gira avô
                    z.pai.cor = NEGRO
                    avo.cor = RUBRO
                    self._rotacao_direita(avo)
            else:  # espelho: pai é filho direito do avô
                tio = avo.esq
                if _cor(tio) == RUBRO:
                    z.pai.cor = NEGRO
                    tio.cor = NEGRO
                    avo.cor = RUBRO
                    z = avo
                else:
                    if z is z.pai.esq:
                        z = z.pai
                        self._rotacao_direita(z)
                    z.pai.cor = NEGRO
                    avo.cor = RUBRO
                    self._rotacao_esquerda(avo)
        self.raiz.cor = NEGRO   # Propriedade 2: raiz sempre NEGRA

    # --------------------------------------------------------------- percursos
    def em_ordem(self):
        """Percurso em-ordem ITERATIVO (gera os valores em ordem de chave)."""
        pilha = []
        atual = self.raiz
        while pilha or atual is not None:
            while atual is not None:
                pilha.append(atual)
                atual = atual.esq
            atual = pilha.pop()
            yield atual.valor
            atual = atual.dir

    def altura(self):
        """Altura em número de arestas (árvore vazia = -1). Iterativo (BFS)."""
        if self.raiz is None:
            return -1
        nivel, h = [self.raiz], -1
        while nivel:
            h += 1
            prox = []
            for no in nivel:
                if no.esq is not None:
                    prox.append(no.esq)
                if no.dir is not None:
                    prox.append(no.dir)
            nivel = prox
        return h

    # ------------------------------------------------------------- validação
    def valida(self):
        """
        Verifica ordenação de ABB e as propriedades 2, 4 e 5 da Rubro-Negra.
        Retorna a altura-negra; lança AssertionError se algo estiver errado.
        """
        if self.raiz is None:
            return 0
        assert self.raiz.cor == NEGRO, "raiz deve ser NEGRA"
        assert self.raiz.pai is None

        def verifica(no, minimo, maximo):
            if no is None:
                return 1  # NIL conta como negro
            assert (minimo is None or no.chave > minimo) and \
                   (maximo is None or no.chave < maximo), "ordem de ABB violada"
            if no.cor == RUBRO:
                assert _cor(no.esq) == NEGRO and _cor(no.dir) == NEGRO, \
                    "nó RUBRO com filho RUBRO"
            for filho in (no.esq, no.dir):
                if filho is not None:
                    assert filho.pai is no, "ponteiro PAI inconsistente"
            he = verifica(no.esq, minimo, no.chave)
            hd = verifica(no.dir, no.chave, maximo)
            assert he == hd, "altura-negra diferente entre caminhos"
            return he + (1 if no.cor == NEGRO else 0)

        return verifica(self.raiz, None, None)

    def para_desenho(self, limite_niveis=5):
        """Estrutura aninhada para visualização na página /estruturas."""
        def conv(no, nivel):
            if no is None or nivel > limite_niveis:
                return None
            return {"chave": no.chave, "cor": no.cor,
                    "esq": conv(no.esq, nivel + 1), "dir": conv(no.dir, nivel + 1),
                    "corte": nivel == limite_niveis and (no.esq or no.dir) is not None}
        return conv(self.raiz, 0)
