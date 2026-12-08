# Relatório de Execução — Sistema de Apoio à Consulta de Regulamentos de Pós-Graduação via LLM

## 1. Delimitação do Projeto (Corpus de Referência)
- **Objetivo do Sistema:** Assistente acadêmico para apoiar discentes, docentes e secretarias na consulta e interpretação de normas e regulamentos de programas de Pós-Graduação *Stricto Sensu* (Mestrado e Doutorado).
- **Escopo Positivo:** Esclarecimento conceitual de categorias discentes, créditos, matrícula, trancamento, prazos, banca examinadora e aproveitamento de créditos, operando exclusivamente sobre documentos oficiais fornecidos e recusando afirmações não fundamentadas.
- **Fora de Escopo:** Programação e configurações técnicas de IA/Python, serviços públicos externos (ex.: Detran/IPVA) e assuntos administrativos sem relação com pós-graduação.
- **Corpus de Referência (`data/corpus_referencia/`):**
  1. `data/corpus_referencia/regimento_geral_pos.pdf` — Resolução UNESP nº 22, de 13 de março de 2019 (Dispõe sobre o Regimento Geral da Pós-Graduação da Unesp).
  2. `data/corpus_referencia/normas_complementares_pos.pdf` — Instrução Normativa nº 01/2019 STPG/IBB/UNESP (Dispõe sobre critérios e normas que regem as matrículas de alunos especiais nos cursos de Mestrado e Doutorado Acadêmicos).
- **Nota Arquitetural por Etapa:** Nas etapas `p2-basico` e `p2-intermediario`, os PDFs acima permanecem versionados no repositório como base normativa do gabarito (`referencia_esperada`), enquanto o sistema opera propositalmente **sem RAG** para isolar e medir o comportamento intrínseco do modelo local, dos *prompts* e do controle de falhas. A indexação e recuperação semântica desses documentos será introduzida no nível avançado (`p2-avancado`).

---

## 2. Ambiente Computacional e Procedimentos de Reprodução
- **Hardware e SO:** Windows 11 (Execução local via PowerShell / VS Code).
- **Runtime e Dependências:** Python 3.11+ com ambiente virtual `.venv` e biblioteca `requests>=2.31.0` (`requirements.txt`).
- **Motor de Inferência Local:** Ollama (`http://localhost:11434/api/chat`) utilizando o modelo `llama3.2:latest` (3B parâmetros, 2.0 GB).

### Passo a Passo para Reprodução
```powershell
# 1. Conferir se o serviço Ollama está ativo e o modelo baixado
ollama list

# 2. Criar e ativar o ambiente virtual Python
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Executar o experimento completo do Nível Intermediário (10 casos x 3 configs + 2 testes de falha)
python src/runner.py