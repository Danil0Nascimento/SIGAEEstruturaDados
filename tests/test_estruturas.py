"""Testes unitários das estruturas implementadas pela equipe."""

import random

import pytest

from sigae.estruturas import (ArvoreAVL, ArvoreBinariaBusca, ArvoreRubroNegra,
                              HeapMinIndexado)


class Item:
    def __init__(self, k):
        self.k = k
        self.pos_heap = None


# ------------------------------------------------------------- Rubro-Negra
def test_rn_insercao_busca_e_propriedades():
    rn = ArvoreRubroNegra()
    chaves = random.Random(1).sample(range(10_000), 2_000)
    for c in chaves:
        rn.inserir(c, f"v{c}")
        assert rn.raiz.cor == "NEGRO"
    rn.valida()
    assert len(rn) == 2_000
    for c in chaves:
        assert rn.buscar(c) == f"v{c}"
    assert rn.buscar(-1) is None
    assert [v for v in rn.em_ordem()] == [f"v{c}" for c in sorted(chaves)]


def test_rn_chave_repetida_nao_duplica():
    rn = ArvoreRubroNegra()
    rn.inserir(5, "a")
    rn.inserir(5, "b")
    assert len(rn) == 1 and rn.buscar(5) == "b"


def test_rn_casos_da_aula():
    # 10, 20, 30 -> caso 3 (linha reta) com rotação à esquerda
    rn = ArvoreRubroNegra()
    for c in (10, 20, 30):
        rn.inserir(c, c)
    assert rn.raiz.chave == 20 and rn.raiz.cor == "NEGRO"
    assert rn.raiz.esq.cor == "RUBRO" and rn.raiz.dir.cor == "RUBRO"
    # inserir 15 -> tio rubro: caso 1 (recoloração)
    rn.inserir(15, 15)
    assert rn.raiz.esq.cor == "NEGRO" and rn.raiz.dir.cor == "NEGRO"
    rn.valida()


# --------------------------------------------------------------------- AVL
def test_avl_rotacoes_ll_rr_lr_rl():
    for seq, raiz in [((30, 20, 10), 20), ((10, 20, 30), 20),
                      ((30, 10, 20), 20), ((10, 30, 20), 20)]:
        a = ArvoreAVL()
        for c in seq:
            a.inserir(c, c)
        assert a.raiz.chave == raiz, seq
        a.valida()


def test_avl_insercao_remocao_aleatoria():
    rnd = random.Random(7)
    a = ArvoreAVL()
    presentes = set()
    for _ in range(3_000):
        c = rnd.randint(0, 800)
        if rnd.random() < 0.6:
            a.inserir(c, c)
            presentes.add(c)
        else:
            assert a.remover(c) == (c in presentes)
            presentes.discard(c)
        assert len(a) == len(presentes)
    a.valida()
    assert list(a.em_ordem()) == sorted(presentes)


def test_avl_chave_composta_ordem_cronologica():
    a = ArvoreAVL()
    a.inserir(("2026-01-01T08:30:00", 1), "p1")
    a.inserir(("2026-01-01T08:00:00", 2), "p2")   # chegou antes, cadastrado depois
    a.inserir(("2026-01-01T08:00:00", 3), "p3")   # mesmo horário: desempata por ID
    assert list(a.em_ordem()) == ["p2", "p3", "p1"]


# -------------------------------------------------------------------- Heap
def test_heap_extrai_em_ordem():
    h = HeapMinIndexado(lambda x: x.k)
    itens = [Item(k) for k in random.Random(3).sample(range(1000), 300)]
    for it in itens:
        h.inserir(it)
    h.valida()
    assert [x.k for x in h.ordenados()] == sorted(x.k for x in itens)
    saida = [h.extrair_min().k for _ in range(len(itens))]
    assert saida == sorted(x.k for x in itens)
    assert h.extrair_min() is None


def test_heap_remocao_e_atualizacao_arbitrarias():
    rnd = random.Random(11)
    h = HeapMinIndexado(lambda x: x.k)
    itens = [Item(rnd.randint(0, 100)) for _ in range(500)]
    for it in itens:
        h.inserir(it)
    vivos = list(itens)
    for _ in range(2_000):            # muitas atualizações (caso adverso)
        it = rnd.choice(vivos)
        it.k = rnd.randint(0, 100)
        h.atualizar(it)
    for it in rnd.sample(vivos, 200):
        h.remover(it)
        vivos.remove(it)
        assert it.pos_heap is None
    h.valida()
    assert [x.k for x in h.ordenados()] == sorted(x.k for x in vivos)


def test_heap_nao_aceita_duplicado():
    h = HeapMinIndexado(lambda x: x.k)
    it = Item(1)
    h.inserir(it)
    with pytest.raises(ValueError):
        h.inserir(it)


# --------------------------------------------------------- BST (descartada)
def test_bst_degenera_com_chaves_ordenadas():
    b = ArvoreBinariaBusca()
    for i in range(1, 501):
        b.inserir(i, i)
    assert b.altura() == 499          # virou lista encadeada
