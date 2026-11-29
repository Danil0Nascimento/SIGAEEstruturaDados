# SIGAE WEB

**Sistema Inteligente de Gerenciamento de Atendimentos de Emergência.** Trabalho final de Estrutura de Dados Avançados (Universidade de Vassouras, Engenharia de Software).

> Simulação exclusivamente acadêmica, sem finalidade assistencial. Todos os dados são fictícios.

**Integrantes do grupo**

| Nome | Matrícula |
|---|---|
| Danilo Lorran da Conceição Nascimento | 202515057 |

- Linguagem: **Python 3.10 ou superior** (testado no 3.13)
- Web: **Flask** (servidor, rotas e templates HTML/CSS)
- Estruturas de dados (implementação própria, sem `heapq`, sem bibliotecas de árvore):
  **Árvore Rubro-Negra**, **Árvore AVL** e **Heap Binário de Mínimo Indexado**

As decisões de arquitetura, a análise de complexidade e as alternativas descartadas estão em **[RELATORIO.md](RELATORIO.md)**. A versão para entrega, com capa e sumário, é **[docs/Relatorio_SIGAE_WEB.pdf](docs/Relatorio_SIGAE_WEB.pdf)**.

---

## 1. Como executar em outro computador (sem Docker)

### Pré-requisito
Instale o **Python 3.10 ou superior** em https://www.python.org/downloads/.
No Windows, marque **"Add python.exe to PATH"** durante a instalação.

### Obter o código
Clone o repositório (ou extraia o .zip) e entre na pasta:
```bash
git clone <url-do-repositorio>
cd <pasta-do-repositorio>
```
As pastas `.venv/` (ambiente virtual) e `dados/` (base local) não vão para o git. Cada computador cria a sua na primeira execução.

### Opção A: script automático
- **Windows:** dê dois cliques em `iniciar_windows.bat`
- **Linux/macOS:** `sh iniciar_linux_mac.sh`

O script cria o ambiente virtual `.venv`, instala o `requirements.txt` e abre o sistema em **http://127.0.0.1:5000**.

### Opção B: passo a passo manual

Windows (PowerShell):
```powershell
cd caminho\para\TrabDanilo
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```
> Se o PowerShell bloquear o `Activate.ps1`, rode antes:
> `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`
> Outra opção é pular a ativação e usar `.\.venv\Scripts\python.exe` no lugar de `python`.

Linux/macOS:
```bash
cd caminho/para/TrabDanilo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Depois abra **http://127.0.0.1:5000** no navegador.

Opções do `app.py`:

| Opção | Efeito |
|---|---|
| `--porta 8080` | usa outra porta |
| `--rede` | aceita acesso de outros computadores da mesma rede (`http://IP-DA-MAQUINA:5000`) |
| `--dados arquivo.json` | usa outro arquivo de dados |

Os dados ficam salvos em `dados/sigae.json` e são recarregados quando o servidor reinicia. Para começar do zero, apague esse arquivo ou use o botão **"Limpar todos os dados"** no painel.

> **Não copie a pasta `.venv` para outro computador.** Ela é específica de cada máquina. Leve só o código e rode a instalação de novo.

> O servidor **não recarrega sozinho** quando o código muda. Depois de editar algum arquivo, pare com `Ctrl+C` e rode `python app.py` de novo.

### Problemas comuns

| Sintoma | Solução |
|---|---|
| `python` não é reconhecido (Windows) | Reinstale o Python marcando "Add python.exe to PATH", ou use `py -3` no lugar de `python` |
| Erro de versão ao instalar o `requirements.txt` | Confira com `python --version`: é preciso Python 3.10 ou superior |
| `Activate.ps1` bloqueado | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, ou use `.\.venv\Scripts\python.exe` direto |
| Porta 5000 ocupada | `python app.py --porta 8080` e abra http://127.0.0.1:8080 |
| Sem internet na máquina da apresentação | Em outra máquina **com o mesmo sistema operacional e a mesma versão do Python**, rode `pip download -r requirements.txt -d pacotes`. Leve a pasta `pacotes` e instale com `pip install --no-index --find-links pacotes -r requirements.txt` |
| Quero começar com a base vazia | Pare o servidor e apague `dados/sigae.json` |

---

## 2. Rodar os testes

Com o ambiente virtual ativo:
```bash
python -m pytest -v
```
Para ver o caso adverso com números (BST × Rubro-Negra × AVL e heap sob muitas atualizações):
```bash
python scripts/caso_adverso.py
```
A saída de uma execução está em [docs/evidencias_testes.txt](docs/evidencias_testes.txt).

---

## 3. Funcionalidades (seção 5 do enunciado)

| Tela | O que faz |
|---|---|
| **Painel** | Totais por situação, fila na ordem efetiva de chamada, médicos disponíveis/ocupados, atendimentos em andamento (concluir / desfazer / cancelar), botão **Chamar próximo paciente**, log de operações, dados de demonstração |
| **Pacientes & Triagem** | Cadastro com ID automático, risco de 1 a 5 e horário de chegada (vazio = agora). Lista por ordem de chegada, reclassificação, cancelamento e filtro por situação. Na ficha do paciente: correção do horário de chegada e histórico de eventos |
| **Médicos** | Cadastro (ID automático, nome, registro fictício, situação), alteração de disponibilidade (bloqueada durante consulta), consultas concluídas, última atribuição e ordem de escala |
| **Histórico** | Busca por ID (paciente ou médico), todos os atendimentos por chegada, atendimentos concluídos e quantidade por médico |
| **Estruturas** | Visualização ao vivo da Rubro-Negra (cores), da AVL (fator de balanceamento) e dos vetores internos dos heaps. Útil na defesa |

Operações críticas (concluir, cancelar, desfazer, indisponibilizar, limpar dados) pedem confirmação. Erros de validação mostram mensagem e **não alteram nenhum dado**.

### Roteiro rápido para a apresentação
1. No painel, clique em **Carregar dados de demonstração**: 4 médicos (1 indisponível) e 8 pacientes cadastrados **fora de ordem cronológica** e com riscos repetidos.
2. Veja a fila: os dois "Emergência" vêm primeiro. Charlie (#3) e Golf (#7) chegaram no mesmo horário com o mesmo risco, e quem sai antes é o menor ID.
3. Clique em **Chamar** 3 vezes. Os 3 médicos disponíveis ficam ocupados. Na 4ª chamada aparece "Nenhum médico disponível" e o paciente continua na fila.
4. Conclua as consultas e veja o contador e a ordem de escala em **Médicos**.
5. Abra **Estruturas** para mostrar as árvores e os heaps.

---

## 4. Estrutura do projeto

```
app.py                     ponto de entrada (python app.py)
requirements.txt           dependências com versões fixas
iniciar_windows.bat        instala e inicia (Windows)
iniciar_linux_mac.sh       instala e inicia (Linux/macOS)
sigae/
  estruturas/
    rubro_negra.py         Árvore Rubro-Negra: índice por ID
    avl.py                 Árvore AVL: ordem de chegada
    heap.py                Heap de mínimo indexado: fila de prioridade e escala de médicos
    bst.py                 BST comum: alternativa descartada, usada só no caso adverso
  servico.py               regras de negócio e consistência entre os índices
  persistencia.py          salvar/carregar JSON (gravação atômica)
  web.py                   rotas Flask
  templates/, static/      interface HTML/CSS
tests/                     testes automatizados (pytest)
scripts/caso_adverso.py    medições do caso adverso
docs/evidencias_testes.txt saída dos testes e do caso adverso
docs/Relatorio_SIGAE_WEB.pdf relatório em PDF para entrega
RELATORIO.md               decisões arquiteturais e análise de complexidade
```
