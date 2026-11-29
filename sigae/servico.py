"""
Regras de negócio do SIGAE.

Estruturas usadas (ver RELATORIO.md para a justificativa completa):

  pacientes      ArvoreRubroNegra  ID -> Paciente          (busca por ID)
  medicos        ArvoreRubroNegra  ID -> Medico            (busca por ID)
  chegada        ArvoreAVL         (chegada, ID) -> Paciente (ordem cronológica)
  fila           HeapMinIndexado   (risco, chegada, ID)    (próximo paciente)
  med_disp       HeapMinIndexado   (concluidas, ordem_ult, ID) (médico elegível)

Consistência: TODA mudança de estado passa por métodos desta classe, que
atualizam os índices juntos. Um paciente está na `fila` se, e somente se, sua
situação é "Aguardando"; um médico está em `med_disp` se, e somente se, sua
situação é "Disponível". O método `verificar_consistencia()` checa isso.
"""

import threading
from datetime import datetime

from .estruturas import ArvoreAVL, ArvoreRubroNegra, HeapMinIndexado

RISCOS = {
    1: "Emergência",
    2: "Muito urgente",
    3: "Urgente",
    4: "Pouco urgente",
    5: "Não urgente",
}

AGUARDANDO = "Aguardando"
EM_ATENDIMENTO = "Em atendimento"
CONCLUIDO = "Concluído"
CANCELADO = "Cancelado"
SITUACOES_PACIENTE = (AGUARDANDO, EM_ATENDIMENTO, CONCLUIDO, CANCELADO)

DISPONIVEL = "Disponível"
INDISPONIVEL = "Indisponível"
SITUACOES_MEDICO = (DISPONIVEL, EM_ATENDIMENTO, INDISPONIVEL)


class ErroValidacao(Exception):
    """Erro de regra de negócio: a operação NÃO altera nenhum dado."""


def agora():
    return datetime.now().isoformat(timespec="seconds")


def normalizar_horario(texto):
    """Aceita 'YYYY-MM-DDTHH:MM[:SS]' (ou com espaço) e devolve ISO com segundos."""
    if texto is None or str(texto).strip() == "":
        return agora()
    try:
        dt = datetime.fromisoformat(str(texto).strip().replace(" ", "T"))
    except ValueError:
        raise ErroValidacao(f"Horário de chegada inválido: '{texto}'.")
    return dt.replace(microsecond=0, tzinfo=None).isoformat(timespec="seconds")


class Paciente:
    """Um atendimento (cada chegada gera um ID único)."""

    def __init__(self, id_, nome, risco, chegada):
        self.id = id_
        self.nome = nome
        self.risco = risco
        self.chegada = chegada
        self.situacao = AGUARDANDO
        self.medico_id = None
        self.inicio = None
        self.fim = None
        self.eventos = []          # trilha de auditoria (texto)
        self.pos_heap = None       # índice no heap da fila
        # guardados na chamada para permitir DESFAZER sem perder o histórico do médico
        self._med_ordem_ant = None
        self._med_atrib_ant = None

    @property
    def risco_nome(self):
        return RISCOS[self.risco]

    def chave_fila(self):
        return (self.risco, self.chegada, self.id)

    def evento(self, texto):
        self.eventos.append((agora(), texto))

    def para_dict(self):
        return {
            "id": self.id, "nome": self.nome, "risco": self.risco,
            "chegada": self.chegada, "situacao": self.situacao,
            "medico_id": self.medico_id, "inicio": self.inicio, "fim": self.fim,
            "eventos": self.eventos,
            "med_ordem_ant": self._med_ordem_ant, "med_atrib_ant": self._med_atrib_ant,
        }


class Medico:
    def __init__(self, id_, nome, registro):
        self.id = id_
        self.nome = nome
        self.registro = registro
        self.situacao = DISPONIVEL
        self.concluidas = 0
        self.ultima_ordem = 0          # 0 = nunca recebeu paciente
        self.ultima_atribuicao = None  # horário da última atribuição
        self.paciente_atual = None
        self.pos_heap = None

    def chave_carga(self):
        return (self.concluidas, self.ultima_ordem, self.id)

    def para_dict(self):
        return {
            "id": self.id, "nome": self.nome, "registro": self.registro,
            "situacao": self.situacao, "concluidas": self.concluidas,
            "ultima_ordem": self.ultima_ordem,
            "ultima_atribuicao": self.ultima_atribuicao,
            "paciente_atual": self.paciente_atual,
        }


class SistemaSIGAE:
    def __init__(self, ao_alterar=None):
        self.lock = threading.RLock()
        self._ao_alterar = ao_alterar   # callback de persistência
        self._iniciar_estruturas()

    def _iniciar_estruturas(self):
        self.pacientes = ArvoreRubroNegra()
        self.medicos = ArvoreRubroNegra()
        self.chegada = ArvoreAVL()
        self.fila = HeapMinIndexado(Paciente.chave_fila, "fila de pacientes")
        self.med_disp = HeapMinIndexado(Medico.chave_carga, "médicos disponíveis")
        self.prox_id_paciente = 1
        self.prox_id_medico = 1
        self.ordem_atribuicao = 0       # relógio lógico das atribuições
        self.log = []                   # log geral de operações

    def _registrar(self, texto):
        self.log.append((agora(), texto))
        if len(self.log) > 500:
            del self.log[0]

    def _salvar(self):
        if self._ao_alterar is not None:
            self._ao_alterar(self)

    # ============================================================ PACIENTES
    def cadastrar_paciente(self, nome, risco, chegada=None):
        with self.lock:
            nome = (nome or "").strip()
            if not nome:
                raise ErroValidacao("Informe o nome do paciente.")
            risco = self._validar_risco(risco)
            chegada = normalizar_horario(chegada)

            p = Paciente(self.prox_id_paciente, nome, risco, chegada)
            self.prox_id_paciente += 1
            p.evento(f"Triagem: {RISCOS[risco]} (nível {risco}); chegada {chegada}")
            self.pacientes.inserir(p.id, p)            # RN  O(log n)
            self.chegada.inserir((p.chegada, p.id), p)  # AVL O(log n)
            self.fila.inserir(p)                         # Heap O(log n)
            self._registrar(f"Paciente #{p.id} ({nome}) cadastrado — {RISCOS[risco]}")
            self._salvar()
            return p

    def _validar_risco(self, risco):
        try:
            risco = int(risco)
        except (TypeError, ValueError):
            raise ErroValidacao("Classificação de risco inválida.")
        if risco not in RISCOS:
            raise ErroValidacao("Classificação de risco deve estar entre 1 e 5.")
        return risco

    def buscar_paciente(self, id_):
        try:
            id_ = int(id_)
        except (TypeError, ValueError):
            return None
        return self.pacientes.buscar(id_)

    def _paciente_ou_erro(self, id_):
        p = self.buscar_paciente(id_)
        if p is None:
            raise ErroValidacao(f"Atendimento #{id_} não encontrado.")
        return p

    def reclassificar(self, id_, novo_risco):
        """Atualiza a chave no heap (O(log n)); NÃO cria novo registro."""
        with self.lock:
            p = self._paciente_ou_erro(id_)
            novo_risco = self._validar_risco(novo_risco)
            if p.situacao != AGUARDANDO:
                raise ErroValidacao(
                    f"Só é possível reclassificar pacientes aguardando (situação atual: {p.situacao}).")
            if novo_risco == p.risco:
                raise ErroValidacao("A nova classificação é igual à atual.")
            antigo = p.risco
            p.risco = novo_risco
            self.fila.atualizar(p)
            p.evento(f"Reclassificado: {RISCOS[antigo]} -> {RISCOS[novo_risco]}")
            self._registrar(f"Paciente #{p.id} reclassificado {antigo} -> {novo_risco}")
            self._salvar()
            return p

    def corrigir_chegada(self, id_, nova_chegada):
        """Remove e reinsere na AVL e reposiciona no heap."""
        with self.lock:
            p = self._paciente_ou_erro(id_)
            if p.situacao != AGUARDANDO:
                raise ErroValidacao("Só é possível corrigir a chegada de pacientes aguardando.")
            nova = normalizar_horario(nova_chegada)
            if nova == p.chegada:
                raise ErroValidacao("O horário informado é igual ao atual.")
            antigo = p.chegada
            self.chegada.remover((p.chegada, p.id))   # AVL remoção O(log n)
            p.chegada = nova
            self.chegada.inserir((p.chegada, p.id), p)
            self.fila.atualizar(p)
            p.evento(f"Chegada corrigida: {antigo} -> {nova}")
            self._registrar(f"Paciente #{p.id}: chegada corrigida")
            self._salvar()
            return p

    def cancelar(self, id_):
        with self.lock:
            p = self._paciente_ou_erro(id_)
            if p.situacao == AGUARDANDO:
                self.fila.remover(p)                  # O(log n) via índice
            elif p.situacao == EM_ATENDIMENTO:
                m = self.medicos.buscar(p.medico_id)
                # Cancelamento antes da conclusão NÃO conta como atendimento.
                self._liberar_medico(m)
                p.fim = agora()
            else:
                raise ErroValidacao(f"Atendimento #{p.id} já está {p.situacao.lower()}.")
            p.situacao = CANCELADO
            p.evento("Atendimento cancelado")
            self._registrar(f"Atendimento #{p.id} cancelado")
            self._salvar()
            return p

    # ============================================================== MÉDICOS
    def cadastrar_medico(self, nome, registro, situacao=DISPONIVEL):
        with self.lock:
            nome = (nome or "").strip()
            registro = (registro or "").strip()
            if not nome:
                raise ErroValidacao("Informe o nome do médico.")
            if not registro:
                raise ErroValidacao("Informe o registro profissional (fictício).")
            if situacao not in (DISPONIVEL, INDISPONIVEL):
                raise ErroValidacao("Situação inicial deve ser Disponível ou Indisponível.")
            for m in self.medicos.em_ordem():
                if m.registro.lower() == registro.lower():
                    raise ErroValidacao(f"Registro {registro} já pertence ao médico #{m.id}.")
            m = Medico(self.prox_id_medico, nome, registro)
            self.prox_id_medico += 1
            m.situacao = situacao
            self.medicos.inserir(m.id, m)
            if situacao == DISPONIVEL:
                self.med_disp.inserir(m)
            self._registrar(f"Médico #{m.id} ({nome}) cadastrado")
            self._salvar()
            return m

    def buscar_medico(self, id_):
        try:
            id_ = int(id_)
        except (TypeError, ValueError):
            return None
        return self.medicos.buscar(id_)

    def alterar_disponibilidade(self, id_, situacao):
        with self.lock:
            m = self.buscar_medico(id_)
            if m is None:
                raise ErroValidacao(f"Médico #{id_} não encontrado.")
            if situacao not in (DISPONIVEL, INDISPONIVEL):
                raise ErroValidacao("Situação deve ser Disponível ou Indisponível.")
            if m.situacao == EM_ATENDIMENTO:
                raise ErroValidacao(
                    f"Médico #{m.id} está em atendimento (paciente #{m.paciente_atual}). "
                    "Conclua, cancele ou desfaça a consulta antes de alterar a disponibilidade.")
            if m.situacao == situacao:
                raise ErroValidacao(f"Médico #{m.id} já está {situacao.lower()}.")
            if situacao == DISPONIVEL:
                self.med_disp.inserir(m)
            else:
                self.med_disp.remover(m)
            m.situacao = situacao
            self._registrar(f"Médico #{m.id} agora {situacao}")
            self._salvar()
            return m

    def _liberar_medico(self, m):
        m.situacao = DISPONIVEL
        m.paciente_atual = None
        self.med_disp.inserir(m)

    # =========================================================== ATENDIMENTO
    def chamar_proximo(self):
        """
        Retira o paciente prioritário e o médico elegível de menor carga.
        Se faltar paciente ou médico, NADA é removido.
        """
        with self.lock:
            if self.fila.vazio():
                raise ErroValidacao("Não há pacientes aguardando.")
            if self.med_disp.vazio():
                raise ErroValidacao(
                    "Nenhum médico disponível. O paciente permanece na fila de espera.")
            p = self.fila.extrair_min()
            m = self.med_disp.extrair_min()

            self.ordem_atribuicao += 1
            p._med_ordem_ant = m.ultima_ordem
            p._med_atrib_ant = m.ultima_atribuicao
            m.ultima_ordem = self.ordem_atribuicao
            m.ultima_atribuicao = agora()
            m.situacao = EM_ATENDIMENTO
            m.paciente_atual = p.id

            p.situacao = EM_ATENDIMENTO
            p.medico_id = m.id
            p.inicio = m.ultima_atribuicao
            p.fim = None
            p.evento(f"Chamado para o médico #{m.id} ({m.nome})")
            self._registrar(f"Chamada: paciente #{p.id} -> médico #{m.id}")
            self._salvar()
            return p, m

    def _atendimento_ativo(self, paciente_id):
        p = self._paciente_ou_erro(paciente_id)
        if p.situacao != EM_ATENDIMENTO:
            raise ErroValidacao(f"Atendimento #{p.id} não está em andamento ({p.situacao}).")
        return p, self.medicos.buscar(p.medico_id)

    def concluir(self, paciente_id):
        """Só aqui o contador do médico é incrementado."""
        with self.lock:
            p, m = self._atendimento_ativo(paciente_id)
            p.situacao = CONCLUIDO
            p.fim = agora()
            m.concluidas += 1
            self._liberar_medico(m)
            p.evento(f"Consulta concluída pelo médico #{m.id}")
            self._registrar(f"Consulta #{p.id} concluída (médico #{m.id}: {m.concluidas})")
            self._salvar()
            return p, m

    def desfazer_chamada(self, paciente_id):
        """
        Desfaz a chamada: paciente volta à fila com a MESMA chave
        (risco, chegada, ID) e o médico volta ao estado anterior à atribuição.
        Não conta como atendimento.
        """
        with self.lock:
            p, m = self._atendimento_ativo(paciente_id)
            m.ultima_ordem = p._med_ordem_ant or 0
            m.ultima_atribuicao = p._med_atrib_ant
            self._liberar_medico(m)
            p.situacao = AGUARDANDO
            p.medico_id = None
            p.inicio = None
            p._med_ordem_ant = p._med_atrib_ant = None
            self.fila.inserir(p)
            p.evento(f"Chamada desfeita (médico #{m.id}); paciente voltou à fila")
            self._registrar(f"Chamada do paciente #{p.id} desfeita")
            self._salvar()
            return p, m

    # ============================================================ CONSULTAS
    def listar_por_chegada(self):
        return list(self.chegada.em_ordem())

    def fila_ordenada(self):
        return self.fila.ordenados()

    def medicos_por_carga(self):
        return self.med_disp.ordenados()

    def listar_medicos(self):
        return list(self.medicos.em_ordem())

    def atendimentos_ativos(self):
        return [p for p in self.chegada.em_ordem() if p.situacao == EM_ATENDIMENTO]

    def concluidos(self):
        return [p for p in self.chegada.em_ordem() if p.situacao == CONCLUIDO]

    def resumo(self):
        totais = {s: 0 for s in SITUACOES_PACIENTE}
        for p in self.pacientes.em_ordem():
            totais[p.situacao] += 1
        meds = {s: 0 for s in SITUACOES_MEDICO}
        for m in self.medicos.em_ordem():
            meds[m.situacao] += 1
        return {"pacientes": totais, "medicos": meds,
                "total_pacientes": len(self.pacientes), "total_medicos": len(self.medicos)}

    # ========================================================= CONSISTÊNCIA
    def verificar_consistencia(self):
        """Valida estruturas e o vínculo entre índices e estados."""
        self.pacientes.valida()
        self.medicos.valida()
        self.chegada.valida()
        self.fila.valida()
        self.med_disp.valida()
        assert len(self.pacientes) == len(self.chegada), "índices de pacientes divergentes"
        ids = set()
        for p in self.chegada.em_ordem():
            assert p.id not in ids, f"paciente #{p.id} duplicado"
            ids.add(p.id)
            assert self.pacientes.buscar(p.id) is p, f"paciente #{p.id} órfão no índice"
            assert self.fila.contem(p) == (p.situacao == AGUARDANDO), \
                f"paciente #{p.id}: fila x situação"
            if p.situacao == EM_ATENDIMENTO:
                m = self.medicos.buscar(p.medico_id)
                assert m is not None and m.paciente_atual == p.id, \
                    f"paciente #{p.id} sem médico vinculado"
        for m in self.medicos.em_ordem():
            assert self.med_disp.contem(m) == (m.situacao == DISPONIVEL), \
                f"médico #{m.id}: heap x situação"
            if m.situacao == EM_ATENDIMENTO:
                p = self.pacientes.buscar(m.paciente_atual)
                assert p is not None and p.situacao == EM_ATENDIMENTO and p.medico_id == m.id
            else:
                assert m.paciente_atual is None
        return True

    # ========================================================== PERSISTÊNCIA
    def para_dict(self):
        return {
            "versao": 1,
            "prox_id_paciente": self.prox_id_paciente,
            "prox_id_medico": self.prox_id_medico,
            "ordem_atribuicao": self.ordem_atribuicao,
            "pacientes": [p.para_dict() for p in self.pacientes.em_ordem()],
            "medicos": [m.para_dict() for m in self.medicos.em_ordem()],
            "log": self.log[-200:],
        }

    def carregar_dict(self, dados):
        """Reconstrói TODAS as estruturas a partir dos registros salvos."""
        with self.lock:
            self._iniciar_estruturas()
            self.prox_id_paciente = dados.get("prox_id_paciente", 1)
            self.prox_id_medico = dados.get("prox_id_medico", 1)
            self.ordem_atribuicao = dados.get("ordem_atribuicao", 0)
            self.log = [tuple(x) for x in dados.get("log", [])]
            for d in dados.get("medicos", []):
                m = Medico(d["id"], d["nome"], d["registro"])
                m.situacao = d["situacao"]
                m.concluidas = d["concluidas"]
                m.ultima_ordem = d["ultima_ordem"]
                m.ultima_atribuicao = d["ultima_atribuicao"]
                m.paciente_atual = d["paciente_atual"]
                self.medicos.inserir(m.id, m)
                if m.situacao == DISPONIVEL:
                    self.med_disp.inserir(m)
            for d in dados.get("pacientes", []):
                p = Paciente(d["id"], d["nome"], d["risco"], d["chegada"])
                p.situacao = d["situacao"]
                p.medico_id = d["medico_id"]
                p.inicio = d["inicio"]
                p.fim = d["fim"]
                p.eventos = [tuple(e) for e in d.get("eventos", [])]
                p._med_ordem_ant = d.get("med_ordem_ant")
                p._med_atrib_ant = d.get("med_atrib_ant")
                self.pacientes.inserir(p.id, p)
                self.chegada.inserir((p.chegada, p.id), p)
                if p.situacao == AGUARDANDO:
                    self.fila.inserir(p)
            self.verificar_consistencia()

    def limpar(self):
        with self.lock:
            self._iniciar_estruturas()
            self._registrar("Base de dados limpa")
            self._salvar()

    def carregar_demonstracao(self):
        """Dados FICTÍCIOS para apresentação, com chegadas fora de ordem."""
        with self.lock:
            self._iniciar_estruturas()
            salvar, self._ao_alterar = self._ao_alterar, None
            try:
                self.cadastrar_medico("Dra. Ana Lima", "CRM-F 1001")
                self.cadastrar_medico("Dr. Bruno Reis", "CRM-F 1002")
                self.cadastrar_medico("Dra. Carla Souza", "CRM-F 1003")
                self.cadastrar_medico("Dr. Diego Alves", "CRM-F 1004", INDISPONIVEL)
                hoje = datetime.now().strftime("%Y-%m-%d")
                for nome, risco, hora in [
                    ("Paciente Alfa", 3, "08:20"), ("Paciente Bravo", 1, "08:35"),
                    ("Paciente Charlie", 3, "08:05"), ("Paciente Delta", 5, "07:50"),
                    ("Paciente Eco", 2, "08:40"), ("Paciente Foxtrot", 1, "08:10"),
                    ("Paciente Golf", 3, "08:05"), ("Paciente Hotel", 4, "08:00"),
                ]:
                    self.cadastrar_paciente(nome, risco, f"{hoje}T{hora}")
            finally:
                self._ao_alterar = salvar
            self._registrar("Dados de demonstração carregados")
            self._salvar()
