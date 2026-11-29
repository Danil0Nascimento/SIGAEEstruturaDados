"""Testes da interface WEB (rotas Flask) com o cliente de teste."""

import pytest

from sigae.web import create_app


@pytest.fixture
def cliente():
    app = create_app(None)          # sem persistência em disco
    app.config["TESTING"] = True
    return app.test_client(), app.config["SISTEMA"]


def test_paginas_respondem(cliente):
    c, s = cliente
    c.post("/admin/demo")
    for url in ["/", "/pacientes", "/pacientes/1", "/medicos", "/medicos/1",
                "/historico", "/historico?tipo=paciente&id=2",
                "/historico?tipo=medico&id=1", "/estruturas",
                "/pacientes?situacao=Aguardando"]:
        assert c.get(url).status_code == 200, url


def test_fluxo_completo_pela_web(cliente):
    c, s = cliente
    r = c.post("/medicos", data={"nome": "Dra. Teste", "registro": "CRM-F 9"},
               follow_redirects=True)
    assert "Médico cadastrado com ID #1" in r.get_data(as_text=True)
    c.post("/pacientes", data={"nome": "Fulano", "risco": "4", "chegada": "2026-03-10T08:00"})
    c.post("/pacientes", data={"nome": "Beltrano", "risco": "2", "chegada": "2026-03-10T09:00"})

    r = c.post("/chamar", follow_redirects=True)
    assert "Beltrano" in r.get_data(as_text=True)        # risco 2 antes do 4
    assert s.buscar_paciente(2).situacao == "Em atendimento"

    r = c.post("/chamar", follow_redirects=True)          # sem médico livre
    assert "Nenhum médico disponível" in r.get_data(as_text=True)
    assert s.buscar_paciente(1).situacao == "Aguardando"

    c.post("/atendimentos/2/concluir")
    assert s.buscar_medico(1).concluidas == 1
    c.post("/pacientes/1/reclassificar", data={"risco": "1"})
    assert s.buscar_paciente(1).risco == 1
    s.verificar_consistencia()


def test_mensagens_de_validacao(cliente):
    c, s = cliente
    r = c.post("/pacientes", data={"nome": "", "risco": "3"}, follow_redirects=True)
    assert "Informe o nome" in r.get_data(as_text=True)
    r = c.post("/atendimentos/99/concluir", follow_redirects=True)
    assert "não encontrado" in r.get_data(as_text=True)
    assert len(s.pacientes) == 0


def test_persistencia_entre_reinicios(tmp_path):
    arq = str(tmp_path / "sigae.json")
    app = create_app(arq)
    app.test_client().post("/pacientes", data={"nome": "Persistido", "risco": "2"})
    app2 = create_app(arq)                       # "reinicia" o servidor
    p = app2.config["SISTEMA"].buscar_paciente(1)
    assert p is not None and p.nome == "Persistido"
