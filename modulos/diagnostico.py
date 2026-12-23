import importlib.util
import json
import os
import shutil

import yaml

from modulos.conhecimento import auditar_integridade_conhecimentos
from modulos.configuracao import ARQUIVO_CONFIG
from modulos.memoria import (
    ARQUIVO_PERFIL,
    ARQUIVO_MEMORIA,
    ARQUIVO_RESUMO,
)
from modulos.planejador import ARQUIVO_PLANOS


PASTA_PROJETO = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

ARQUIVO_CONHECIMENTO = os.path.join(
    PASTA_PROJETO,
    "conhecimento.json"
)


def verificar_arquivo_json(caminho, estrutura):
    if not os.path.isfile(caminho):
        return "AUSENTE"

    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)

        if not isinstance(dados, estrutura):
            return "ESTRUTURA INVÁLIDA"

        return "OK"

    except json.JSONDecodeError:
        return "JSON CORROMPIDO"

    except OSError:
        return "ERRO DE LEITURA"


def verificar_configuracao():
    try:
        with open(ARQUIVO_CONFIG, "r", encoding="utf-8") as arquivo:
            config = yaml.safe_load(arquivo)

        if not isinstance(config, dict):
            return "CONFIGURAÇÃO INVÁLIDA"

        secoes = ("assistente", "ia", "memoria", "voz", "sistema")

        ausentes = [
            secao for secao in secoes
            if not isinstance(config.get(secao), dict)
        ]

        if ausentes:
            return "SEÇÕES AUSENTES: " + ", ".join(ausentes)

        if not config["ia"].get("modelo"):
            return "MODELO DE IA NÃO CONFIGURADO"

        return "OK"

    except FileNotFoundError:
        return "ARQUIVO AUSENTE"

    except yaml.YAMLError:
        return "YAML INVÁLIDO"

    except OSError:
        return "ERRO DE LEITURA"


def verificar_modulo(nome):
    try:
        especificacao = importlib.util.find_spec(nome)

        if especificacao is None:
            return "INDISPONÍVEL"

        return "OK"

    except (ImportError, ModuleNotFoundError, ValueError):
        return "INDISPONÍVEL"


def executar_diagnostico():
    resultados = []

    arquivos_json = [
        ("Perfil", ARQUIVO_PERFIL, dict),
        ("Histórico", ARQUIVO_MEMORIA, list),
        ("Resumo da memória", ARQUIVO_RESUMO, list),
        ("Planos", ARQUIVO_PLANOS, list),
        ("Conhecimento", ARQUIVO_CONHECIMENTO, list),
    ]

    resultados.append("DIAGNÓSTICO GERAL DO ULTRON")
    resultados.append("=" * 35)

    for nome, caminho, estrutura in arquivos_json:
        status = verificar_arquivo_json(caminho, estrutura)
        resultados.append(f"{nome}: {status}")

    resultados.append("")
    resultados.append("CONFIGURAÇÃO")
    resultados.append(
        "YAML: " + verificar_configuracao()
    )

    resultados.append("")
    resultados.append("BASE DE CONHECIMENTO")

    auditoria = auditar_integridade_conhecimentos()

    resultados.append(
        f"Integridade: {auditoria['status']}"
    )
    resultados.append(
        f"Registros: {auditoria['total_registros']}"
    )
    resultados.append(
        f"Erros: {len(auditoria['erros'])}"
    )
    resultados.append(
        f"Avisos: {len(auditoria['avisos'])}"
    )

    resultados.append("")
    resultados.append("MÓDULOS")

    modulos = [
        "modulos.configuracao",
        "modulos.conhecimento",
        "modulos.diagnostico",
        "modulos.historico",
        "modulos.inteligencia",
        "modulos.memoria",
        "modulos.memoria_visual",
        "modulos.monitoramento",
        "modulos.planejador",
        "modulos.processamento",
        "modulos.saude",
        "modulos.visao",
    ]

    for modulo in modulos:
        resultados.append(
            f"{modulo}: {verificar_modulo(modulo)}"
        )

    resultados.append("")
    resultados.append("DEPENDÊNCIAS")

    dependencias = [
        "yaml",
        "dotenv",
        "flask",
        "werkzeug",
        "PIL",
    ]

    for dependencia in dependencias:
        resultados.append(
            f"{dependencia}: {verificar_modulo(dependencia)}"
        )

    resultados.append("")
    resultados.append("CÂMERA")

    camera = shutil.which("termux-camera-photo")

    resultados.append(
        "Comando Termux:API: "
        + ("DISPONÍVEL" if camera else "INDISPONÍVEL")
    )

    resultados.append("")
    resultados.append("DIAGNÓSTICO CONCLUÍDO.")
    resultados.append("Nenhum arquivo foi alterado.")

    return "\n".join(resultados)
