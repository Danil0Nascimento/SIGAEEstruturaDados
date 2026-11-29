# SIGAE WEB: Relatório de Decisões Arquiteturais e Análise de Complexidade

Notação: *n* = número de atendimentos (pacientes) registrados, *f* = pacientes aguardando na fila, *d* = médicos disponíveis, *M* = médicos cadastrados.

## 1. Resumo das escolhas

| Necessidade do sistema | Estrutura escolhida | Chave | Arquivo |
|---|---|---|---|
| Busca por identificador | **Árvore Rubro-Negra** (uma para atendimentos, outra para médicos) | `id` | `sigae/estruturas/rubro_negra.py` |
| Organização por chegada | **Árvore AVL** | `(horario_chegada, id)` | `sigae/estruturas/avl.py` |
| Prioridade dos pacientes | **Heap binário de mínimo indexado** | `(risco, horario_chegada, id)` | `sigae/estruturas/heap.py` |
| Distribuição de médicos | **Heap binário de mínimo indexado** (só médicos disponíveis) | `(consultas_concluidas, ordem_ultima_atribuicao, id)` | `sigae/estruturas/heap.py` |

Todas as estruturas foram implementadas pela equipe. Não usamos `heapq`, `bisect`, `sortedcontainers` nem bibliotecas de árvore, e nenhum `dict` faz papel de índice (seção 7 deste relatório).

A camada `sigae/servico.py` (classe `SistemaSIGAE`) é a única que altera estado. Cada operação atualiza **todos** os índices envolvidos na mesma chamada, protegida por um *lock*.

---

## 2. Busca por identificador: Árvore Rubro-Negra

**Operações predominantes:** inserção (todo cadastro gera um ID) e busca por ID (ficha do paciente, concluir/cancelar/desfazer/reclassificar, histórico). Percurso em ordem de ID para resumos. Não há remoção: cancelar um atendimento só muda a sua situação, porque o histórico não pode perder registros.

| Operação | Custo | Observação |
|---|---|---|
| Inserção | **O(log n)** pior caso | no máximo 2 rotações por inserção, mais recolorações O(log n) |
| Busca | **O(log n)** pior caso | altura ≤ 2·log₂(n+1) |
| Remoção | não utilizada | registros são permanentes |
| Atualização | O(log n) | busca + alteração do registro (a chave ID nunca muda) |
| Percurso em ordem | O(n) | iterativo, com pilha explícita |

**Comportamento no pior caso:** o SIGAE gera IDs **sequenciais** (1, 2, 3, …). Para uma BST comum essa é exatamente a entrada adversa: a árvore vira uma lista e a busca passa a ser O(n). Na Rubro-Negra, com 10.000 IDs sequenciais, a altura medida foi **23** (limite teórico 2·log₂(10.001) ≈ 26,6).

**Custo de manutenção:** um campo de cor e um ponteiro `pai` por nó. O nó novo nasce RUBRO e a correção usa os Casos 1, 2 e 3 da aula (tio rubro → recoloração; tio negro em cotovelo → rotação no pai; tio negro em linha → recoloração e rotação no avô).

**Empates:** IDs são únicos por construção. Se uma chave repetida for inserida, o valor é atualizado e nada é duplicado.

**Alternativas descartadas**
- **BST comum:** degenera com IDs sequenciais. Medido: altura 9.999 e 3,1 s para inserir 10.000 IDs, contra 17 ms da RN (`scripts/caso_adverso.py`).
- **AVL:** também garante O(log n), mas é mais rígida e faz mais rotações em inserções sequenciais. Com 10.000 IDs, a inserção total foi ~48 ms contra ~17 ms da RN. Como o índice por ID recebe inserções constantes, o equilíbrio relaxado da RN é mais vantajoso. A AVL fica com o índice de chegada, onde há remoções e percursos.
- **Tabela Hash:** O(1) em média, mas O(n) no pior caso (colisões). Ela também exige redimensionamento (rehash O(n) em um único cadastro) e não oferece percurso ordenado. A RN dá garantia de pior caso, sem picos, e mantém a ordem.

---

## 3. Organização por chegada: Árvore AVL

**Operações predominantes:** inserção (cada cadastro), **percurso cronológico** (lista de pacientes, histórico, painel) e **remoção** (correção do horário de chegada = remover a chave antiga + inserir a nova).

Os pacientes podem ser registrados **fora de ordem cronológica**: quem chegou às 08:10 pode ser cadastrado depois de quem chegou às 08:30. Por isso não basta ir anexando ao final de uma lista.

| Operação | Custo |
|---|---|
| Inserção | **O(log n)** pior caso (até 2 rotações) |
| Remoção | **O(log n)** pior caso (até O(log n) rotações) |
| Busca por (chegada, id) | O(log n) |
| Percurso cronológico | O(n), em-ordem iterativo |
| Atualização (corrigir chegada) | O(log n) = remoção + inserção |

**Pior caso:** chegadas em ordem cronológica (o caso mais comum no mundo real) seriam a entrada adversa de uma BST. A AVL mantém altura ≤ 1,44·log₂ n: com 2.000 chegadas no mesmo horário, a altura medida foi 10.

**Manutenção:** um campo `altura` por nó, recalculado no caminho da operação. Fator de balanceamento FB = altura(dir) − altura(esq), como na aula, com os casos LL, RR, LR e RL.

**Empates (colisões de chave):** dois pacientes podem chegar no mesmo segundo. A chave composta `(horário, id)` é sempre única. Ninguém é sobrescrito e o desempate é o mesmo da fila (menor ID). Isso foi testado com 2.000 chegadas no mesmo horário em `test_muitas_chegadas_no_mesmo_horario`.

**Alternativas descartadas**
- **Lista encadeada ordenada:** percurso O(n) é ótimo, mas inserir fora de ordem e remover custam O(n) para achar a posição.
- **Vetor ordenado:** busca binária O(log n), mas cada inserção ou remoção desloca elementos, O(n).
- **Rubro-Negra:** funcionaria, mas teríamos que implementar a remoção da RN (bem mais complexa). A AVL é mais baixa, o que favorece buscas e percursos frequentes, e a remoção é direta (os três casos da BST mais rebalanceamento).

---

## 4. Prioridade dos pacientes: Heap de mínimo indexado

**Regra:** o risco prevalece sobre a chegada. Empate no risco → menor horário de chegada. Empate no horário → menor ID. Isso vira uma única **chave lexicográfica** `(risco, chegada, id)`. Como o ID é único, nunca há empate total e a ordem é determinística.

**Operações predominantes:** inserir (cadastro), extrair o mínimo (chamada), **remover um paciente qualquer** (cancelamento enquanto aguarda) e **atualizar a chave** (reclassificação, correção da chegada, desfazer chamada → reinserção).

"Indexado" significa que cada paciente guarda sua posição no vetor do heap (`pos_heap`). Assim, remover ou atualizar um paciente específico não exige procurá-lo no vetor.

| Operação | Custo |
|---|---|
| Inserção | **O(log f)** |
| Consultar o próximo | **O(1)** |
| Extrair o próximo (chamada) | **O(log f)** |
| Remoção arbitrária (cancelamento) | **O(log f)**, graças a `pos_heap` |
| Atualização de chave (reclassificação) | **O(log f)**: sobe ou desce |
| Listar a fila em ordem (tela) | O(f log f), heapsort numa **cópia** do vetor |

**Pior caso:** o heap é uma árvore binária **completa**, logo a altura é sempre ⌊log₂ f⌋, qualquer que seja a ordem de entrada. Não existe entrada que o degenere. Medido: 20.000 reclassificações sobre 2.000 pacientes, com média de 1,40 trocas por operação e sem duplicatas (`scripts/caso_adverso.py`).

**Manutenção:** um inteiro (`pos_heap`) por paciente, atualizado a cada troca. Um paciente está no heap **se e somente se** está "Aguardando". O método `contem()` confere isso, e `inserir()` recusa duplicatas.

**Alternativas descartadas**
- **Árvore AVL/RN com a chave de prioridade:** também daria O(log f) em tudo, mas com mais memória (ponteiros e cor/altura) e rotações. O heap, guardado num vetor, faz exatamente o que a fila precisa: o mínimo em O(1) e as demais operações em O(log f), com implementação menor.
- **Cinco filas FIFO, uma por nível de risco:** não funciona com cadastros fora de ordem cronológica (o desempate por menor chegada exigiria inserção ordenada, O(f)). Reclassificar exigiria achar o paciente na fila antiga (O(f)).
- **Lista ordenada:** extrair O(1), mas inserir e reclassificar custam O(f).
- **Heap sem índice:** cancelar ou reclassificar exigiria busca linear O(f) no vetor.

---

## 5. Distribuição de médicos: Heap de mínimo indexado

**Regra:** entre os médicos **disponíveis**, escolher o de **menor número de consultas concluídas**. Empate → o que está **há mais tempo sem receber paciente**. Empate → **menor ID**. Chave: `(concluidas, ordem_ultima_atribuicao, id)`.

`ordem_ultima_atribuicao` é um **relógio lógico** (contador global incrementado a cada chamada). Usamos o contador em vez do horário de parede porque duas chamadas no mesmo segundo teriam horários iguais. O contador é estritamente crescente. O valor 0 significa "nunca recebeu paciente", portanto há mais tempo do que qualquer outro. O horário real também é guardado e exibido na tela.

Só médicos **Disponíveis** ficam no heap. Assim, um médico ocupado ou indisponível **nunca pode ser escalado**, porque simplesmente não está lá.

| Evento | Ação no heap | Custo |
|---|---|---|
| Chamada | `extrair_min()` → médico fica "Em atendimento" | O(log d) |
| Conclusão | `concluidas += 1`, depois `inserir()` | O(log d) |
| Cancelamento / desfazer | `inserir()` sem incrementar | O(log d) |
| Ficar indisponível | `remover()` pelo índice | O(log d) |
| Ficar disponível | `inserir()` | O(log d) |

A chave de um médico só muda **enquanto ele está fora do heap** (ocupado). Por isso nunca é preciso reordenar um médico que está dentro dele.

**Alternativas descartadas**
- **Varredura linear de todos os médicos a cada chamada:** O(M) por chamada. Simples, mas não escala e não justifica uma estrutura.
- **Árvore AVL ordenada pela carga:** O(log d) também, porém mais pesada. Precisaríamos só do mínimo, e isso o heap entrega em O(1).

---

## 6. Regras de negócio e consistência

| Situação | Comportamento implementado |
|---|---|
| Chamada sem médico disponível | Erro de validação **antes** de qualquer remoção. O paciente continua na fila |
| Chamada com fila vazia | Erro de validação. Nenhum médico é alterado |
| Concluir | Paciente → Concluído. **Só aqui** `concluidas` do médico é incrementado. Médico volta ao heap |
| Desfazer chamada | Paciente volta ao heap com a **mesma chave** (mesma posição relativa). O médico volta ao heap e recupera a `ultima_atribuicao` anterior, como se a chamada não tivesse existido. Não conta como atendimento |
| Cancelar aguardando | Remoção O(log f) do heap. O registro continua nas árvores (histórico) |
| Cancelar em atendimento | Médico liberado **sem** incrementar o contador. Ele conta como "recebeu paciente" (a `ultima_atribuicao` é mantida, porque de fato recebeu) |
| Reclassificar | Só para quem está Aguardando. Atualiza a chave no heap **no mesmo objeto**, sem criar registro novo |
| Alterar disponibilidade | Bloqueado enquanto o médico estiver "Em atendimento" (respeita a consulta em andamento) |
| Registro profissional repetido | Recusado |
| Qualquer erro de validação | Exceção `ErroValidacao` lançada **antes** de qualquer mutação, então nenhum dado é alterado (teste `test_operacoes_invalidas_nao_alteram_dados`) |

**Invariantes verificados por `SistemaSIGAE.verificar_consistencia()`**, chamado ao fim de praticamente todos os testes e ao carregar os dados do disco:
1. RN válida (raiz negra, sem rubro com filho rubro, altura-negra constante, ponteiros `pai` corretos). AVL válida (FB ∈ {−1, 0, +1}, alturas corretas). Heaps válidos (propriedade de heap e `pos_heap` corretos).
2. Mesmo número de registros na RN e na AVL, sem IDs duplicados e sem registros órfãos (cada nó da AVL aponta para o mesmo objeto da RN).
3. Paciente está na fila ⇔ situação = Aguardando. Médico está no heap ⇔ situação = Disponível.
4. Paciente em atendimento ⇔ médico com `paciente_atual` apontando para ele.

**Persistência:** salvamos em JSON apenas os **registros**. As estruturas são **reconstruídas** por inserções na carga, de modo que o arquivo nunca guarda ponteiros e não há como um índice salvo divergir dos registros. A gravação é atômica (`.tmp` + `os.replace`), então uma queda no meio da escrita não corrompe o arquivo.

---

## 7. Recursos auxiliares da linguagem e seus limites

O enunciado permite recursos auxiliares desde que expliquemos a função de cada um:

| Recurso | Onde | Função | Por que não substitui a estrutura |
|---|---|---|---|
| `list` | vetor interno do heap | armazenamento contíguo indexado (o "array") | toda a lógica de heap (subir, descer, remover, atualizar, índice) é nossa |
| `list` | pilha do percurso em-ordem | evita recursão profunda | só guarda o caminho atual (O(altura)) |
| `dict` | `para_dict()` / JSON, constante `RISCOS`, contagem do painel | serialização e rótulos | nenhum índice de busca usa `dict` |
| `threading.RLock` | `SistemaSIGAE` | serializa requisições simultâneas do Flask | garante que os índices sejam atualizados juntos |
| Comparação de tuplas | chaves compostas | ordem lexicográfica `(risco, chegada, id)` | a estrutura continua sendo nossa, só a comparação é nativa |

**Limites conhecidos (conscientes):**
- A verificação de registro profissional duplicado percorre os médicos: O(M). É uma operação rara (cadastro de médico) sobre um conjunto pequeno. Um segundo índice RN por registro resolveria em O(log M).
- Listas filtradas (concluídos, ativos, pacientes de um médico) percorrem a AVL em O(n). São telas de consulta, não operações críticas.
- A posição de um paciente na fila (ficha do paciente) é calculada sobre a lista ordenada: O(f log f).

---

## 8. Complexidade das operações do sistema

| Operação do SIGAE | Estruturas envolvidas | Custo |
|---|---|---|
| Cadastrar paciente | RN + AVL + heap | O(log n) |
| Buscar atendimento/médico por ID | RN | O(log n) / O(log M) |
| Reclassificar | RN (busca) + heap (atualizar) | O(log n) |
| Corrigir horário de chegada | RN + AVL (remover/inserir) + heap | O(log n) |
| Cancelar | RN + heap (remover) ou heap de médicos | O(log n) |
| Chamar próximo paciente | 2 heaps (extrair mínimo) | O(log f + log d) |
| Concluir consulta | RN + heap de médicos | O(log n + log d) |
| Desfazer chamada | RN + 2 heaps | O(log n + log d) |
| Alterar disponibilidade | RN + heap de médicos | O(log M) |
| Listar por chegada | AVL em-ordem | O(n) |
| Listar fila em ordem de chamada | cópia do heap | O(f log f) |
| Recarregar do disco | reinserções | O(n log n) |

---

## 9. Testes e evidências (seção 7 do enunciado)

Rodar com `python -m pytest -v`. A saída está em `docs/evidencias_testes.txt`.

| Exigência | Teste |
|---|---|
| Pacientes fora de ordem cronológica, prioridades repetidas, ordem efetiva de chamada | `test_regras.py::test_ordem_de_chamada_com_chegadas_fora_de_ordem` |
| ≥ 3 médicos com o mesmo total, todos os desempates | `test_desempate_de_medicos`, `test_desempate_final_por_menor_id` |
| Chamadas simultâneas, conclusão, médicos indisponíveis, distribuição da carga | `test_chamadas_simultaneas_e_distribuicao_de_carga`, `test_nao_pode_ficar_indisponivel_em_atendimento`, `test_sem_medico_nao_remove_paciente` |
| Contador só na conclusão (cancelar/desfazer não contam) | `test_contador_so_incrementa_na_conclusao`, `test_desfazer_restaura_fila_e_medico` |
| Busca, cancelamento e reclassificação após várias atualizações, sem duplicados | `test_reclassificacao_cancelamento_e_busca`, `test_operacoes_invalidas_nao_alteram_dados` |
| Caso adverso | `test_caso_adverso.py` (IDs ordenados, colisões de horário, muitas reclassificações) e `scripts/caso_adverso.py` |
| Estruturas isoladas | `test_estruturas.py` (casos da aula da RN, rotações LL/RR/LR/RL da AVL, operações aleatórias contra um modelo) |
| Interface web e persistência | `test_web.py`, `test_persistencia_reconstroi_estruturas` |

### Caso adverso: resultados observados (`python scripts/caso_adverso.py`)

| 10.000 IDs **sequenciais** | Altura | Passos para buscar o último ID | Tempo de inserção |
|---|---|---|---|
| BST comum (descartada) | **9.999** | **10.000** | ~3.100 ms |
| Rubro-Negra (escolhida) | 23 | 24 | ~17 ms |
| AVL | 13 | 14 | ~48 ms |

Com IDs **aleatórios**, a BST fica com altura 29, ou seja, ela só é ruim justamente no padrão que o SIGAE produz. A RN mantém o melhor tempo de inserção nos dois cenários, o que confirma a escolha para o índice por ID. A AVL é a mais baixa, o que confirma a escolha para a estrutura de percurso e remoção.

Heap indexado: 2.000 pacientes e 20.000 reclassificações tentadas (~16 mil efetivas) em ~130 ms, com média de 1,4 troca por operação (log₂ 2000 ≈ 11) e nenhuma duplicata.
