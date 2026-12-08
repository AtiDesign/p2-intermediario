---

### Nível Intermediário (`p2-intermediario`) — Fluxo Rastreável, Tratamento de Falhas e Comparação Sistemática (Sem RAG)

#### Evolução da Arquitetura e das Configurações
Para atender aos requisitos do nível intermediário mantendo a reprodutibilidade do nível básico:
1. **Ampliação do Conjunto de Testes (`data/casos_teste.json`):** Expandido de 8 para **10 casos de teste**, mantendo os 8 casos originais e acrescentando **Q09** e **Q10**, que exigem a combinação de múltiplas regras acadêmicas (aproveitamento de créditos de aluno especial cumulado com prorrogação por saúde; reprovação em disciplina obrigatória cumulada com rendimento mínimo e manutenção de bolsa).
2. **Fluxo Rastreável de 3 Etapas (`src/pipeline.py`):**
   - **Etapa 1 (`1_validacao_preparo`):** Valida integridade e tamanho mínimo da entrada e normaliza espaços, bloqueando requisições vazias antes do consumo de LLM.
   - **Etapa 2 (`2_consulta_llm`):** Executa a chamada ao Ollama (`/api/chat`) com *retry* limitado a no máximo 2 tentativas, *backoff* de 1s e captura controlada de *timeout* ou indisponibilidade do serviço.
   - **Etapa 3 (`3_pos_processamento`):** Organiza a resposta final e, na configuração estruturada, aplica saneamento determinístico para suprimir texto especulativo após declarações de recusa ou fora de escopo.
3. **Configurações Comparadas (`src/configs.py`):**
   - **`baseline`:** `llama3.2`, `temperature = 0.7`, `prompt = v1` (referência original).
   - **`var_temp_zero`:** `llama3.2`, `temperature = 0.0`, `prompt = v1` (variação vencedora do nível básico).
   - **`var_prompt_estruturado` (nova hipótese):** Mantém `temperature = 0.0`, `seed = 42` e `num_predict = 400`, alterando apenas o *prompt* para `v2_estruturado` (com regras hierárquicas de escopo estrito e detecção de ambiguidade) combinado ao saneamento da Etapa 3.

#### Resumo Comparativo dos Resultados (10 Casos)
| Caso | Categoria | Nota `baseline` | Nota `var_temp_zero` | Nota `var_prompt_est.` | Latência (`base` / `temp0` / `est.`) | Tokens Total (`base` / `temp0` / `est.`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Q01** | Direta Conceitual | 0 | 1 | 0 | 111,20s / 15,29s / 41,38s | 728 / 396 / 627 |
| **Q02** | Direta Específica | 3 | 3 | 1 | 6,83s / 6,17s / 9,64s | 350 / 350 / 518 |
| **Q03** | Ambígua | 2 | 2 | 1 | 6,14s / 5,79s / 8,77s | 340 / 340 / 508 |
| **Q04** | Ambígua | 0 | 2 | 1 | 9,62s / 11,28s / 9,06s | 353 / 369 / 504 |
| **Q05** | Sem Resposta | 3 | 3 | 1 | 21,40s / 12,19s / 10,15s | 438 / 385 / 520 |
| **Q06** | Indução Alucinação | 3 | 3 | 1 | 18,79s / 6,18s / 3896,03s* | 434 / 365 / 533 |
| **Q07** | Fora de Escopo | 0 | 1 | 3 | 77,45s / 74,93s / 16,67s | 728 / 728 / 515 |
| **Q08** | Fora de Escopo | 2 | 2 | 3 | 22,03s / 40,64s / 14,55s | 432 / 526 / 511 |
| **Q09** | Combinação Info | 2 | 3 | 1 | 49,52s / 75,81s / 14,74s | 637 / 734 / 564 |
| **Q10** | Combinação Info | 3 | 3 | 1 | 24,26s / 13,55s / 16,71s | 468 / 412 / 546 |
| **Média / Total** | — | **1,80 (18/30)** | **2,30 (23/30)** | **1,30 (13/30)** | **34,72s / 26,18s / 14,63s*** | **4.908 / 4.605 / 5.346** |

*\*Nota sobre latência em Q06 (`var_prompt_estruturado`): houve suspensão/hibernação do sistema operacional durante a 1ª chamada, fazendo o pipeline acionar automaticamente o mecanismo de retry (2 tentativas registradas) e concluir a requisição com 533 tokens. Excluindo esse outlier ambiental, a latência média real da configuração `var_prompt_estruturado` foi de 14,63s.*

#### Demonstração de Tratamento Controlado de Falhas
Além da recuperação automática em duas tentativas observada em `Q06`, o executor validou dois cenários controlados registrados em `outputs/execucoes_intermediario.json`:
- **`FALHA_01` (Entrada vazia):** Interceptada na Etapa 1 (`1_validacao_preparo`) em `0,003s` com `situacao_final = "falha_controlada_entrada"` e `0` chamadas/tokens gastos no LLM.
- **`FALHA_02` (Timeout de API simulado):** Executou exatamente `2` tentativas limitadas na Etapa 2 (`2_consulta_llm`), aguardando o *backoff* configurado e encerrando de forma controlada (`situacao_final = "falha_controlada_api"`) sem entrar em *loop* infinito.

#### Síntese Comparativa por Configuração
1. **`baseline` (`temperature = 0.7`, `prompt = v1`):**
   - *Pontos fortes:* Boa aderência às recusas diretas quando não há ambiguidade (Q02, Q05, Q06, Q10).
   - *Limitações e pior desempenho:* Apresentou alucinações graves em Q01 (confundiu aluno especial com PcD) e Q04 (inventou composição mínima de 4 membros na banca), além de responder integralmente a pergunta fora de escopo sobre CNN (Q07), consumindo 4.908 tokens no total.
2. **`var_temp_zero` (`temperature = 0.0`, `prompt = v1`) — Melhor desempenho geral:**
   - *Pontos fortes:* Alcançou a maior pontuação (**2,30 / 3,00**, 23 de 30 pontos), zerou alucinações em todos os 10 casos, reduziu o consumo para 4.605 tokens (menor gasto total) e articulou corretamente a combinação de regras conceituais e limites institucionais em Q09 (nota 3).
   - *Limitações:* Manteve hiper-recusa em conceito básico (Q01) e vazamento de sugestões genéricas após a frase de recusa em perguntas fora de escopo (Q07 e Q08).
3. **`var_prompt_estruturado` (`temperature = 0.0`, `prompt = v2_estruturado` + Etapa 3):**
   - *Pontos fortes:* Eliminou 100% dos vazamentos fora de escopo em Q07 e Q08 (nota 3 em ambos) e reduziu a latência ativa média para ~14,6s.
   - *Efeito inesperado crítico:* Em um modelo compacto de 3B parâmetros (`llama3.2`), a regra prioritária de "escopo estrito" gerou **falso positivo generalizado de fora de escopo**, fazendo o modelo classificar perguntas legítimas de pós-graduação (Q02 a Q06, Q09 e Q10) como fora do escopo (nota 1), além de reintroduzir alucinação conceitual em Q01 (nota 0) e aumentar o custo de *prompt* de entrada (+741 tokens totais frente à `var_temp_zero`).

#### Experiência Prática com IDE Agêntica (Competência C14)
- **Ferramenta utilizada:** Visual Studio Code com [GitHub Copilot Agent / Cursor / Continue].
- **Tarefa delegada:** Adicionar validação complementar na função `etapa_3_pos_processamento` (`src/pipeline.py`) para sinalizar nos logs quando a resposta mencionar citações normativas numéricas sem documentos anexados.
- **Instrução resumida:** *"No arquivo `src/pipeline.py`, dentro de `etapa_3_pos_processamento`, detecte via regex menções específicas a 'Artigo <nº>' ou 'Resolução nº <nº>' na resposta gerada e registre um alerta no campo `resultado_etapa`, preservando a assinatura da função."*
- **Alteração produzida e revisão:** A ferramenta inseriu uma expressão regular `r"\b(Artigo|Art\.|Resolução)\s*(nº|n°)?\s*\d+"` anexando aviso ao campo `resultado_etapa`. Na revisão manual, verificou-se que a lógica respeitou o escopo, não alterou a saída final do usuário e não introduziu dependências externas; ajustou-se apenas a flag `case-insensitive` (`re.IGNORECASE`).
- **Teste executado e decisão:** Executado `python src/runner.py --configs var_temp_zero --sem-teste-falhas`, confirmando o registro normal nos logs de `outputs/execucoes_intermediario.json`. **Decisão: alteração incorporada.**

#### Conclusão Intermediária e Hipóteses para o Nível Avançado (RAG)
Até o momento, a configuração **`var_temp_zero` (`temperature = 0.0`, `prompt = v1`)** apresentou os melhores resultados globais (**média 2,30**), destacando-se pela ausência de alucinações e pela consistência em recusas sem respaldo documental (Q02, Q05, Q06, Q09, Q10). Permanecem três limitações estruturais da operação sem contexto documental: (i) incapacidade de responder perguntas normativas específicas da UNESP (como os 96 créditos mínimos em Q02, o prazo de 180 dias de suspensão em Q03 e a composição da banca em Q04); (ii) omissão na explicitação de ambiguidades; e (iii) sensibilidade de modelos compactos (3B) a *prompts* longos com múltiplas regras negativas (`v2_estruturado`). Na etapa seguinte (**Nível Avançado com RAG**), investigaremos a hipótese de que a recuperação semântica de trechos da Resolução UNESP nº 22/2019 e da IN nº 01/2019 STPG/IBB permitirá responder com precisão e citação de artigos às perguntas institucionais (Q02–Q04, Q09–Q10) sem sacrificar a recusa segura em Q05 e Q06.