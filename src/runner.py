# Executor via CLI (suporta filtrar config e simular falhas)
import argparse
import csv
import json
from pathlib import Path
from configs import CONFIGS
from pipeline import executar_fluxo_caso

BASE_DIR = Path(__file__).resolve().parent.parent
CAMINHO_CASOS = BASE_DIR / "data" / "casos_teste.json"
DIR_OUTPUTS = BASE_DIR / "outputs"


def carregar_casos() -> list:
    with open(CAMINHO_CASOS, "r", encoding="utf-8") as f:
        return json.load(f)


def executar_experimento(configs_selecionadas: list[str], incluir_teste_falhas: bool = True):
    DIR_OUTPUTS.mkdir(parents=True, exist_ok=True)
    casos = carregar_casos()
    registros = []

    print(f"Iniciando Nível Intermediário: {len(casos)} casos em {len(configs_selecionadas)} configurações...\n")

    for nome_config in configs_selecionadas:
        config = CONFIGS[nome_config]
        print(f"=== Configuração: {nome_config} (Prompt: {config['versao_prompt']} | Temp: {config['options']['temperature']}) ===")
        for caso in casos:
            print(f"  -> {caso['id_caso']} ({caso['categoria']})...", end=" ", flush=True)
            reg = executar_fluxo_caso(caso, nome_config, config)
            registros.append(reg)
            print(f"[{reg['situacao_final']}] ({reg['tempo_total_seg']}s | {reg['tokens_total']} tokens)")
        print()

    # Demonstração obrigatória de tratamento controlado de falhas (Etapa 1 e Etapa 2)
    if incluir_teste_falhas:
        print("=== Demonstração Controlada de Tratamento de Falhas ===")
        config_padrao = CONFIGS["var_prompt_estruturado"]

        caso_vazio = {
            "id_caso": "FALHA_01",
            "categoria": "teste_falha_entrada_vazia",
            "pergunta": "   ",
            "referencia_esperada": "Encerrar na Etapa 1 sem chamar o LLM."
        }
        reg_f1 = executar_fluxo_caso(caso_vazio, "var_prompt_estruturado", config_padrao)
        registros.append(reg_f1)
        print(f"  -> FALHA_01 (entrada vazia): [{reg_f1['situacao_final']}] -> {reg_f1['erro']}")

        caso_api = {
            "id_caso": "FALHA_02",
            "categoria": "teste_falha_timeout_api",
            "pergunta": "Qual o prazo de matrícula para aluno regular?",
            "referencia_esperada": "Realizar 2 tentativas limitadas e encerrar de forma controlada."
        }
        reg_f2 = executar_fluxo_caso(caso_api, "var_prompt_estruturado", config_padrao, simular_falha="timeout")
        registros.append(reg_f2)
        print(f"  -> FALHA_02 (timeout simulado): [{reg_f2['situacao_final']}] ({reg_f2['chamadas_llm']} tentativas) -> {reg_f2['erro']}\n")

    caminho_json = DIR_OUTPUTS / "execucoes_intermediario.json"
    with open(caminho_json, "w", encoding="utf-8") as f:
        json.dump(registros, f, ensure_ascii=False, indent=2)

    caminho_csv = DIR_OUTPUTS / "tabela_comparativa_interm.csv"
    campos_csv = [
        "id_caso", "categoria", "configuracao", "versao_prompt", "data",
        "situacao_final", "chamadas_llm", "tempo_total_seg", "tokens_total",
        "erro", "pergunta", "referencia_esperada", "resposta_final",
        "nota_avaliacao", "observacao_comparativa"
    ]
    with open(caminho_csv, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=campos_csv, delimiter=";", extrasaction="ignore")
        writer.writeheader()
        for reg in registros:
            writer.writerow(reg)

    print(f"Concluído! Artefatos salvos em:\n - {caminho_json}\n - {caminho_csv}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Executor do Nível Intermediário (Fluxo Rastreável)")
    parser.add_argument(
        "--configs",
        nargs="+",
        choices=list(CONFIGS.keys()),
        default=list(CONFIGS.keys()),
        help="Selecione quais configurações executar (padrão: todas)."
    )
    parser.add_argument(
        "--sem-teste-falhas",
        action="store_true",
        help="Desativa os 2 casos de demonstração controlada de falhas."
    )
    args = parser.parse_args()
    executar_experimento(args.configs, incluir_teste_falhas=not args.sem_teste_falhas)