import json
import hashlib
import os
import shutil
import tempfile
import stat
from datetime import datetime

PASTA_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ARQUIVO_PERFIL = os.path.join(PASTA_PROJETO, "perfil.json")
ARQUIVO_MEMORIA = os.path.join(PASTA_PROJETO, "memoria.json")
ARQUIVO_RESUMO = os.path.join(PASTA_PROJETO, "resumo_memoria.json")

PASTA_BACKUPS = os.path.join(PASTA_PROJETO, "backups")


def validar_pasta_backups(criar=False):
    pasta = os.path.abspath(PASTA_BACKUPS)
    projeto = os.path.abspath(PASTA_PROJETO)

    if os.path.dirname(pasta) != projeto:
        raise ValueError("Caminho da pasta de backups inválido.")

    try:
        dados = os.lstat(pasta)
    except FileNotFoundError:
        if not criar:
            raise FileNotFoundError("Pasta de backups não encontrada.")
        os.mkdir(pasta)
        dados = os.lstat(pasta)

    if stat.S_ISLNK(dados.st_mode):
        raise ValueError("A pasta de backups não pode ser um link simbólico.")

    if not stat.S_ISDIR(dados.st_mode):
        raise ValueError("O caminho de backups não é uma pasta válida.")


def criar_backup(caminho):
    if not os.path.exists(caminho):
        return

    validar_pasta_backups(criar=True)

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


def salvar_json(caminho, dados, permitir_reducao=False):
    # Valida e prepara o JSON antes de tocar no arquivo original.
    conteudo = json.dumps(
        dados,
        ensure_ascii=False,
        indent=2
    )

    # Proteção contra perda acidental do perfil.
    if (
        os.path.abspath(caminho) == os.path.abspath(ARQUIVO_PERFIL)
        and not permitir_reducao
        and os.path.exists(caminho)
    ):
        perfil_atual = validar_perfil(
            carregar_json(caminho, None)
        )
        perfil_novo = validar_perfil(dados)

        total_atual = sum(len(v) for v in perfil_atual.values())
        total_novo = sum(len(v) for v in perfil_novo.values())

        limite = max(2, total_atual * 0.5)

        if total_novo < limite:
            raise ValueError(
                "GRAVAÇÃO BLOQUEADA: redução drástica do perfil "
                f"({total_atual} para {total_novo} registros). "
                "O perfil original foi preservado."
            )

    pasta = os.path.dirname(os.path.abspath(caminho))
    os.makedirs(pasta, exist_ok=True)

    temporario = None

    try:
        descritor, temporario = tempfile.mkstemp(
            prefix=".ultron_",
            suffix=".tmp",
            dir=pasta
        )

        with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
            arquivo.write(conteudo)
            arquivo.write("\n")
            arquivo.flush()
            os.fsync(arquivo.fileno())

        if os.path.exists(caminho):
            permissoes = stat.S_IMODE(os.stat(caminho).st_mode)
            os.chmod(temporario, permissoes)
            criar_backup(caminho)

        os.replace(temporario, caminho)
        temporario = None

    finally:
        if temporario and os.path.exists(temporario):
            os.remove(temporario)


def validar_perfil(perfil):
    if not isinstance(perfil, dict):
        raise ValueError("O perfil deve ser um dicionário.")

    categorias = (
        "informacoes",
        "preferencias",
        "objetivos",
        "ideias",
        "decisoes"
    )

    perfil_validado = dict(perfil)

    for categoria in categorias:
        itens = perfil_validado.get(categoria, [])

        if not isinstance(itens, list):
            raise ValueError(
                f"A categoria '{categoria}' deve conter uma lista."
            )

        if any(
            not isinstance(item, str) or not item.strip()
            for item in itens
        ):
            raise ValueError(
                f"A categoria '{categoria}' contém informações inválidas."
            )

        perfil_validado[categoria] = itens

    return perfil_validado


def carregar_perfil():
    perfil = carregar_json(
        ARQUIVO_PERFIL,
        {
            "informacoes": [],
            "preferencias": [],
            "objetivos": [],
            "ideias": [],
            "decisoes": []
        }
    )

    return validar_perfil(perfil)


def salvar_perfil(perfil, permitir_reducao=False):
    perfil_validado = validar_perfil(perfil)
    salvar_json(
        ARQUIVO_PERFIL,
        perfil_validado,
        permitir_reducao=permitir_reducao
    )


def carregar_memoria():
    historico = carregar_json(ARQUIVO_MEMORIA, [])

    if not isinstance(historico, list):
        raise ValueError(
            "O arquivo de memória deve conter uma lista de mensagens."
        )

    from modulos.historico import limpar_historico

    return limpar_historico(historico)


def salvar_memoria(historico):
    if not isinstance(historico, list):
        raise ValueError("O histórico deve ser uma lista.")

    from modulos.historico import limpar_historico

    historico_limpo = limpar_historico(historico)
    salvar_json(ARQUIVO_MEMORIA, historico_limpo)


def carregar_resumo():
    resumos = carregar_json(ARQUIVO_RESUMO, [])

    if not isinstance(resumos, list):
        raise ValueError(
            "O arquivo de resumos deve conter uma lista."
        )

    if any(
        not isinstance(resumo, str) or not resumo.strip()
        for resumo in resumos
    ):
        raise ValueError(
            "O arquivo de resumos contém itens inválidos."
        )

    return resumos


def salvar_resumo(resumos):
    if not isinstance(resumos, list):
        raise ValueError("Os resumos devem estar em uma lista.")

    if any(
        not isinstance(resumo, str) or not resumo.strip()
        for resumo in resumos
    ):
        raise ValueError("A lista contém resumos inválidos.")

    salvar_json(ARQUIVO_RESUMO, resumos)


def restaurar_backup(nome_backup, arquivo_destino):
    if not isinstance(nome_backup, str) or not nome_backup:
        raise ValueError("Nome de backup inválido.")

    if os.path.basename(nome_backup) != nome_backup:
        raise ValueError("Nome de backup inválido.")

    destinos = {
        "perfil.json": ARQUIVO_PERFIL,
        "memoria.json": ARQUIVO_MEMORIA,
        "resumo_memoria.json": ARQUIVO_RESUMO
    }

    if arquivo_destino not in destinos:
        raise ValueError("Arquivo de destino não permitido.")

    prefixos = {
        "perfil.json": ("perfil.json_", "perfil_backup.json"),
        "memoria.json": ("memoria.json_", "memoria_backup.json"),
        "resumo_memoria.json": (
            "resumo_memoria.json_",
            "resumo_backup.json"
        )
    }

    prefixo, nome_legado = prefixos[arquivo_destino]

    backup_compativel = (
        nome_backup.startswith(prefixo)
        and nome_backup.endswith(".bak")
    ) or nome_backup == nome_legado

    if not backup_compativel:
        raise ValueError("O backup não corresponde ao arquivo de destino.")

    # Valida a pasta antes de acessar qualquer backup.
    validar_pasta_backups(criar=False)

    caminho_backup = os.path.join(PASTA_BACKUPS, nome_backup)

    try:
        dados_arquivo = os.lstat(caminho_backup)
    except FileNotFoundError:
        raise FileNotFoundError("Backup não encontrado.")

    if stat.S_ISLNK(dados_arquivo.st_mode):
        raise ValueError("Links simbólicos não são permitidos.")

    if not stat.S_ISREG(dados_arquivo.st_mode):
        raise ValueError("O backup não é um arquivo regular.")

    with open(caminho_backup, "r", encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    if arquivo_destino == "perfil.json":
        dados = validar_perfil(dados)

    elif arquivo_destino == "memoria.json":
        if not isinstance(dados, list):
            raise ValueError("O histórico do backup deve ser uma lista.")

        from modulos.historico import limpar_historico

        historico_validado = limpar_historico(dados)

        if len(historico_validado) != len(dados):
            raise ValueError("O backup contém mensagens inválidas.")

        dados = historico_validado

    elif arquivo_destino == "resumo_memoria.json":
        if not isinstance(dados, list):
            raise ValueError("Os resumos do backup devem ser uma lista.")

        if any(
            not isinstance(resumo, str) or not resumo.strip()
            for resumo in dados
        ):
            raise ValueError("O backup contém resumos inválidos.")

    destino = destinos[arquivo_destino]

    salvar_json(destino, dados)

    return f"Arquivo {arquivo_destino} restaurado com sucesso!"

def excluir_backup_seguro(nome_backup, hash_esperado):
    if not isinstance(nome_backup, str) or not nome_backup:
        raise ValueError("Nome de backup inválido.")

    if os.path.basename(nome_backup) != nome_backup:
        raise ValueError("Nome de backup inválido.")

    if not isinstance(hash_esperado, str) or len(hash_esperado) != 64:
        raise ValueError("Hash de integridade inválido.")

    prefixos_permitidos = (
        "perfil.json_",
        "memoria.json_",
        "resumo_memoria.json_"
    )

    nomes_legados = (
        "perfil_backup.json",
        "memoria_backup.json",
        "resumo_backup.json"
    )

    backup_valido = (
        any(nome_backup.startswith(prefixo) for prefixo in prefixos_permitidos)
        and nome_backup.endswith(".bak")
    ) or nome_backup in nomes_legados

    if not backup_valido:
        raise ValueError("Tipo de backup não permitido.")

    validar_pasta_backups()

    pasta = os.path.abspath(PASTA_BACKUPS)
    caminho = os.path.abspath(os.path.join(pasta, nome_backup))

    if os.path.dirname(caminho) != pasta:
        raise ValueError("Caminho de backup inválido.")

    if os.path.islink(caminho):
        raise ValueError("Links simbólicos não são permitidos.")

    if not os.path.isfile(caminho):
        raise FileNotFoundError("Backup não encontrado.")

    with open(caminho, "rb") as arquivo:
        hash_atual = hashlib.file_digest(arquivo, "sha256").hexdigest()

    if hash_atual != hash_esperado:
        raise ValueError("A integridade do backup foi alterada.")

    if os.path.islink(caminho):
        raise ValueError("Links simbólicos não são permitidos.")

    os.remove(caminho)

    return f"Backup {nome_backup} excluído com sucesso!"
