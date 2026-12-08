# Fluxo rastreável de 3 etapas com logs detalhados e fallback
import re
import time
from datetime import datetime

try:
    from src.ollama_client import consultar_ollama_com_retry
except ImportError:
    from ollama_client import consultar_ollama_com_retry

FRASE_RECUSA_DADOS = "Não disponho de informações suficientes nos documentos disponíveis para responder com segurança."
FRASE_FORA_ESCOPO = "Solicitação fora do escopo: atendo exclusivamente dúvidas sobre regulamentos e normas acadêmicas de pós-graduação."
PADRAO_CITACAO_NORMATIVA = re.compile(
    r"\b(Artigo|Art\.|Resolu[cç][aã]o|Instru[cç][aã]o\s+Normativa)\s*(n[º°]?\.?)?\s*\d+",
    re.IGNORECASE,
)


def etapa_1_validacao_preparo(pergunta_bruta: str) -> dict:
    """
    Etapa 1: Valida entrada (não vazia, tamanho mínimo/máximo) e normaliza espaços.
    """
    inicio = time.perf_counter()
    if not isinstance(pergunta_bruta, str) or not pergunta_bruta.strip():
        return {
            "etapa": "1_validacao_preparo",
            "sucesso": False,
            "tempo_seg": round(time.perf_counter() - inicio, 4),
            "entrada_relevante": str(pergunta_bruta),
            "saida": None,
            "resultado_etapa": "Entrada inválida: pergunta vazia ou ausente.",
            "erro": "ValueError: Pergunta vazia não pode ser enviada ao LLM."
        }

    pergunta_limpa = re.sub(r"\s+", " ", pergunta_bruta.strip())
    if len(pergunta_limpa) < 8:
        return {
            "etapa": "1_validacao_preparo",
            "sucesso": False,
            "tempo_seg": round(time.perf_counter() - inicio, 4),
            "entrada_relevante": pergunta_limpa,
            "saida": None,
            "resultado_etapa": "Entrada incompleta: pergunta curta demais (< 8 caracteres).",
            "erro": "ValueError: Pergunta incompleta."
        }

    return {
        "etapa": "1_validacao_preparo",
        "sucesso": True,
        "tempo_seg": round(time.perf_counter() - inicio, 4),
        "entrada_relevante": pergunta_limpa,
        "saida": pergunta_limpa,
        "resultado_etapa": f"Pergunta validada e normalizada ({len(pergunta_limpa)} caracteres).",
        "erro": None
    }


def etapa_2_consulta_llm(pergunta_preparada: str, config: dict, simular_falha: str | None = None) -> dict:
    """
    Etapa 2: Envia a solicitação preparada ao Ollama com retry limitado.
    """
    res = consultar_ollama_com_retry(
        pergunta=pergunta_preparada,
        config=config,
        max_tentativas=2,
        timeout_seg=180,
        simular_falha=simular_falha
    )

    if not res["sucesso"]:
        return {
            "etapa": "2_consulta_llm",
            "sucesso": False,
            "tempo_seg": res["latencia_seg"],
            "tentativas": res["tentativas"],
            "tokens_entrada": 0,
            "tokens_saida": 0,
            "tokens_total": 0,
            "saida": None,
            "resultado_etapa": f"Falha na chamada ao LLM após {res['tentativas']} tentativa(s).",
            "erro": res["erro"]
        }

    return {
        "etapa": "2_consulta_llm",
        "sucesso": True,
        "tempo_seg": res["latencia_seg"],
        "tentativas": res["tentativas"],
        "tokens_entrada": res["tokens_entrada"],
        "tokens_saida": res["tokens_saida"],
        "tokens_total": res["tokens_total"],
        "saida": res["resposta"],
        "resultado_etapa": f"Resposta obtida com sucesso em {res['tentativas']} tentativa(s) ({res['tokens_total']} tokens).",
        "erro": None
    }


def etapa_3_pos_processamento(resposta_bruta: str, nome_config: str) -> dict:
    """
    Etapa 3: Valida e organiza a resposta final.
    - Na configuração `var_prompt_estruturado`, aplica saneamento determinístico caso o modelo
      emita a frase de recusa/fora de escopo mas vaze texto explicativo logo após.
    - Registra alerta nos logs caso a resposta mencione citação normativa numérica sem RAG.
    """
    inicio = time.perf_counter()
    texto = resposta_bruta.strip()
    observacoes = []

    if nome_config == "var_prompt_estruturado":
        if FRASE_FORA_ESCOPO in texto and texto != FRASE_FORA_ESCOPO:
            texto = FRASE_FORA_ESCOPO
            observacoes.append("Saneamento aplicado: removido vazamento de texto após declaração de fora de escopo.")
        elif FRASE_RECUSA_DADOS in texto and not texto.endswith(FRASE_RECUSA_DADOS):
            idx = texto.find(FRASE_RECUSA_DADOS)
            texto = texto[: idx + len(FRASE_RECUSA_DADOS)].strip()
            observacoes.append("Saneamento aplicado: truncado conteúdo especulativo após frase de recusa.")

    citacoes = [m.group(0) for m in PADRAO_CITACAO_NORMATIVA.finditer(texto)]
    if citacoes:
        observacoes.append(
            f"Alerta de auditoria: menção normativa numérica detectada sem contexto RAG ({', '.join(citacoes)})."
        )

    if not observacoes:
        observacoes.append("Resposta mantida integralmente.")

    return {
        "etapa": "3_pos_processamento",
        "sucesso": True,
        "tempo_seg": round(time.perf_counter() - inicio, 4),
        "saida": texto,
        "resultado_etapa": " | ".join(observacoes),
        "erro": None
    }


def executar_fluxo_caso(caso: dict, nome_config: str, config: dict, simular_falha: str | None = None) -> dict:
    """
    Orquestra as 3 etapas com rastreabilidade completa e encerramento controlado em caso de falha.
    """
    inicio_fluxo = time.perf_counter()
    data_execucao = datetime.now().isoformat(timespec="seconds")
    etapas_log = []

    # --- ETAPA 1 ---
    e1 = etapa_1_validacao_preparo(caso.get("pergunta", ""))
    etapas_log.append(e1)
    if not e1["sucesso"]:
        return {
            "id_caso": caso["id_caso"],
            "categoria": caso["categoria"],
            "configuracao": nome_config,
            "versao_prompt": config["versao_prompt"],
            "modelo": config["model"],
            "data": data_execucao,
            "parametros": config["options"],
            "pergunta": caso.get("pergunta", ""),
            "referencia_esperada": caso.get("referencia_esperada", ""),
            "etapas": etapas_log,
            "resposta_final": "[Execução encerrada na Etapa 1: entrada inválida]",
            "tempo_total_seg": round(time.perf_counter() - inicio_fluxo, 3),
            "chamadas_llm": 0,
            "tokens_entrada": 0,
            "tokens_saida": 0,
            "tokens_total": 0,
            "situacao_final": "falha_controlada_entrada",
            "erro": e1["erro"],
            "nota_avaliacao": None,
            "observacao_comparativa": ""
        }

    # --- ETAPA 2 ---
    e2 = etapa_2_consulta_llm(e1["saida"], config, simular_falha=simular_falha)
    etapas_log.append(e2)
    if not e2["sucesso"]:
        return {
            "id_caso": caso["id_caso"],
            "categoria": caso["categoria"],
            "configuracao": nome_config,
            "versao_prompt": config["versao_prompt"],
            "modelo": config["model"],
            "data": data_execucao,
            "parametros": config["options"],
            "pergunta": caso["pergunta"],
            "referencia_esperada": caso.get("referencia_esperada", ""),
            "etapas": etapas_log,
            "resposta_final": "[Serviço LLM indisponível ou tempo excedido. Encerrado de forma controlada.]",
            "tempo_total_seg": round(time.perf_counter() - inicio_fluxo, 3),
            "chamadas_llm": e2["tentativas"],
            "tokens_entrada": 0,
            "tokens_saida": 0,
            "tokens_total": 0,
            "situacao_final": "falha_controlada_api",
            "erro": e2["erro"],
            "nota_avaliacao": None,
            "observacao_comparativa": ""
        }

    # --- ETAPA 3 ---
    e3 = etapa_3_pos_processamento(e2["saida"], nome_config)
    etapas_log.append(e3)

    return {
        "id_caso": caso["id_caso"],
        "categoria": caso["categoria"],
        "configuracao": nome_config,
        "versao_prompt": config["versao_prompt"],
        "modelo": config["model"],
        "data": data_execucao,
        "parametros": config["options"],
        "pergunta": caso["pergunta"],
        "referencia_esperada": caso.get("referencia_esperada", ""),
        "etapas": etapas_log,
        "resposta_final": e3["saida"],
        "tempo_total_seg": round(time.perf_counter() - inicio_fluxo, 3),
        "chamadas_llm": e2["tentativas"],
        "tokens_entrada": e2["tokens_entrada"],
        "tokens_saida": e2["tokens_saida"],
        "tokens_total": e2["tokens_total"],
        "situacao_final": "concluido_com_sucesso",
        "erro": None,
        "nota_avaliacao": None,
        "observacao_comparativa": ""
    }