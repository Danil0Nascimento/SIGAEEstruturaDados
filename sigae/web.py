"""Camada WEB (Flask): só recebe formulários, chama o serviço e renderiza."""

import os

from flask import Flask, flash, redirect, render_template, request, url_for

from .persistencia import ArmazenamentoJSON
from .servico import (DISPONIVEL, INDISPONIVEL, RISCOS, ErroValidacao,
                      SistemaSIGAE)


def create_app(caminho_dados="dados/sigae.json"):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SIGAE_SECRET", "sigae-uso-academico")

    armazenamento = ArmazenamentoJSON(caminho_dados) if caminho_dados else None
    sistema = SistemaSIGAE(ao_alterar=armazenamento.salvar if armazenamento else None)
    if armazenamento:
        armazenamento.carregar(sistema)
    app.config["SISTEMA"] = sistema

    @app.context_processor
    def globais():
        def nome_medico(mid):
            m = sistema.buscar_medico(mid) if mid else None
            return m.nome if m else "—"
        return {"RISCOS": RISCOS, "nome_medico": nome_medico}

    def voltar(padrao="painel"):
        destino = request.form.get("voltar") or request.referrer
        return redirect(destino or url_for(padrao))

    def executar(funcao, msg_ok):
        """Executa uma operação; erro de validação vira mensagem e nada é alterado."""
        try:
            resultado = funcao()
            flash(msg_ok(resultado) if callable(msg_ok) else msg_ok, "ok")
        except ErroValidacao as e:
            flash(str(e), "erro")

    # ---------------------------------------------------------------- painel
    @app.get("/")
    def painel():
        with sistema.lock:
            return render_template(
                "painel.html",
                resumo=sistema.resumo(),
                fila=sistema.fila_ordenada(),
                ativos=sistema.atendimentos_ativos(),
                medicos=sistema.listar_medicos(),
                proximos_medicos=sistema.medicos_por_carga(),
                log=list(reversed(sistema.log[-12:])),
            )

    @app.post("/chamar")
    def chamar():
        executar(sistema.chamar_proximo,
                 lambda r: f"Paciente #{r[0].id} ({r[0].nome}, {r[0].risco_nome}) "
                           f"chamado para {r[1].nome} (#{r[1].id}).")
        return voltar()

    @app.post("/atendimentos/<int:pid>/concluir")
    def concluir(pid):
        executar(lambda: sistema.concluir(pid),
                 lambda r: f"Consulta #{r[0].id} concluída. {r[1].nome} agora tem "
                           f"{r[1].concluidas} consulta(s) concluída(s).")
        return voltar()

    @app.post("/atendimentos/<int:pid>/desfazer")
    def desfazer(pid):
        executar(lambda: sistema.desfazer_chamada(pid),
                 lambda r: f"Chamada desfeita: paciente #{r[0].id} voltou à fila; "
                           f"{r[1].nome} está disponível novamente.")
        return voltar()

    @app.post("/atendimentos/<int:pid>/cancelar")
    def cancelar(pid):
        executar(lambda: sistema.cancelar(pid), f"Atendimento #{pid} cancelado.")
        return voltar()

    # ------------------------------------------------------------- pacientes
    @app.route("/pacientes", methods=["GET", "POST"])
    def pacientes():
        if request.method == "POST":
            f = request.form
            executar(lambda: sistema.cadastrar_paciente(f.get("nome"), f.get("risco"),
                                                        f.get("chegada")),
                     lambda p: f"Paciente cadastrado com ID #{p.id} ({p.risco_nome}).")
            return redirect(url_for("pacientes"))
        filtro = request.args.get("situacao", "")
        with sistema.lock:
            lista = sistema.listar_por_chegada()
            if filtro:
                lista = [p for p in lista if p.situacao == filtro]
            return render_template("pacientes.html", lista=lista, filtro=filtro)

    @app.get("/pacientes/<int:pid>")
    def paciente(pid):
        p = sistema.buscar_paciente(pid)
        if p is None:
            flash(f"Atendimento #{pid} não encontrado.", "erro")
            return redirect(url_for("pacientes"))
        medico = sistema.buscar_medico(p.medico_id) if p.medico_id else None
        posicao = None
        if p.situacao == "Aguardando":
            fila = sistema.fila_ordenada()
            posicao = fila.index(p) + 1
        return render_template("paciente.html", p=p, medico=medico, posicao=posicao)

    @app.post("/pacientes/<int:pid>/reclassificar")
    def reclassificar(pid):
        executar(lambda: sistema.reclassificar(pid, request.form.get("risco")),
                 lambda p: f"Paciente #{p.id} reclassificado para {p.risco_nome}.")
        return voltar("pacientes")

    @app.post("/pacientes/<int:pid>/chegada")
    def corrigir_chegada(pid):
        executar(lambda: sistema.corrigir_chegada(pid, request.form.get("chegada")),
                 lambda p: f"Chegada do paciente #{p.id} corrigida para {p.chegada}.")
        return voltar("pacientes")

    # --------------------------------------------------------------- médicos
    @app.route("/medicos", methods=["GET", "POST"])
    def medicos():
        if request.method == "POST":
            f = request.form
            executar(lambda: sistema.cadastrar_medico(f.get("nome"), f.get("registro"),
                                                      f.get("situacao", DISPONIVEL)),
                     lambda m: f"Médico cadastrado com ID #{m.id}.")
            return redirect(url_for("medicos"))
        with sistema.lock:
            return render_template("medicos.html", lista=sistema.listar_medicos(),
                                   ordem_carga=sistema.medicos_por_carga(),
                                   DISPONIVEL=DISPONIVEL, INDISPONIVEL=INDISPONIVEL)

    @app.get("/medicos/<int:mid>")
    def medico(mid):
        m = sistema.buscar_medico(mid)
        if m is None:
            flash(f"Médico #{mid} não encontrado.", "erro")
            return redirect(url_for("medicos"))
        consultas = [p for p in sistema.listar_por_chegada() if p.medico_id == m.id]
        return render_template("medico.html", m=m, consultas=consultas,
                               DISPONIVEL=DISPONIVEL, INDISPONIVEL=INDISPONIVEL)

    @app.post("/medicos/<int:mid>/disponibilidade")
    def disponibilidade(mid):
        situacao = request.form.get("situacao")
        executar(lambda: sistema.alterar_disponibilidade(mid, situacao),
                 lambda m: f"{m.nome} agora está {m.situacao.lower()}.")
        return voltar("medicos")

    # ------------------------------------------------------------- histórico
    @app.get("/historico")
    def historico():
        busca = request.args.get("id", "").strip()
        tipo = request.args.get("tipo", "paciente")
        encontrado = None
        if busca:
            encontrado = (sistema.buscar_paciente(busca) if tipo == "paciente"
                          else sistema.buscar_medico(busca))
            if encontrado is None:
                flash(f"Nenhum {tipo} com ID '{busca}'.", "erro")
        with sistema.lock:
            return render_template("historico.html", busca=busca, tipo=tipo,
                                   encontrado=encontrado,
                                   por_chegada=sistema.listar_por_chegada(),
                                   concluidos=sistema.concluidos(),
                                   medicos=sistema.listar_medicos())

    # ------------------------------------------------------------ estruturas
    @app.get("/estruturas")
    def estruturas():
        with sistema.lock:
            return render_template(
                "estruturas.html",
                rn_pac=sistema.pacientes, rn_med=sistema.medicos,
                avl=sistema.chegada, fila=sistema.fila, med_disp=sistema.med_disp,
                desenho_rn=sistema.pacientes.para_desenho(),
                desenho_avl=sistema.chegada.para_desenho(),
                altura_negra=sistema.pacientes.valida(),
            )

    # ------------------------------------------------------------ administração
    @app.post("/admin/demo")
    def demo():
        sistema.carregar_demonstracao()
        flash("Dados fictícios de demonstração carregados.", "ok")
        return redirect(url_for("painel"))

    @app.post("/admin/limpar")
    def limpar():
        sistema.limpar()
        flash("Todos os dados foram apagados.", "ok")
        return redirect(url_for("painel"))

    return app
