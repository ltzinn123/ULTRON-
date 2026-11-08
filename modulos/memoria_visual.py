import json
import os
import shutil
from datetime import datetime
from pathlib import Path
import unicodedata
import re

PASTA_PROJETO = Path(__file__).resolve().parent.parent
ARQUIVO = PASTA_PROJETO / "memoria_visual.json"
PASTA_BACKUPS = PASTA_PROJETO / "backups"
LIMITE_REGISTROS = 100


def normalizar(texto):
    texto = str(texto).casefold()
    texto = unicodedata.normalize("NFD", texto)
    return "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )


def carregar_memoria_visual():
    if not ARQUIVO.exists():
        return []

    with open(ARQUIVO, "r", encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    return dados if isinstance(dados, list) else []


def salvar_memoria_visual(registros):
    PASTA_BACKUPS.mkdir(exist_ok=True)

    if ARQUIVO.exists():
        horario = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup = PASTA_BACKUPS / f"memoria_visual_{horario}.bak"
        shutil.copy2(ARQUIVO, backup)

    temporario = ARQUIVO.with_suffix(".tmp")

    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(registros, arquivo, ensure_ascii=False, indent=2)

    os.replace(temporario, ARQUIVO)


def registrar_analise(pergunta, resposta):
    registros = carregar_memoria_visual()

    registros.append({
        "data": datetime.now().astimezone().isoformat(timespec="seconds"),
        "pergunta": str(pergunta),
        "resposta": str(resposta)
    })

    salvar_memoria_visual(registros[-LIMITE_REGISTROS:])
    return True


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

    if not any(g in texto for g in gatilhos + referencias + gatilhos_espaciais):
        return None

    registros = carregar_memoria_visual()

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
            PASTA_BACKUPS.glob("*.bak"),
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

        if not caminho.exists() or caminho.read_text(encoding="utf-8") != conteudo_original:
            PENDENCIA_RESTAURACAO_VISUAL = None
            return "O backup mudou ou não existe. Restauração cancelada."

        try:
            dados = json.loads(conteudo_original)
        except (json.JSONDecodeError, TypeError):
            PENDENCIA_RESTAURACAO_VISUAL = None
            return "Backup inválido. Restauração cancelada."

        if not isinstance(dados, list) or not all(isinstance(item, dict) for item in dados):
            PENDENCIA_RESTAURACAO_VISUAL = None
            return "Formato do backup inválido. Restauração cancelada."

        salvar_memoria_visual(dados[-LIMITE_REGISTROS:])
        PENDENCIA_RESTAURACAO_VISUAL = None
        return f"Backup restaurado com sucesso: {len(dados[-LIMITE_REGISTROS:])} registro(s)."

    restauracao = re.fullmatch(r"restaurar backup visual (\d+)", texto)

    if restauracao:
        numero = int(restauracao.group(1))
        backups = sorted(
            PASTA_BACKUPS.glob("*.bak"),
            key=lambda caminho: caminho.name,
            reverse=True
        )

        if numero < 1 or numero > len(backups):
            return f"Não existe backup visual de número {numero}."

        caminho = backups[numero - 1]
        conteudo = caminho.read_text(encoding="utf-8")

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
