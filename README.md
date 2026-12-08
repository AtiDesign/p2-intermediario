# p2-intermediario

# Sistema de Apoio à Consulta de Regulamentos de Pós-Graduação via LLM e RAG

Assistente acadêmico desenvolvido para apoiar discentes, docentes e secretarias na consulta e interpretação de normas de Pós-Graduação *Stricto Sensu* (Mestrado e Doutorado) com base nos documentos normativos da **UNESP**, executado 100% localmente via **Ollama**.

## Status do Desenvolvimento
- [x] **Nível Básico (`p2-basico`):** Protótipo inicial com conjunto de 8 casos de teste, comparação de temperatura (`0.7` vs `0.0`) e análise inicial de alucinações e recusas.
- [x] **Nível Intermediário (`p2-intermediario`):** Fluxo rastreável em 3 etapas, tratamento controlado de falhas (*retry* limitado e validação de entrada), ampliação para 10 casos de teste, comparação sistemática de 3 configurações e auditoria normativa na etapa de pós-processamento.
- [ ] **Nível Avançado (`p2-avancado`):** Indexação vetorial e recuperação semântica (RAG) sobre os regulamentos oficiais da UNESP.

---

## Estrutura do Projeto

```text
.
├── data/
│   ├── corpus_referencia/
│   │   ├── regimento_geral_pos.pdf         # Resolução UNESP nº 22/2019 (Regimento Geral da PG)
│   │   └── normas_complementares_pos.pdf   # IN nº 01/2019 STPG/IBB/UNESP (Alunos Especiais)
│   └── casos_teste.json                    # 10 casos de teste + 2 cenários controlados de falha
├── outputs/
│   ├── execucoes_intermediario.json        # Logs rastreáveis detalhados por etapa
│   └── tabela_comparativa_interm.csv       # Planilha consolidada para avaliação comparativa
├── src/
│   ├── __init__.py
│   ├── configs.py                          # Prompts versionados e configurações experimentais
│   ├── ollama_client.py                    # Cliente HTTP com retry, backoff e controle de timeout
│   ├── pipeline.py                         # Orquestração rastreável em 3 etapas + auditoria
│   └── runner.py                           # Executor principal dos experimentos e gerador de logs
├── .gitignore
├── README.md
├── RELATORIO_EXECUCAO.md                   # Documentação técnica completa e análise de resultados
└── requirements.txt
```

---

## Pré-requisitos e Instalação

1. **Ollama instalado e em execução local** com o modelo `llama3.2` baixado:
```powershell
ollama pull llama3.2
ollama list
```

2. **Python 3.11+** com ambiente virtual ativo e instalação das dependências:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## Como Executar

### Execução completa do Nível Intermediário (10 casos × 3 configurações + 2 falhas)
```powershell
python src/runner.py
```

### Execução parcial (opcional, para testes rápidos)
```powershell
python src/runner.py --configs var_temp_zero --sem-teste-falhas
```

### Saídas Geradas
Os artefatos gerados são salvos automaticamente em:
- `outputs/execucoes_intermediario.json` (logs detalhados etapa por etapa)
- `outputs/tabela_comparativa_interm.csv` (tabela consolidada para análise)

Para consultar a análise detalhada dos resultados, métricas e decisões de engenharia, acesse [`RELATORIO_EXECUCAO.md`](RELATORIO_EXECUCAO.md).