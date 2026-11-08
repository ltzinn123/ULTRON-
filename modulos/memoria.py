import json
import os
import shutil
from datetime import datetime

PASTA_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ARQUIVO_PERFIL = os.path.join(PASTA_PROJETO, "perfil.json")
ARQUIVO_MEMORIA = os.path.join(PASTA_PROJETO, "memoria.json")
ARQUIVO_RESUMO = os.path.join(PASTA_PROJETO, "resumo_memoria.json")

PASTA_BACKUPS = os.path.join(PASTA_PROJETO, "backups")


def criar_backup(caminho):
    if not os.path.exists(caminho):
        return

    os.makedirs(PASTA_BACKUPS, exist_ok=True)

    nome = os.path.basename(caminho)
    horario = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    destino = os.path.join(
        PASTA_BACKUPS,
        f"{nome}_{horario}.bak"
    )

    shutil.copy2(caminho, destino)


def carregar_json(caminho, padrao):
    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            return json.load(arquivo)
    except FileNotFoundError:
        return padrao


def salvar_json(caminho, dados):
    criar_backup(caminho)

    with open(caminho, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)


def carregar_perfil():
    return carregar_json(
        ARQUIVO_PERFIL,
        {
            "informacoes": [],
            "preferencias": [],
            "objetivos": [],
            "ideias": [],
            "decisoes": []
        }
    )


def salvar_perfil(perfil):
    salvar_json(ARQUIVO_PERFIL, perfil)


def carregar_memoria():
    return carregar_json(ARQUIVO_MEMORIA, [])


def salvar_memoria(historico):
    salvar_json(ARQUIVO_MEMORIA, historico)


def carregar_resumo():
    return carregar_json(ARQUIVO_RESUMO, [])


def salvar_resumo(resumos):
    salvar_json(ARQUIVO_RESUMO, resumos)


def restaurar_backup(nome_backup, arquivo_destino):
    nome_backup = os.path.basename(nome_backup)

    caminho_backup = os.path.join(
        PASTA_BACKUPS,
        nome_backup
    )

    destinos = {
        "perfil.json": ARQUIVO_PERFIL,
        "memoria.json": ARQUIVO_MEMORIA,
        "resumo_memoria.json": ARQUIVO_RESUMO
    }

    if arquivo_destino not in destinos:
        raise ValueError("Arquivo de destino não permitido.")

    if not os.path.isfile(caminho_backup):
        raise FileNotFoundError("Backup não encontrado.")

    destino = destinos[arquivo_destino]

    # Verifica se o backup contém JSON válido.
    with open(caminho_backup, "r", encoding="utf-8") as arquivo:
        json.load(arquivo)

    # Protege o arquivo atual antes da restauração.
    criar_backup(destino)

    shutil.copy2(caminho_backup, destino)

    return f"Arquivo {arquivo_destino} restaurado com sucesso!"
