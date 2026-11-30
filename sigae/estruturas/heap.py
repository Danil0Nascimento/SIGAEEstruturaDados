class HeapMinIndexado:
    def __init__(self, chave, nome="heap"):
        self._v = []
        self._chave = chave
        self.nome = nome
        self.trocas = 0

    def __len__(self):
        return len(self._v)

    def vazio(self):
        return not self._v

    def contem(self, item):
        p = getattr(item, "pos_heap", None)
        return p is not None and p < len(self._v) and self._v[p] is item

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

    def inserir(self, item):
        if self.contem(item):
            raise ValueError("item já está no heap (evita duplicação)")
        item.pos_heap = len(self._v)
        self._v.append(item)
        self._subir(item.pos_heap)

    def minimo(self):
        return self._v[0] if self._v else None

    def extrair_min(self):
        if not self._v:
            return None
        topo = self._v[0]
        self._remover_posicao(0)
        return topo

    def remover(self, item):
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
            self._descer(self._subir(i))

    def atualizar(self, item):
        if not self.contem(item):
            raise ValueError("item não está no heap")
        self._descer(self._subir(item.pos_heap))

    def ordenados(self):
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
        return list(self._v)

    def valida(self):
        for i, item in enumerate(self._v):
            assert item.pos_heap == i, f"{self.nome}: pos_heap inconsistente"
            for f in (2 * i + 1, 2 * i + 2):
                if f < len(self._v):
                    assert not self._menor(f, i), f"{self.nome}: propriedade de heap violada"
        return True

