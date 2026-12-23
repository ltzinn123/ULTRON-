import json
import os
import shutil
from datetime import datetime
from pathlib import Path
import unicodedata
import re
import threading
from functools import wraps

PASTA_PROJETO = Path(__file__).resolve().parent.parent
ARQUIVO = PASTA_PROJETO / "memoria_visual.json"
PASTA_BACKUPS = PASTA_PROJETO / "backups"
LIMITE_REGISTROS = 100


TRAVA_MEMORIA_VISUAL = threading.RLock()


def proteger_memoria_visual(funcao):
    @wraps(funcao)
    def wrapper(*args, **kwargs):
        with TRAVA_MEMORIA_VISUAL:
            return funcao(*args, **kwargs)
    return wrapper


def normalizar(texto):
    texto = str(texto).casefold()
    texto = unicodedata.normalize("NFD", texto)
    return "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )


class MemoriaVisualInvalidaError(Exception):
    """Indica que a memória visual existente está inválida ou corrompida."""


def validar_registros_visuais(registros):
    if not isinstance(registros, list):
        raise MemoriaVisualInvalidaError(
            "A memória visual precisa conter uma lista."
        )

    if not all(isinstance(registro, dict) for registro in registros):
        raise MemoriaVisualInvalidaError(
            "A memória visual contém registros inválidos."
        )


@proteger_memoria_visual
def carregar_memoria_visual():
    if ARQUIVO.is_symlink():
        raise MemoriaVisualInvalidaError(
            "O arquivo da memória visual é um link simbólico. Operação bloqueada."
        )

    if not ARQUIVO.exists():
        return []

    try:
        with open(ARQUIVO, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)

        validar_registros_visuais(dados)
        return dados

    except MemoriaVisualInvalidaError:
        raise
    except (json.JSONDecodeError, OSError, UnicodeDecodeError) as erro:
        raise MemoriaVisualInvalidaError(
            f"Não foi possível ler a memória visual: {erro}"
        ) from erro


@proteger_memoria_visual
def salvar_memoria_visual(registros):
    validar_registros_visuais(registros)

    if ARQUIVO.is_symlink():
        raise MemoriaVisualInvalidaError(
            "O arquivo da memória visual é um link simbólico. Salvamento bloqueado."
        )

    if PASTA_BACKUPS.is_symlink():
        raise MemoriaVisualInvalidaError(
            "A pasta de backups é um link simbólico. Salvamento bloqueado."
        )

    PASTA_BACKUPS.mkdir(exist_ok=True)

    if ARQUIVO.exists():
        try:
            with open(ARQUIVO, "r", encoding="utf-8") as arquivo:
                memoria_atual = json.load(arquivo)

            validar_registros_visuais(memoria_atual)

        except MemoriaVisualInvalidaError:
            raise
        except (json.JSONDecodeError, OSError, UnicodeDecodeError) as erro:
            raise MemoriaVisualInvalidaError(
                f"A memória atual está corrompida. Salvamento bloqueado: {erro}"
            ) from erro

        horario = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup = PASTA_BACKUPS / f"memoria_visual_{horario}.bak"
        shutil.copy2(ARQUIVO, backup)

    temporario = ARQUIVO.with_suffix(".tmp")

    if temporario.is_symlink():
        raise MemoriaVisualInvalidaError(
            "O arquivo temporário é um link simbólico. Salvamento bloqueado."
        )

    if temporario.exists() and not temporario.is_file():
        raise MemoriaVisualInvalidaError(
            "O caminho temporário não é um arquivo regular."
        )

    try:
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW
        descritor = os.open(temporario, flags, 0o600)

        with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
            json.dump(registros, arquivo, ensure_ascii=False, indent=2)

        os.replace(temporario, ARQUIVO)

    finally:
        if temporario.exists() and not temporario.is_symlink():
            temporario.unlink()



@proteger_memoria_visual
def restaurar_memoria_visual_segura(registros):
    validar_registros_visuais(registros)

    if ARQUIVO.is_symlink():
        raise MemoriaVisualInvalidaError(
            "A memória visual é um link simbólico. Recuperação bloqueada."
        )

    if PASTA_BACKUPS.is_symlink():
        raise MemoriaVisualInvalidaError(
            "A pasta de backups é um link simbólico. Recuperação bloqueada."
        )

    memoria_corrompida = False
    conteudo_corrompido = None

    if ARQUIVO.exists():
        if not ARQUIVO.is_file():
            raise MemoriaVisualInvalidaError(
                "O caminho da memória não é um arquivo regular."
            )

        try:
            conteudo_atual = ARQUIVO.read_bytes()
            dados_atuais = json.loads(conteudo_atual.decode("utf-8"))
            validar_registros_visuais(dados_atuais)

        except (
            json.JSONDecodeError,
            UnicodeDecodeError,
            MemoriaVisualInvalidaError
        ):
            memoria_corrompida = True
            conteudo_corrompido = conteudo_atual

        except OSError as erro:
            raise MemoriaVisualInvalidaError(
                f"Não foi possível verificar a memória atual: {erro}"
            ) from erro

    if not memoria_corrompida:
        salvar_memoria_visual(registros)
        return

    temporario = ARQUIVO.with_suffix(".tmp")

    if temporario.is_symlink() or temporario.exists():
        raise MemoriaVisualInvalidaError(
            "O arquivo temporário já existe ou é inseguro. Recuperação bloqueada."
        )

    PASTA_BACKUPS.mkdir(exist_ok=True)

    horario = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    quarentena = PASTA_BACKUPS / f"memoria_visual_corrompida_{horario}.corrompido"

    flags_quarentena = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    descritor = os.open(quarentena, flags_quarentena, 0o600)

    with os.fdopen(descritor, "wb") as arquivo_quarentena:
        arquivo_quarentena.write(conteudo_corrompido)

    try:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        descritor = os.open(temporario, flags, 0o600)

        with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
            json.dump(registros, arquivo, ensure_ascii=False, indent=2)

        os.replace(temporario, ARQUIVO)

    finally:
        if temporario.exists() and not temporario.is_symlink():
            temporario.unlink()


@proteger_memoria_visual
def registrar_analise(pergunta, resposta):
    registros = carregar_memoria_visual()

    registros.append({
        "data": datetime.now().astimezone().isoformat(timespec="seconds"),
        "pergunta": str(pergunta),
        "resposta": str(resposta)
    })

    salvar_memoria_visual(registros[-LIMITE_REGISTROS:])
    return True


@proteger_memoria_visual
def consultar_memoria_visual(pergunta):
    texto = normalizar(pergunta)

    gatilhos = (
        "foto", "fotos", "imagem", "imagens",
        "fotografia", "fotografias", "visual",
        "mostrei", "mostrada", "analisei",
        "alimentos"
    )

    referencias = (
        "naquela", "naquele", "nessa foto",
        "nessa imagem", "lembra daquela",
        "lembra da foto", "lembra da imagem",
        "o que voce viu", "o que aparecia",
        "o que tinha na"
    )

    gatilhos_espaciais = (
        "esquerdo", "esquerda", "direito", "direita",
        "centro", "fundo", "frente", "acima", "abaixo"
    )

    consulta_visual = any(
        g in texto
        for g in gatilhos + referencias + gatilhos_espaciais
    )

    registros = carregar_memoria_visual()

    if not consulta_visual:
        if not registros:
            return None

        palavras_consulta = set(re.findall(r"\w+", texto))
        consulta_por_objeto = False

        for registro in registros:
            resposta_salva = normalizar(
                registro.get("resposta", "")
            )

            if resposta_salva.startswith(
                "objetos identificados pelo yolov8n:"
            ):
                palavras_objetos = set(
                    re.findall(r"\w+", resposta_salva)
                )

                if palavras_consulta & palavras_objetos:
                    consulta_por_objeto = True
                    break

        if not consulta_por_objeto:
            return None

    if not registros:
        return "Ainda não tenho nenhuma análise de imagem salva."

    palavras = re.findall(r"\w+", texto)

    if any(p in palavras for p in (
        "esquerdo", "esquerda", "direito", "direita",
        "centro", "fundo", "frente", "acima", "abaixo"
    )):
        gatilhos = gatilhos + (
            "esquerdo", "esquerda", "direito", "direita",
            "centro", "fundo", "frente", "acima", "abaixo"
        )

    if "esquerdo" in palavras:
        palavras.append("esquerda")
    if "direito" in palavras:
        palavras.append("direita")

    if any(p in palavras for p in ("ultima", "ultimo", "recente")):
        selecionados = registros[-1:]
    else:
        ignorar = {
            "voce", "sobre", "aquela", "aquele", "naquela",
            "naquele", "nessa", "lembra", "qual", "quais",
            "como", "quando", "onde", "imagem", "imagens",
            "foto", "fotos", "fotografia", "fotografias",
            "mostrei", "mostrada", "analisei", "visual",
            "o", "a", "os", "as", "de", "do", "da",
            "um", "uma", "eu", "me", "na", "no", "que",
            "tinha", "havia", "lado", "existia", "voce", "viu", "para", "por"
        }

        termos = {
            p for p in palavras
            if len(p) >= 3 and p not in ignorar
        }

        if not termos:
            selecionados = registros[-1:]
        else:
            pontuados = []

            for indice, registro in enumerate(registros):
                pergunta_salva = normalizar(
                    registro.get("pergunta", "")
                )
                resposta_salva = normalizar(
                    registro.get("resposta", "")
                )

                palavras_pergunta = set(
                    re.findall(r"\w+", pergunta_salva)
                )
                palavras_resposta = set(
                    re.findall(r"\w+", resposta_salva)
                )

                pontos = (
                    sum(2 for t in termos if t in palavras_resposta)
                    + sum(1 for t in termos if t in palavras_pergunta)
                )

                if pontos:
                    pontuados.append((pontos, indice, registro))

            if not pontuados:
                return (
                    "Não encontrei esses detalhes nas análises "
                    "de imagens salvas. Tente reformular a pergunta "
                    "ou pergunte pela última imagem."
                )

            pontuados.sort(
                key=lambda item: (item[0], item[1]),
                reverse=True
            )
            selecionados = [item[2] for item in pontuados[:5]]

    partes = ["Encontrei estas análises anteriores de imagens:"]

    for registro in selecionados:
        partes.append(
            "\nData: " + registro.get("data", "Não informada") +
            "\nPergunta: " + registro.get("pergunta", "") +
            "\nResposta: " + registro.get("resposta", "")
        )

    return "\n\n".join(partes)


PENDENCIA_EXCLUSAO_VISUAL = None
PENDENCIA_LIMPEZA_VISUAL = None
PENDENCIA_RESTAURACAO_VISUAL = None


def backup_visual_seguro(caminho):
    caminho = Path(caminho)

    try:
        pasta_autorizada = PASTA_BACKUPS.resolve(strict=True)
        if caminho.is_symlink() or not caminho.is_file():
            return False

        caminho_real = caminho.resolve(strict=True)

        return (
            caminho_real.parent == pasta_autorizada
            and caminho_real.name.startswith("memoria_visual_")
            and caminho_real.name.endswith(".bak")
        )
    except (OSError, RuntimeError):
        return False


@proteger_memoria_visual
def processar_comando_memoria_visual(comando):
    global PENDENCIA_EXCLUSAO_VISUAL
    global PENDENCIA_LIMPEZA_VISUAL
    global PENDENCIA_RESTAURACAO_VISUAL

    texto = normalizar(comando).strip()

    if texto in ("cancelar exclusao visual", "cancelar restauracao visual"):
        PENDENCIA_EXCLUSAO_VISUAL = None
        PENDENCIA_LIMPEZA_VISUAL = None
        PENDENCIA_RESTAURACAO_VISUAL = None
        return "Operação visual cancelada. Os registros foram preservados."

    if texto == "listar backups visuais":
        backups = sorted(
            (caminho for caminho in PASTA_BACKUPS.glob("memoria_visual_*.bak") if backup_visual_seguro(caminho)),
            key=lambda caminho: caminho.name,
            reverse=True
        )

        if not backups:
            return "Nenhum backup visual encontrado."

        partes = [f"Backups visuais: {len(backups)}."]
        for numero, backup in enumerate(backups, 1):
            partes.append(f"{numero}. {backup.name}")

        return "\n".join(partes)

    if texto == "confirmar restauracao visual":
        if PENDENCIA_RESTAURACAO_VISUAL is None:
            return "Não existe restauração visual pendente."

        caminho, conteudo_original = PENDENCIA_RESTAURACAO_VISUAL
        caminho = Path(caminho)

        if not backup_visual_seguro(caminho):
            PENDENCIA_RESTAURACAO_VISUAL = None
            return "Backup não seguro ou inexistente. Restauração cancelada."

        try:
            conteudo_atual = caminho.read_text(encoding="utf-8")
        except OSError:
            PENDENCIA_RESTAURACAO_VISUAL = None
            return "O backup não pôde ser lido. Restauração cancelada."

        if conteudo_atual != conteudo_original:
            PENDENCIA_RESTAURACAO_VISUAL = None
            return "O backup mudou. Restauração cancelada."

        try:
            dados = json.loads(conteudo_original)
        except (json.JSONDecodeError, TypeError):
            PENDENCIA_RESTAURACAO_VISUAL = None
            return "Backup inválido. Restauração cancelada."

        if not isinstance(dados, list) or not all(isinstance(item, dict) for item in dados):
            PENDENCIA_RESTAURACAO_VISUAL = None
            return "Formato do backup inválido. Restauração cancelada."

        try:
            restaurar_memoria_visual_segura(dados[-LIMITE_REGISTROS:])
        finally:
            PENDENCIA_RESTAURACAO_VISUAL = None

        return f"Backup restaurado com sucesso: {len(dados[-LIMITE_REGISTROS:])} registro(s)."

    restauracao = re.fullmatch(r"restaurar backup visual (\d+)", texto)

    if restauracao:
        numero = int(restauracao.group(1))
        backups = sorted(
            (caminho for caminho in PASTA_BACKUPS.glob("memoria_visual_*.bak") if backup_visual_seguro(caminho)),
            key=lambda caminho: caminho.name,
            reverse=True
        )

        if numero < 1 or numero > len(backups):
            return f"Não existe backup visual de número {numero}."

        caminho = backups[numero - 1]

        if not backup_visual_seguro(caminho):
            return "Esse backup não é seguro e não pode ser restaurado."

        try:
            conteudo = caminho.read_text(encoding="utf-8")
        except OSError:
            return "Esse backup não pôde ser lido."

        try:
            dados = json.loads(conteudo)
        except (json.JSONDecodeError, TypeError):
            return "Esse backup está inválido e não pode ser restaurado."

        if not isinstance(dados, list) or not all(isinstance(item, dict) for item in dados):
            return "Esse backup possui formato inválido."

        PENDENCIA_RESTAURACAO_VISUAL = (str(caminho), conteudo)
        return (
            f"Você solicitou restaurar o backup {numero}: {caminho.name}.\n"
            f"Ele contém {len(dados)} registro(s).\n"
            "Para confirmar, digite: confirmar restauração visual\n"
            "Para cancelar, digite: cancelar restauração visual"
        )

    if texto == "confirmar exclusao de imagem":
        if PENDENCIA_EXCLUSAO_VISUAL is None:
            return "Não existe exclusão de imagem pendente."

        indice, registro_original = PENDENCIA_EXCLUSAO_VISUAL
        registros = carregar_memoria_visual()

        if indice >= len(registros) or registros[indice] != registro_original:
            PENDENCIA_EXCLUSAO_VISUAL = None
            return "O registro mudou. Nenhuma imagem foi excluída."

        del registros[indice]
        salvar_memoria_visual(registros)
        PENDENCIA_EXCLUSAO_VISUAL = None
        return "Imagem excluída da memória visual com sucesso."

    if texto == "confirmar limpeza visual":
        if PENDENCIA_LIMPEZA_VISUAL is None:
            return "Não existe limpeza visual pendente."

        registros = carregar_memoria_visual()

        if registros != PENDENCIA_LIMPEZA_VISUAL:
            PENDENCIA_LIMPEZA_VISUAL = None
            return "A memória mudou. Limpeza cancelada por segurança."

        salvar_memoria_visual([])
        PENDENCIA_LIMPEZA_VISUAL = None
        PENDENCIA_EXCLUSAO_VISUAL = None
        return f"Memória visual limpa. {len(registros)} registro(s) removido(s)."

    if texto in (
        "listar imagens salvas",
        "liste imagens salvas",
        "listar memoria visual",
        "mostrar memoria visual",
        "contar imagens salvas",
        "quantas imagens tenho salvas",
        "quantas analises visuais tenho"
    ):
        registros = carregar_memoria_visual()

        if texto.startswith(("contar", "quantas")):
            return f"Tenho {len(registros)} análise(s) de imagem salva(s)."

        if not registros:
            return "A memória visual está vazia."

        partes = [f"Memória visual: {len(registros)} registro(s)."]
        for numero, registro in enumerate(reversed(registros), 1):
            data = registro.get("data", "Data não informada")
            pergunta = registro.get("pergunta", "")
            partes.append(
                f"{numero}. {data} — {pergunta[:100]}"
            )

        return "\n".join(partes)

    consulta = re.fullmatch(
        r"(?:consultar|ver|mostrar|detalhar) imagem (\d+)",
        texto
    )

    if consulta:
        numero = int(consulta.group(1))
        registros = carregar_memoria_visual()

        if numero < 1 or numero > len(registros):
            return f"Não existe imagem de número {numero}."

        registro = registros[-numero]
        return (
            f"Imagem {numero} — {registro.get('data', 'Data não informada')}\n"
            f"Pergunta: {registro.get('pergunta', '')}\n"
            f"Análise: {registro.get('resposta', '')}"
        )

    exclusao = re.fullmatch(r"excluir imagem (\d+)", texto)

    if exclusao:
        numero = int(exclusao.group(1))
        registros = carregar_memoria_visual()

        if numero < 1 or numero > len(registros):
            return f"Não existe imagem de número {numero}."

        indice = len(registros) - numero
        PENDENCIA_EXCLUSAO_VISUAL = (
            indice,
            registros[indice].copy()
        )
        return (
            f"Você solicitou excluir a imagem {numero}: "
            f"{registros[indice].get('pergunta', '')}.\n"
            "Para confirmar, digite: confirmar exclusão de imagem\n"
            "Para cancelar, digite: cancelar exclusão visual"
        )

    if texto in ("limpar memoria visual", "apagar toda memoria visual"):
        registros = carregar_memoria_visual()

        if not registros:
            return "A memória visual já está vazia."

        PENDENCIA_LIMPEZA_VISUAL = [
            registro.copy() for registro in registros
        ]
        return (
            f"Você solicitou apagar todos os {len(registros)} registros visuais.\n"
            "Para confirmar, digite: confirmar limpeza visual\n"
            "Para cancelar, digite: cancelar exclusão visual"
        )

    return None
