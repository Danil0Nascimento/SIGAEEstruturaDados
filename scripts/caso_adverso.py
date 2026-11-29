"""
Demonstração do CASO ADVERSO (seção 7 do enunciado).

    python scripts/caso_adverso.py

Mede altura, comparações de busca e tempo para BST comum (descartada),
Rubro-Negra e AVL ao inserir IDs SEQUENCIAIS — exatamente como o SIGAE
gera os identificadores — e também com IDs aleatórios para comparação.
Também mede o heap indexado sob muitas reclassificações.
"""

import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sigae.estruturas import ArvoreAVL, ArvoreBinariaBusca, ArvoreRubroNegra  # noqa: E402
from sigae.servico import SistemaSIGAE  # noqa: E402


def medir(nome, arvore, chaves):
    t0 = time.perf_counter()
    for c in chaves:
        arvore.inserir(c, c)
    t_ins = time.perf_counter() - t0
    # busca do ÚLTIMO id (o pior para a BST degenerada)
    passos, atual = 0, arvore.raiz
    alvo = chaves[-1]
    while atual is not None:
        passos += 1
        if alvo == atual.chave:
            break
        # BST/AVL usam esquerda/direita; a RN (como na aula) usa esq/dir
        if hasattr(atual, "esquerda"):
            atual = atual.esquerda if alvo < atual.chave else atual.direita
        else:
            atual = atual.esq if alvo < atual.chave else atual.dir
    print(f"  {nome:<12} altura={arvore.altura():>6}   passos p/ buscar id {alvo}: {passos:>6}"
          f"   inserção total: {t_ins * 1000:8.1f} ms")


def main():
    for n in (1_000, 10_000):
        print(f"\n=== {n} IDs SEQUENCIAIS (1..{n}) — limite teórico log2(n) = {math.log2(n):.1f}")
        chaves = list(range(1, n + 1))
        medir("BST comum", ArvoreBinariaBusca(), chaves)
        medir("Rubro-Negra", ArvoreRubroNegra(), chaves)
        medir("AVL", ArvoreAVL(), chaves)

        print(f"--- {n} IDs ALEATÓRIOS")
        chaves = random.Random(1).sample(range(n * 10), n)
        medir("BST comum", ArvoreBinariaBusca(), chaves)
        medir("Rubro-Negra", ArvoreRubroNegra(), chaves)
        medir("AVL", ArvoreAVL(), chaves)

    print("\n=== Heap indexado: 2.000 pacientes, 20.000 reclassificações")
    rnd = random.Random(42)
    s = SistemaSIGAE()
    ps = [s.cadastrar_paciente(f"P{i}", rnd.randint(1, 5), f"2026-03-10T08:00:{i % 60:02d}")
          for i in range(2_000)]
    trocas0 = s.fila.trocas
    t0 = time.perf_counter()
    feitas = 0
    for _ in range(20_000):
        p = rnd.choice(ps)
        novo = rnd.randint(1, 5)
        if novo != p.risco:
            s.reclassificar(p.id, novo)
            feitas += 1
    dt = time.perf_counter() - t0
    s.verificar_consistencia()
    print(f"  {feitas} reclassificações em {dt * 1000:.0f} ms; "
          f"trocas médias por operação: {(s.fila.trocas - trocas0) / feitas:.2f} "
          f"(log2 n = {math.log2(2000):.1f}); fila sem duplicados: {len(s.fila) == 2000}")

    print("\n=== 2.000 chegadas no MESMO horário (colisão de chave)")
    s = SistemaSIGAE()
    for i in range(2_000):
        s.cadastrar_paciente(f"P{i}", 3, "2026-03-10T08:00:00")
    print(f"  registros na AVL: {len(s.chegada)} (nenhum sobrescrito); "
          f"altura AVL = {s.chegada.altura()}; ordem por ID preservada: "
          f"{[p.id for p in s.listar_por_chegada()] == list(range(1, 2001))}")


if __name__ == "__main__":
    main()
