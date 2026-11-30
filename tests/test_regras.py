import pytest

from sigae.servico import (AGUARDANDO, CANCELADO, CONCLUIDO, DISPONIVEL,
                           EM_ATENDIMENTO, INDISPONIVEL, ErroValidacao,
                           SistemaSIGAE)

D = "2026-03-10T"


@pytest.fixture
def s():
    return SistemaSIGAE()


def ids(lista):
    return [x.id for x in lista]


def test_ordem_de_chamada_com_chegadas_fora_de_ordem(s):
    a = s.cadastrar_paciente("A", 3, D + "08:30")
    b = s.cadastrar_paciente("B", 3, D + "08:10")
    c = s.cadastrar_paciente("C", 1, D + "09:00")
    d = s.cadastrar_paciente("D", 3, D + "08:10")
    e = s.cadastrar_paciente("E", 5, D + "07:00")
    f = s.cadastrar_paciente("F", 1, D + "08:50")

    esperado = [f.id, c.id, b.id, d.id, a.id, e.id]
    assert ids(s.fila_ordenada()) == esperado
    assert ids(s.listar_por_chegada()) == [e.id, b.id, d.id, a.id, f.id, c.id]

    for i in range(6):
        s.cadastrar_medico(f"M{i}", f"R{i}")
    chamados = [s.chamar_proximo()[0].id for _ in range(6)]
    assert chamados == esperado
    s.verificar_consistencia()


def test_desempate_de_medicos(s):
    m1 = s.cadastrar_medico("M1", "R1")
    m2 = s.cadastrar_medico("M2", "R2")
    m3 = s.cadastrar_medico("M3", "R3")
    for i in range(8):
        s.cadastrar_paciente(f"P{i}", 3, D + f"08:0{i}")

    p, m = s.chamar_proximo()
    assert m is m1
    s.concluir(p.id)
    p, m = s.chamar_proximo(); assert m is m2; s.concluir(p.id)
    p, m = s.chamar_proximo(); assert m is m3; s.concluir(p.id)
    assert [x.concluidas for x in (m1, m2, m3)] == [1, 1, 1]
    assert ids(s.medicos_por_carga()) == [m1.id, m2.id, m3.id]
    p, m = s.chamar_proximo(); assert m is m1; s.concluir(p.id)
    p, m = s.chamar_proximo(); assert m is m2
    s.verificar_consistencia()


def test_desempate_final_por_menor_id(s):
    s.cadastrar_medico("M1", "R1", INDISPONIVEL)
    m2 = s.cadastrar_medico("M2", "R2")
    m3 = s.cadastrar_medico("M3", "R3")
    s.cadastrar_paciente("P", 2)
    assert s.chamar_proximo()[1] is m2
    assert m3.situacao == DISPONIVEL


def test_chamadas_simultaneas_e_distribuicao_de_carga(s):
    meds = [s.cadastrar_medico(f"M{i}", f"R{i}") for i in range(3)]
    for i in range(12):
        s.cadastrar_paciente(f"P{i}", 1 + i % 5, D + f"08:{i:02d}")

    ativos = [s.chamar_proximo() for _ in range(3)]
    assert {m.id for _, m in ativos} == {m.id for m in meds}
    assert all(m.situacao == EM_ATENDIMENTO for m in meds)
    tamanho = len(s.fila)
    with pytest.raises(ErroValidacao):
        s.chamar_proximo()
    assert len(s.fila) == tamanho

    for p, _ in ativos:
        s.concluir(p.id)
    assert [m.concluidas for m in meds] == [1, 1, 1]

    s.alterar_disponibilidade(meds[0].id, INDISPONIVEL)
    for _ in range(4):
        p, m = s.chamar_proximo()
        assert m is not meds[0]
        s.concluir(p.id)
    assert meds[0].concluidas == 1
    assert meds[1].concluidas == meds[2].concluidas == 3

    s.alterar_disponibilidade(meds[0].id, DISPONIVEL)
    p, m = s.chamar_proximo()
    assert m is meds[0]
    s.verificar_consistencia()


def test_nao_pode_ficar_indisponivel_em_atendimento(s):
    m = s.cadastrar_medico("M", "R")
    s.cadastrar_paciente("P", 1)
    s.chamar_proximo()
    with pytest.raises(ErroValidacao):
        s.alterar_disponibilidade(m.id, INDISPONIVEL)
    assert m.situacao == EM_ATENDIMENTO


def test_sem_medico_nao_remove_paciente(s):
    p = s.cadastrar_paciente("P", 1)
    with pytest.raises(ErroValidacao):
        s.chamar_proximo()
    assert p.situacao == AGUARDANDO and s.fila.contem(p)
    s.verificar_consistencia()


def test_contador_so_incrementa_na_conclusao(s):
    m = s.cadastrar_medico("M", "R")
    p1 = s.cadastrar_paciente("P1", 1)
    p2 = s.cadastrar_paciente("P2", 2)
    s.chamar_proximo()
    assert m.concluidas == 0
    s.cancelar(p1.id)
    assert m.concluidas == 0 and m.situacao == DISPONIVEL
    s.chamar_proximo()
    s.desfazer_chamada(p2.id)
    assert m.concluidas == 0
    s.chamar_proximo()
    s.concluir(p2.id)
    assert m.concluidas == 1
    s.verificar_consistencia()


def test_desfazer_restaura_fila_e_medico(s):
    m1 = s.cadastrar_medico("M1", "R1")
    m2 = s.cadastrar_medico("M2", "R2")
    a = s.cadastrar_paciente("A", 2, D + "08:00")
    b = s.cadastrar_paciente("B", 2, D + "08:05")
    p, m = s.chamar_proximo()
    assert (p, m) == (a, m1)
    s.desfazer_chamada(a.id)
    assert ids(s.fila_ordenada()) == [a.id, b.id]
    assert m1.ultima_ordem == 0
    assert s.chamar_proximo() == (a, m1)
    s.verificar_consistencia()


def test_reclassificacao_cancelamento_e_busca(s):
    ps = [s.cadastrar_paciente(f"P{i}", 5, D + f"08:{i:02d}") for i in range(10)]
    for _ in range(3):
        s.reclassificar(ps[7].id, 1)
        s.reclassificar(ps[7].id, 4)
    s.reclassificar(ps[7].id, 1)
    s.reclassificar(ps[3].id, 2)
    s.cancelar(ps[0].id)
    s.cancelar(ps[5].id)
    s.corrigir_chegada(ps[9].id, D + "07:00")

    fila = ids(s.fila_ordenada())
    assert fila[:2] == [ps[7].id, ps[3].id]
    assert fila[2] == ps[9].id
    assert ps[0].id not in fila and ps[5].id not in fila
    assert len(fila) == len(set(fila)) == 8

    assert len(s.pacientes) == len(s.chegada) == 10
    assert s.buscar_paciente(ps[7].id).risco == 1
    assert s.buscar_paciente(ps[0].id).situacao == CANCELADO
    assert s.buscar_paciente(999) is None
    assert ids(s.listar_por_chegada())[0] == ps[9].id
    s.verificar_consistencia()


def test_operacoes_invalidas_nao_alteram_dados(s):
    m = s.cadastrar_medico("M", "R")
    p = s.cadastrar_paciente("P", 3)
    antes = s.para_dict()
    for op in (lambda: s.cadastrar_paciente("", 3),
               lambda: s.cadastrar_paciente("X", 9),
               lambda: s.cadastrar_paciente("X", 3, "ontem"),
               lambda: s.cadastrar_medico("Y", "R"),
               lambda: s.reclassificar(p.id, 3),
               lambda: s.reclassificar(42, 1),
               lambda: s.concluir(p.id),
               lambda: s.alterar_disponibilidade(m.id, DISPONIVEL)):
        with pytest.raises(ErroValidacao):
            op()
    depois = s.para_dict()
    antes.pop("log"); depois.pop("log")
    assert antes == depois
    s.chamar_proximo()
    s.concluir(p.id)
    with pytest.raises(ErroValidacao):
        s.cancelar(p.id)
    with pytest.raises(ErroValidacao):
        s.reclassificar(p.id, 1)
    assert p.situacao == CONCLUIDO
    s.verificar_consistencia()


def test_persistencia_reconstroi_estruturas(tmp_path):
    from sigae.persistencia import ArmazenamentoJSON
    arq = ArmazenamentoJSON(str(tmp_path / "dados.json"))
    s1 = SistemaSIGAE(ao_alterar=arq.salvar)
    s1.carregar_demonstracao()
    s1.chamar_proximo()
    p, _ = s1.chamar_proximo()
    s1.concluir(p.id)
    s1.reclassificar(s1.fila_ordenada()[-1].id, 1)

    s2 = SistemaSIGAE()
    arq.carregar(s2)
    s2.verificar_consistencia()
    assert ids(s2.fila_ordenada()) == ids(s1.fila_ordenada())
    assert ids(s2.medicos_por_carga()) == ids(s1.medicos_por_carga())
    assert s2.prox_id_paciente == s1.prox_id_paciente
    assert s2.cadastrar_paciente("Novo", 3).id == s1.prox_id_paciente

