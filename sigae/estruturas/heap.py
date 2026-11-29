"""
Heap Binário de Mínimo INDEXADO (implementação própria, sem heapq).

Uso no SIGAE (duas instâncias):
  1) FILA DE PRIORIDADE DOS PACIENTES
       chave = (risco, horario_chegada, id)
       -> menor risco numérico (1 = Emergência) sai primeiro;
          empate: menor horário de chegada; depois menor ID.
  2) DISTRIBUIÇÃO DE MÉDICOS (somente os DISPONÍVEIS ficam no heap)
       chave = (consultas_concluidas, ordem_da_ultima_atribuicao, id)
       -> menor carga; empate: há mais tempo sem receber paciente
          (ordem 0 = nunca recebeu); depois menor ID.

"Indexado" significa que cada item guarda sua posição no vetor do heap
(atributo `pos_heap`). Com isso conseguimos, em O(log n):
    - remover um item qualquer (cancelamento, médico ficou indisponível);
    - atualizar a chave de um item (reclassificação de risco).
Sem o índice, achar o item exigiria busca linear O(n).

Representação: vetor (lista Python) onde o filho esquerdo de i é 2i+1,
o direito 2i+2 e o pai (i-1)//2. A lista é só o "array" de armazenamento;
toda a lógica de heap (subir/descer) é nossa.
"""


class HeapMinIndexado:
    def __init__(self, chave, nome="heap"):
        self._v = []
        self._chave = chave        # função item -> tupla comparável
        self.nome = nome
        self.trocas = 0            # contador didático

    def __len__(self):
        return len(self._v)

    def vazio(self):
        return not self._v

    def contem(self, item):
        p = getattr(item, "pos_heap", None)
        return p is not None and p < len(self._v) and self._v[p] is item

    # ---------------------------------------------------------- internos
    def _menor(self, i, j):
        return self._chave(self._v[i]) < self._chave(self._v[j])

    def _troca(self, i, j):
        v = self._v
        v[i], v[j] = v[j], v[i]
        v[i].pos_heap = i
        v[j].pos_heap = j
        self.trocas += 1

    def _subir(self, i):
        while i > 0:
            pai = (i - 1) // 2
            if self._menor(i, pai):
                self._troca(i, pai)
                i = pai
            else:
                break
        return i

    def _descer(self, i):
        n = len(self._v)
        while True:
            esq, dir_ = 2 * i + 1, 2 * i + 2
            menor = i
            if esq < n and self._menor(esq, menor):
                menor = esq
            if dir_ < n and self._menor(dir_, menor):
                menor = dir_
            if menor == i:
                return i
            self._troca(i, menor)
            i = menor

    # ---------------------------------------------------------- operações
    def inserir(self, item):
        """O(log n)"""
        if self.contem(item):
            raise ValueError("item já está no heap (evita duplicação)")
        item.pos_heap = len(self._v)
        self._v.append(item)
        self._subir(item.pos_heap)

    def minimo(self):
        """O(1) - consulta sem remover"""
        return self._v[0] if self._v else None

    def extrair_min(self):
        """O(log n)"""
        if not self._v:
            return None
        topo = self._v[0]
        self._remover_posicao(0)
        return topo

    def remover(self, item):
        """Remove item arbitrário em O(log n) graças ao índice pos_heap."""
        if not self.contem(item):
            raise ValueError("item não está no heap")
        self._remover_posicao(item.pos_heap)

    def _remover_posicao(self, i):
        ultimo = len(self._v) - 1
        item = self._v[i]
        if i != ultimo:
            self._troca(i, ultimo)
        self._v.pop()
        item.pos_heap = None
        if i < len(self._v):
            # o elemento que veio do fim pode precisar subir OU descer
            self._descer(self._subir(i))

    def atualizar(self, item):
        """Reposiciona o item após mudança de chave. O(log n)."""
        if not self.contem(item):
            raise ValueError("item não está no heap")
        self._descer(self._subir(item.pos_heap))

    # --------------------------------------------------------- consultas
    def ordenados(self):
        """
        Lista os itens na ordem em que SERIAM extraídos, sem alterar o heap.
        Faz um heapsort numa CÓPIA do vetor de chaves: O(n log n).
        """
        copia = [(self._chave(x), x) for x in self._v]
        resultado = []
        while copia:
            resultado.append(copia[0][1])
            fim = copia.pop()
            if copia:
                copia[0] = fim
                i, n = 0, len(copia)
                while True:
                    e, d, m = 2 * i + 1, 2 * i + 2, i
                    if e < n and copia[e][0] < copia[m][0]:
                        m = e
                    if d < n and copia[d][0] < copia[m][0]:
                        m = d
                    if m == i:
                        break
                    copia[i], copia[m] = copia[m], copia[i]
                    i = m
        return resultado

    def vetor(self):
        """Visão crua do vetor (para a página de estruturas)."""
        return list(self._v)

    def valida(self):
        for i, item in enumerate(self._v):
            assert item.pos_heap == i, f"{self.nome}: pos_heap inconsistente"
            for f in (2 * i + 1, 2 * i + 2):
                if f < len(self._v):
                    assert not self._menor(f, i), f"{self.nome}: propriedade de heap violada"
        return True
