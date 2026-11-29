"""
7.5 — Casos adversos para as estruturas escolhidas.

  * Entradas ORDENADAS (IDs sequenciais): BST degenera; RN e AVL não.
  * Chegadas em ordem cronológica e todas no MESMO horário (colisões de chave):
    a chave composta (horário, ID) mantém unicidade e a AVL continua balanceada.
  * MUITAS ATUALIZAÇÕES (reclassificações em massa): o heap indexado mantém a
    propriedade e não cria duplicatas.
"""

import math
import random

from sigae.estruturas import ArvoreAVL, ArvoreBinariaBusca, ArvoreRubroNegra
from sigae.servico import SistemaSIGAE

N = 5_000


def test_ids_sequenciais_bst_vs_rn_vs_avl():
    bst, rn, avl = ArvoreBinariaBusca(), ArvoreRubroNegra(), ArvoreAVL()
    for i in range(1, N + 1):
        bst.inserir(i, i)
        rn.inserir(i, i)
        avl.inserir(i, i)
    log2 = math.log2(N + 1)
    assert bst.altura() == N - 1                 # O(n): pior caso da BST
    assert rn.altura() <= 2 * log2               # garantia da Rubro-Negra
    assert avl.altura() <= 1.45 * log2           # garantia da AVL
    rn.valida()
    avl.valida()
    print(f"\n[caso adverso] n={N}  altura BST={bst.altura()}  RN={rn.altura()}  "
          f"AVL={avl.altura()}  rotações RN={rn.rotacoes}  AVL={avl.rotacoes}")


def test_muitas_chegadas_no_mesmo_horario():
    s = SistemaSIGAE()
    for i in range(2_000):
        s.cadastrar_paciente(f"P{i}", 3, "2026-03-10T08:00:00")
    assert len(s.chegada) == 2_000               # nenhuma colisão sobrescreveu registro
    assert [p.id for p in s.listar_por_chegada()] == list(range(1, 2_001))
    assert [p.id for p in s.fila_ordenada()][:5] == [1, 2, 3, 4, 5]
    assert s.chegada.altura() <= 1.45 * math.log2(2_001)
    s.verificar_consistencia()


def test_muitas_reclassificacoes():
    rnd = random.Random(42)
    s = SistemaSIGAE()
    ps = [s.cadastrar_paciente(f"P{i}", rnd.randint(1, 5),
                               f"2026-03-10T{8 + i // 60:02d}:{i % 60:02d}:00")
          for i in range(500)]
    for _ in range(5_000):
        p = rnd.choice(ps)
        novo = rnd.randint(1, 5)
        if novo != p.risco:
            s.reclassificar(p.id, novo)
    fila = s.fila_ordenada()
    assert len(fila) == 500 == len({p.id for p in fila})
    chaves = [p.chave_fila() for p in fila]
    assert chaves == sorted(chaves)
    s.verificar_consistencia()
