"""
Árvore AVL (implementação própria, baseada na Aula 3).

Uso no SIGAE: ORGANIZAÇÃO POR CHEGADA.
    chave = (horario_chegada, id)  ->  valor = Paciente

Por que AVL aqui?
    - Pacientes podem ser registrados FORA de ordem cronológica (ex.: registro
      tardio de quem chegou antes). Uma lista encadeada exigiria O(n) para
      inserir na posição correta; a AVL insere em O(log n).
    - Precisamos de REMOÇÃO (correção do horário de chegada = remover + reinserir)
      e de PERCURSO CRONOLÓGICO (em-ordem), ambos naturais em árvore de busca.
    - A chave composta (horário, id) torna cada chave única: dois pacientes no
      mesmo horário não colidem e o desempate fica igual ao da fila (menor ID).
    - A AVL é mais rigidamente balanceada que a Rubro-Negra (altura <= 1,44 log n),
      o que favorece os percursos e buscas frequentes do histórico/painel.

Convenções da aula: FB = altura(dir) - altura(esq); folha tem altura 1 aqui
(altura(None) = 0) para simplificar o cálculo.
"""


class NoAVL:
    __slots__ = ("chave", "valor", "esquerda", "direita", "altura")

    def __init__(self, chave, valor):
        self.chave = chave
        self.valor = valor
        self.esquerda = None
        self.direita = None
        self.altura = 1


def _alt(no):
    return 0 if no is None else no.altura


class ArvoreAVL:
    def __init__(self):
        self.raiz = None
        self._tamanho = 0
        self.rotacoes = 0

    def __len__(self):
        return self._tamanho

    # ---------------------------------------------------------- utilitários
    def _atualiza_altura(self, no):
        no.altura = 1 + max(_alt(no.esquerda), _alt(no.direita))

    def _fb(self, no):
        return _alt(no.direita) - _alt(no.esquerda)

    def _rotacao_direita(self, y):
        x = y.esquerda
        y.esquerda = x.direita
        x.direita = y
        self._atualiza_altura(y)
        self._atualiza_altura(x)
        self.rotacoes += 1
        return x

    def _rotacao_esquerda(self, x):
        y = x.direita
        x.direita = y.esquerda
        y.esquerda = x
        self._atualiza_altura(x)
        self._atualiza_altura(y)
        self.rotacoes += 1
        return y

    def _balancear(self, no):
        self._atualiza_altura(no)
        fb = self._fb(no)
        if fb < -1:                                  # pesado à esquerda
            if self._fb(no.esquerda) > 0:            # caso LR
                no.esquerda = self._rotacao_esquerda(no.esquerda)
            return self._rotacao_direita(no)         # caso LL
        if fb > 1:                                   # pesado à direita
            if self._fb(no.direita) < 0:             # caso RL
                no.direita = self._rotacao_direita(no.direita)
            return self._rotacao_esquerda(no)        # caso RR
        return no

    # --------------------------------------------------------------- busca
    def buscar(self, chave):
        atual = self.raiz
        while atual is not None:
            if chave == atual.chave:
                return atual.valor
            atual = atual.esquerda if chave < atual.chave else atual.direita
        return None

    # ------------------------------------------------------------ inserção
    def inserir(self, chave, valor):
        self.raiz = self._inserir(self.raiz, chave, valor)

    def _inserir(self, no, chave, valor):
        if no is None:
            self._tamanho += 1
            return NoAVL(chave, valor)
        if chave < no.chave:
            no.esquerda = self._inserir(no.esquerda, chave, valor)
        elif chave > no.chave:
            no.direita = self._inserir(no.direita, chave, valor)
        else:
            no.valor = valor          # chave já existe: atualiza, não duplica
            return no
        return self._balancear(no)

    # ------------------------------------------------------------- remoção
    def remover(self, chave):
        """Remove a chave; retorna True se removeu."""
        tamanho_antes = self._tamanho
        self.raiz = self._remover(self.raiz, chave)
        return self._tamanho < tamanho_antes

    def _remover(self, no, chave):
        if no is None:
            return None
        if chave < no.chave:
            no.esquerda = self._remover(no.esquerda, chave)
        elif chave > no.chave:
            no.direita = self._remover(no.direita, chave)
        else:
            # Os 3 casos da BST (Aula 2)
            if no.esquerda is None or no.direita is None:
                self._tamanho -= 1
                return no.esquerda if no.esquerda is not None else no.direita
            # dois filhos: substitui pelo sucessor (menor da subárvore direita)
            suc = no.direita
            while suc.esquerda is not None:
                suc = suc.esquerda
            no.chave, no.valor = suc.chave, suc.valor
            no.direita = self._remover(no.direita, suc.chave)
        return self._balancear(no)

    # ----------------------------------------------------------- percursos
    def em_ordem(self):
        """Percurso em-ordem iterativo: ordem cronológica de chegada."""
        pilha = []
        atual = self.raiz
        while pilha or atual is not None:
            while atual is not None:
                pilha.append(atual)
                atual = atual.esquerda
            atual = pilha.pop()
            yield atual.valor
            atual = atual.direita

    def altura(self):
        """Altura em arestas (vazia = -1), para comparar com a RN/BST."""
        return _alt(self.raiz) - 1

    # ----------------------------------------------------------- validação
    def valida(self):
        def verifica(no, minimo, maximo):
            if no is None:
                return 0
            assert (minimo is None or no.chave > minimo) and \
                   (maximo is None or no.chave < maximo), "ordem violada"
            he = verifica(no.esquerda, minimo, no.chave)
            hd = verifica(no.direita, no.chave, maximo)
            assert abs(hd - he) <= 1, "FB fora de {-1,0,+1}"
            assert no.altura == 1 + max(he, hd), "altura armazenada incorreta"
            return no.altura
        verifica(self.raiz, None, None)
        return True

    def para_desenho(self, limite_niveis=5):
        def conv(no, nivel):
            if no is None or nivel > limite_niveis:
                return None
            return {"chave": no.chave, "fb": self._fb(no),
                    "esq": conv(no.esquerda, nivel + 1),
                    "dir": conv(no.direita, nivel + 1),
                    "corte": nivel == limite_niveis and
                             (no.esquerda or no.direita) is not None}
        return conv(self.raiz, 0)
