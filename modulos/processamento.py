import json
import hashlib
import os
import re
from modulos.memoria import (
    carregar_perfil,
    salvar_perfil,
    carregar_memoria,
    salvar_memoria,
    carregar_resumo,
    salvar_resumo,
    restaurar_backup,
    excluir_backup_seguro,
    PASTA_BACKUPS
)

from modulos.historico import (
    limpar_historico,
    adicionar_mensagem,
    obter_mensagens_recentes,
    obter_historico_antigo,
    reduzir_historico
)

from modulos.inteligencia import gerar_resposta
from modulos.diagnostico import executar_diagnostico
from modulos.saude import gerar_relatorio_saude
from modulos.monitoramento import (
    iniciar_monitoramento,
    parar_monitoramento,
    obter_status_monitoramento,
    consultar_historico_monitoramento
)
from modulos.planejador import (
    criar_plano,
    listar_planos,
    obter_plano,
    atualizar_etapa,
    reabrir_etapa,
    definir_dependencias,
    definir_prioridade
)
from modulos.memoria_visual import (
    consultar_memoria_visual,
    processar_comando_memoria_visual
)

from modulos.conhecimento import (
    carregar_conhecimentos,
    pesquisar_conhecimentos,
    listar_conhecimentos,
    atualizar_conhecimento,
    excluir_conhecimento,
    adicionar_conhecimento,
    verificar_conhecimentos_semelhantes,
    verificar_contradicoes,
    marcar_conhecimento_para_revisao,
    registrar_revisao_conhecimento,
    listar_conhecimentos_pendentes,
    listar_conhecimentos_desatualizados,
    consultar_conhecimento_detalhado,
    consultar_historico_conhecimento,
    carregar_historico_conhecimento,
    obter_versao_conhecimento,
    auditar_integridade_conhecimentos
)


def normalizar_texto(texto):
    import unicodedata

    texto = texto.casefold()
    texto = unicodedata.normalize("NFD", texto)

    return "".join(
        caractere for caractere in texto
        if unicodedata.category(caractere) != "Mn"
    )


def informacoes_semelhantes(texto1, texto2):
    import re

    def preparar(texto):
        texto = normalizar_texto(str(texto))
        texto = re.sub(
            r"\binteligencia artificial\b",
            " ia ",
            texto
        )
        texto = re.sub(
            r"\b(criar|cria|criei|desenvolver|desenvolve|desenvolvi)\b",
            " ",
            texto
        )

        palavras_ignorar = {
            "uma", "um", "de", "da", "do", "para",
            "e", "o", "a", "meu", "minha",
            "objetivo", "quero"
        }

        palavras = set(re.findall(r"\b\w+\b", texto))
        return palavras - palavras_ignorar

    palavras1 = preparar(texto1)
    palavras2 = preparar(texto2)

    if not palavras1 or not palavras2:
        return False

    semelhanca = len(palavras1 & palavras2) / len(palavras1 | palavras2)

    return semelhanca >= 0.70


def consultar_memoria(texto_normalizado):
    perfil = carregar_perfil()

    categorias_solicitadas = []

    palavras_pergunta = {
        palavra.strip(".,!?;:()[]{}")
        for palavra in texto_normalizado.split()
    }

    if palavras_pergunta & {"objetivo", "objetivos", "meta", "metas"}:
        categorias_solicitadas.append("objetivos")

    if palavras_pergunta & {"preferencia", "preferencias", "preferência", "preferências"}:
        categorias_solicitadas.append("preferencias")

    if categorias_solicitadas:
        resposta = "Estas são as informações que tenho sobre o assunto:\n\n"

        for categoria in categorias_solicitadas:
            itens = perfil.get(categoria, [])
            resposta += categoria.upper() + ":\n"
            resposta += "\n".join(itens) if itens else "Nenhuma informação salva."
            resposta += "\n\n"

        return resposta.strip()

    if any(pergunta in texto_normalizado for pergunta in (
        "o que voce sabe sobre mim",
        "o que voce lembra sobre mim",
        "liste minha memoria",
        "quais sao meus objetivos",
        "quais sao minhas preferencias",
        "o que esta salvo na sua memoria"
    )):
        resposta = "Estas são as informações que tenho sobre você:\n\n"

        resposta += "INFORMAÇÕES:\n"
        resposta += "\n".join(perfil.get("informacoes", [])) or "Nenhuma informação salva."

        resposta += "\n\nPREFERÊNCIAS:\n"
        resposta += "\n".join(perfil.get("preferencias", [])) or "Nenhuma preferência salva."

        resposta += "\n\nOBJETIVOS:\n"
        resposta += "\n".join(perfil.get("objetivos", [])) or "Nenhum objetivo salvo."

        resposta += "\n\nIDEIAS:\n"
        resposta += "\n".join(perfil.get("ideias", [])) or "Nenhuma ideia salva."

        resposta += "\n\nDECISÕES:\n"
        resposta += "\n".join(perfil.get("decisoes", [])) or "Nenhuma decisão salva."

        return resposta

    comandos_busca = (
        "o que voce sabe sobre",
        "o que voce lembra sobre",
        "o que sabe sobre",
        "o que lembra sobre"
    )

    for comando in comandos_busca:
        if texto_normalizado.startswith(comando):
            assunto = normalizar_texto(
                texto_normalizado[len(comando):].strip(" ?.!," )
            )

            ignorar = {
                "sobre", "meu", "minha", "meus", "minhas",
                "para", "uma", "uns", "das", "dos"
            }

            termos = {
                palavra.strip(".,!?;:()[]{}")
                for palavra in assunto.split()
                if len(palavra.strip(".,!?;:()[]{}")) >= 3
                or palavra.strip(".,!?;:()[]{}") == "ia"
            }

            termos -= ignorar
            encontrados = []

            sinonimos = {
                "ia": {"ia", "inteligencia", "artificial", "assistente"},
                "projeto": {"projeto", "criar", "desenvolver", "construir"},
                "programacao": {"programacao", "programar", "codigo", "software"},
                "robo": {"robo", "robotica", "automacao"},
                "academia": {"academia", "treino", "treinar", "musculacao", "fitness"},
                "treino": {"treino", "treinar", "exercicio", "exercicios", "academia", "musculacao"},
                "dinheiro": {"dinheiro", "renda", "ganhar", "financeiro"},
                "objetivo": {"objetivo", "meta", "proposito", "plano"}
            }

            termos_ampliados = set(termos)

            for termo in termos:
                termos_ampliados.update(sinonimos.get(termo, set()))

            for categoria in ("informacoes", "preferencias", "objetivos", "ideias", "decisoes"):
                for item in perfil.get(categoria, []):
                    palavras_item = set(normalizar_texto(str(item)).split())

                    if termos_ampliados & palavras_item:
                        encontrados.append(f"{categoria}: {item}")

            if encontrados:
                resposta = "Encontrei estas informações sobre esse assunto:\n\n"
                resposta += "\n".join(encontrados)
            else:
                resposta = "Não encontrei informações sobre esse assunto na minha memória."

            return resposta

    return None
def excluir_memoria(texto_comando, texto_normalizado):
    global PENDENCIA_EXCLUSAO

    comandos_esquecer = (
        "esqueca que ",
        "apague da memoria "
    )

    for comando in comandos_esquecer:
        if texto_normalizado.startswith(comando):
            informacao = texto_comando[len(comando):].strip()

            def palavras(texto):
                ignorar = {
                    "sobre", "para", "meu", "minha", "que",
                    "com", "gosto", "quero", "lembre"
                }

                return {
                    p.strip(".,!?;:()[]{}")
                    for p in normalizar_texto(texto).split()
                    if len(p.strip(".,!?;:()[]{}")) >= 4
                    and p.strip(".,!?;:(){}[]") not in ignorar
                }

            termos_pedido = palavras(informacao)

            if not termos_pedido:
                return "Informe qual memória deseja excluir."

            perfil = carregar_perfil()
            encontrados = []

            for categoria in (
                "informacoes", "preferencias", "objetivos",
                "ideias", "decisoes"
            ):
                for item in perfil.get(categoria, []):
                    termos_item = palavras(str(item))

                    correspondencia = (
                        len(termos_pedido & termos_item) / len(termos_pedido)
                    )

                    if (
                        normalizar_texto(str(item)) == normalizar_texto(informacao)
                        or correspondencia >= 0.6
                    ):
                        encontrados.append((categoria, str(item)))

            if not encontrados:
                return "Não encontrei essa informação na minha memória."

            if len(encontrados) > 1:
                return "Encontrei várias informações semelhantes. Seja mais específico."

            PENDENCIA_EXCLUSAO = encontrados[0]
            categoria, item = PENDENCIA_EXCLUSAO

            return (
                f"Encontrei esta memória: {item}\n"
                f"Categoria: {categoria}\n"
                "Para confirmar, digite: confirmo excluir\n"
                "Para desistir, digite: cancelar exclusão"
            )

    return None


def alterar_memoria(texto_comando, texto_normalizado):
    comandos_alterar = (
        ("altere meu objetivo de ", "objetivos"),
        ("altere minha preferencia de ", "preferencias"),
        ("altere minha informacao de ", "informacoes"),
        ("altere a informacao de ", "informacoes"),
        ("altere minha ideia de ", "ideias"),
        ("altere minha decisao de ", "decisoes")
    )

    for comando, categoria in comandos_alterar:
        if texto_normalizado.startswith(comando):
            partes = texto_comando[len(comando):].split(" para ", 1)

            if len(partes) != 2:
                return "Use o formato: altere a informação antiga para a nova."

            antiga, nova = partes
            antiga = antiga.strip()
            nova = nova.strip()

            if not antiga or not nova:
                return "A informação antiga e a nova não podem estar vazias."

            perfil = carregar_perfil()
            itens = perfil.get(categoria, [])

            encontrados = [
                i for i, item in enumerate(itens)
                if antiga.casefold() in str(item).casefold()
                or informacoes_semelhantes(antiga, str(item))
            ]

            if not encontrados:
                return "Não encontrei a informação antiga nessa categoria."

            if len(encontrados) > 1:
                return "Encontrei várias informações semelhantes. Seja mais específico."

            indice_antigo = encontrados[0]

            categorias = (
                "informacoes", "preferencias", "objetivos",
                "ideias", "decisoes"
            )

            for nome_categoria in categorias:
                for i, item in enumerate(perfil.get(nome_categoria, [])):
                    if nome_categoria == categoria and i == indice_antigo:
                        continue

                    if informacoes_semelhantes(nova, str(item)):
                        return "Essa nova informação já existe na minha memória."

            perfil[categoria][indice_antigo] = nova
            salvar_perfil(perfil)

            return "Informação atualizada com sucesso!"

    return None


def salvar_nova_memoria(texto_comando, texto_normalizado):
    comandos_memoria = (
        ("lembre que ", "informacoes"),
        ("nao esqueca que ", "informacoes"),
        ("guarde que ", "informacoes"),
        ("minha preferencia e ", "preferencias"),
        ("prefiro ", "preferencias"),
        ("meu objetivo e ", "objetivos"),
        ("meus objetivos sao ", "objetivos"),
        ("minha ideia e ", "ideias"),
        ("estou pensando em ", "ideias"),
        ("decidi que ", "decisoes"),
        ("minha decisao e ", "decisoes")
    )

    for comando, categoria in comandos_memoria:
        if texto_normalizado.startswith(comando):
            informacao = texto_comando[len(comando):].strip()

            if not informacao:
                return None

            perfil = carregar_perfil()

            categorias = (
                "informacoes",
                "preferencias",
                "objetivos",
                "ideias",
                "decisoes"
            )

            existe = any(
                informacoes_semelhantes(informacao, str(item))
                for nome_categoria in categorias
                for item in perfil.get(nome_categoria, [])
            )

            if not existe:
                perfil.setdefault(categoria, []).append(informacao)
                salvar_perfil(perfil)
                return "Informação salva na minha memória!"

            return "Essa informação já está registrada na minha memória."

    return None

def gerar_resumo(cliente, config, historico_antigo, resumos_anteriores):
    mensagens_usuario = []

    for mensagem in historico_antigo:
        if mensagem.get("role") != "user":
            continue

        conteudo = mensagem.get("content", "")
        if not isinstance(conteudo, str):
            continue

        conteudo = conteudo.strip()

        if len(conteudo) < 15:
            continue

        conteudo_normalizado = conteudo.casefold()

        comandos_temporarios = (
            "abrir configurações",
            "abrir configuracoes",
            "abrir bluetooth",
            "ativar bluetooth",
            "desativar bluetooth",
            "ligar bluetooth",
            "desligar bluetooth",
        )

        if any(comando in conteudo_normalizado for comando in comandos_temporarios):
            continue

        mensagens_usuario.append(conteudo)

    if not mensagens_usuario:
        raise ValueError("Não existem declarações suficientes para resumir.")

    categorias = (
        "INFORMAÇÕES",
        "PREFERÊNCIAS",
        "OBJETIVOS",
        "PROJETOS",
        "DECISÕES"
    )

    resposta = gerar_resposta(
        cliente,
        config["ia"]["modelo"],
        0.1,
        config["ia"]["max_tokens"],
        [
            {
                "role": "system",
                "content": (
                    "Você gerencia a memória de longo prazo do ULTRON. "
                    "Registre somente declarações diretas e relevantes do usuário. "
                    "Não use mensagens do assistente como fatos do usuário. "
                    "Ignore comandos isolados, testes, saudações, despedidas, "
                    "confirmações passageiras e pedidos temporários. "
                    "Não transforme perguntas ou hipóteses em objetivos. "
                    "Não registre estados temporários, como estar online. "
                    "Preserve informações anteriores que continuem válidas. "
                    "Remova duplicações e respeite correções explícitas. "
                    "Não invente informações. "
                    "Organize o resultado usando estas categorias: "
                    + ", ".join(categorias)
                    + ". "
                    "Inclua somente categorias com conteúdo real. "
                    "Use português brasileiro. "
                    "Retorne texto simples, sem JSON, listas externas ou "
                    "blocos de código."
                )
            },
            {
                "role": "user",
                "content": (
                    "MEMÓRIA ANTERIOR:\n"
                    + json.dumps(resumos_anteriores, ensure_ascii=False)
                    + "\n\nDECLARAÇÕES DO USUÁRIO:\n"
                    + "\n".join(mensagens_usuario)
                )
            }
        ]
    )

    resumo = resposta.choices[0].message.content

    if not isinstance(resumo, str):
        raise ValueError("A IA não retornou um resumo em texto.")

    resumo = resumo.strip()

    if len(resumo) < 30:
        raise ValueError("O resumo retornado é muito curto.")

    resumo_normalizado = resumo.upper()

    if not any(categoria in resumo_normalizado for categoria in categorias):
        raise ValueError("O resumo não contém nenhuma categoria válida.")

    if resumo.startswith("[") or resumo.startswith("{"):
        raise ValueError("O resumo retornou um formato JSON inesperado.")

    return resumo


def listar_backups():
    if not os.path.isdir(PASTA_BACKUPS):
        return "A pasta de backups não existe."

    prefixos = (
        "perfil.json_",
        "memoria.json_",
        "resumo_memoria.json_"
    )

    nomes_legados = (
        "perfil_backup.json",
        "memoria_backup.json",
        "resumo_backup.json"
    )

    arquivos = []

    for nome in os.listdir(PASTA_BACKUPS):
        caminho = os.path.join(PASTA_BACKUPS, nome)

        if os.path.islink(caminho) or not os.path.isfile(caminho):
            continue

        backup_valido = (
            any(nome.startswith(prefixo) for prefixo in prefixos)
            and nome.endswith(".bak")
        ) or nome in nomes_legados

        if backup_valido:
            arquivos.append(nome)

    if not arquivos:
        return "Não existem backups disponíveis."

    arquivos.sort(
        key=lambda nome: os.path.getmtime(
            os.path.join(PASTA_BACKUPS, nome)
        ),
        reverse=True
    )

    resposta = "BACKUPS DISPONÍVEIS:\n"

    for nome in arquivos:
        resposta += f"- {nome}\n"

    return resposta

PENDENCIA_RESTAURACAO = None
PENDENCIA_EXCLUSAO = None
PENDENCIA_EXCLUSAO_CONHECIMENTO = None
PENDENCIA_APRENDIZADO = None
PENDENCIA_ATUALIZACAO = None
PENDENCIA_RESTAURACAO_CONHECIMENTO = None
PENDENCIA_EXCLUSAO_BACKUP = None


def calcular_hash_backup(caminho):
    with open(caminho, "rb") as arquivo:
        return hashlib.file_digest(arquivo, "sha256").hexdigest()


def solicitar_restauracao(nome_backup):
    global PENDENCIA_RESTAURACAO

    nome_backup = nome_backup.strip()

    if os.path.basename(nome_backup) != nome_backup:
        return "Nome de backup inválido."


    destinos = {
        "perfil_backup.json": "perfil.json",
        "memoria_backup.json": "memoria.json",
        "resumo_backup.json": "resumo_memoria.json"
    }

    destino = destinos.get(nome_backup)

    if destino is None and nome_backup.endswith(".bak"):
        prefixos = {
            "perfil.json_": "perfil.json",
            "memoria.json_": "memoria.json",
            "resumo_memoria.json_": "resumo_memoria.json"
        }

        for prefixo, arquivo_destino in prefixos.items():
            if nome_backup.startswith(prefixo):
                destino = arquivo_destino
                break

    if destino is None:
        return "Backup não reconhecido. Consulte a lista de backups."

    caminho = os.path.join(PASTA_BACKUPS, nome_backup)

    if os.path.islink(caminho):
        return "Backup inválido: links simbólicos não são permitidos."

    if not os.path.isfile(caminho):
        return "Esse backup não existe."

    try:
        dados_backup = os.stat(caminho)
    except OSError:
        return "Não foi possível verificar o backup."

    try:
        hash_backup = calcular_hash_backup(caminho)
    except OSError:
        return "Não foi possível calcular a integridade do backup."

    PENDENCIA_RESTAURACAO = (
        nome_backup,
        destino,
        dados_backup.st_size,
        dados_backup.st_mtime_ns,
        hash_backup
    )

    return (
        f"Você solicitou restaurar {nome_backup}.\n"
        f"O arquivo atual {destino} será substituído.\n"
        f"Para confirmar, digite: confirmo restaurar {nome_backup}\n"
        "Para desistir, digite: cancelar restauração"
    )



def processar_comando_planejador(texto_comando, texto_normalizado):
    if texto_normalizado.startswith("criar plano:"):
        dados = texto_comando.split(":", 1)[1].split("|")

        if len(dados) < 2:
            return (
                "Formato: criar plano: objetivo | etapa 1 | etapa 2"
            )

        objetivo = dados[0].strip()
        etapas = [item.strip() for item in dados[1:]]

        try:
            plano = criar_plano(objetivo, etapas)
            return (
                "PLANO CRIADO COM SUCESSO!\n"
                f"ID: {plano['id']}\n"
                f"Objetivo: {plano['objetivo']}\n"
                f"Etapas: {len(plano['etapas'])}"
            )
        except (ValueError, TypeError) as erro:
            return f"Não foi possível criar o plano: {erro}"

    if texto_normalizado in ("listar planos", "liste meus planos"):
        planos = listar_planos()

        if not planos:
            return "Ainda não existem planos cadastrados."

        linhas = ["PLANOS CADASTRADOS:"]

        for plano in planos:
            concluidas = sum(
                etapa["status"] == "concluida"
                for etapa in plano["etapas"]
            )
            linhas.append(
                f"\nID: {plano['id']} | "
                f"Objetivo: {plano['objetivo']} | "
                f"Progresso: {concluidas}/{len(plano['etapas'])} | "
                f"Status: {plano['status']}"
            )

        return "\n".join(linhas)

    if texto_normalizado.startswith("ver plano "):
        id_plano = texto_comando.split(maxsplit=2)[2].strip()
        plano = obter_plano(id_plano)

        if plano is None:
            return "Plano não encontrado."

        linhas = [
            f"OBJETIVO: {plano['objetivo']}",
            f"ID: {plano['id']}",
            f"STATUS: {plano['status']}",
            "",
            "ETAPAS:"
        ]

        for etapa in plano["etapas"]:
            linhas.append(
                f"{etapa['id']}. {etapa['descricao']} "
                f"[{etapa['status']}]"
            )

        return "\n".join(linhas)

    if texto_normalizado.startswith("atualizar etapa "):
        dados = texto_comando[len("atualizar etapa "):].split("|")

        if len(dados) != 3:
            return (
                "Formato: atualizar etapa ID_PLANO | "
                "ID_ETAPA | pendente/em_andamento/concluida"
            )

        id_plano = dados[0].strip()

        try:
            id_etapa = int(dados[1].strip())
        except ValueError:
            return "O número da etapa precisa ser um número inteiro."

        status = normalizar_texto(dados[2].strip())

        try:
            plano = atualizar_etapa(id_plano, id_etapa, status)
            return (
                f"Etapa {id_etapa} atualizada.\n"
                f"Objetivo: {plano['objetivo']}\n"
                f"Status do plano: {plano['status']}"
            )
        except (ValueError, TypeError) as erro:
            return f"Não foi possível atualizar a etapa: {erro}"

    if texto_normalizado.startswith("reabrir etapa "):
        dados = texto_comando[len("reabrir etapa "):].split("|")

        if len(dados) != 2:
            return "Formato: reabrir etapa ID_PLANO | ID_ETAPA"

        id_plano = dados[0].strip()

        try:
            id_etapa = int(dados[1].strip())
        except ValueError:
            return "O número da etapa precisa ser um número inteiro."

        try:
            plano = reabrir_etapa(id_plano, id_etapa)
            return (
                f"Etapa {id_etapa} reaberta com sucesso.\n"
                f"Objetivo: {plano['objetivo']}\n"
                f"Status do plano: {plano['status']}"
            )
        except (ValueError, TypeError) as erro:
            return f"Não foi possível reabrir a etapa: {erro}"

    if texto_normalizado.startswith("definir dependencias "):
        dados = texto_comando[len("definir dependencias "):].split("|")

        if len(dados) != 3:
            return "Formato: definir dependencias ID_PLANO | ID_ETAPA | ID_DEPENDENCIA1,ID_DEPENDENCIA2"

        id_plano = dados[0].strip()

        try:
            id_etapa = int(dados[1].strip())
            dependencias = [int(item.strip()) for item in dados[2].split(",") if item.strip()]
        except ValueError:
            return "Os IDs das etapas precisam ser numeros inteiros."

        try:
            plano = definir_dependencias(id_plano, id_etapa, dependencias)
            return "Dependencias da etapa {} atualizadas no plano {}.".format(id_etapa, plano["id"])
        except (ValueError, TypeError) as erro:
            return "Nao foi possivel definir as dependencias: {}".format(erro)

    if texto_normalizado.startswith("definir prioridade "):
        dados = texto_comando[len("definir prioridade "):].split("|")
        if len(dados) != 3:
            return "Formato: definir prioridade ID_PLANO | ID_ETAPA | PRIORIDADE"
        id_plano = dados[0].strip()
        try:
            id_etapa = int(dados[1].strip())
        except ValueError:
            return "O ID da etapa precisa ser um numero inteiro."
        prioridade = normalizar_texto(dados[2].strip())
        try:
            plano = definir_prioridade(id_plano, id_etapa, prioridade)
            return "Prioridade da etapa {} atualizada para {} no plano {}.".format(id_etapa, prioridade, plano["id"])
        except (ValueError, TypeError) as erro:
            return "Nao foi possivel definir a prioridade: {}".format(erro)

    return None



def salvar_plano_da_resposta(cliente, config, mensagem_usuario, resposta_ia):
    mensagens = [
        {
            "role": "system",
            "content": (
                "Extraia um plano de ação da resposta fornecida. "
                "Use somente etapas presentes na resposta. "
                "Não invente tarefas. "
                "O objetivo deve representar o pedido original do usuário. "
                "Organize as ações em etapas curtas e ordenadas. "
                "Retorne somente JSON válido, sem Markdown, neste formato: "
                '{"objetivo": "objetivo", "etapas": ["etapa 1", "etapa 2"]}. '
                "Se não existir um plano de ação claro, retorne "
                '{"objetivo": "", "etapas": []}. '
                "Limite o resultado a 30 etapas."
            )
        },
        {
            "role": "user",
            "content": (
                "PEDIDO ORIGINAL:\n"
                + mensagem_usuario
                + "\n\nPLANO GERADO:\n"
                + resposta_ia
            )
        }
    ]

    resposta_extracao = gerar_resposta(
        cliente,
        config["ia"]["modelo"],
        0.1,
        min(config["ia"]["max_tokens"], 1200),
        mensagens
    )

    conteudo = resposta_extracao.choices[0].message.content

    if not isinstance(conteudo, str) or not conteudo.strip():
        raise ValueError("A extração não retornou conteúdo válido.")

    conteudo = conteudo.strip()
    conteudo = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        conteudo,
        flags=re.IGNORECASE
    )

    inicio = conteudo.find("{")
    if inicio < 0:
        raise ValueError("JSON do plano não encontrado.")

    dados, _ = json.JSONDecoder().raw_decode(conteudo[inicio:])

    objetivo = dados.get("objetivo")
    etapas = dados.get("etapas")

    if not isinstance(objetivo, str) or not objetivo.strip():
        raise ValueError("Objetivo do plano inválido.")

    if not isinstance(etapas, list) or not 1 <= len(etapas) <= 30:
        raise ValueError("Quantidade de etapas inválida.")

    if any(
        not isinstance(etapa, str) or not etapa.strip()
        for etapa in etapas
    ):
        raise ValueError("Uma ou mais etapas são inválidas.")

    objetivo = objetivo.strip()
    etapas = [etapa.strip() for etapa in etapas]

    objetivo_normalizado = normalizar_texto(objetivo)

    for plano_existente in listar_planos():
        if normalizar_texto(
            plano_existente.get("objetivo", "")
        ) == objetivo_normalizado:
            return (
                "\n\nEste objetivo já possui um plano cadastrado. "
                f"ID: {plano_existente['id']}"
            )

    plano = criar_plano(objetivo, etapas)

    return (
        "\n\nPLANO SALVO NA MEMÓRIA DO ULTRON!\n"
        f"ID: {plano['id']}\n"
        f"Etapas cadastradas: {len(plano['etapas'])}"
    )


def solicitar_exclusao_backup(nome_backup):
    global PENDENCIA_EXCLUSAO_BACKUP

    nome_backup = nome_backup.strip()

    if os.path.basename(nome_backup) != nome_backup:
        return "Nome de backup inválido."

    prefixos = (
        "perfil.json_",
        "memoria.json_",
        "resumo_memoria.json_"
    )
    nomes_legados = (
        "perfil_backup.json",
        "memoria_backup.json",
        "resumo_backup.json"
    )

    valido = (
        any(nome_backup.startswith(p) for p in prefixos)
        and nome_backup.endswith(".bak")
    ) or nome_backup in nomes_legados

    if not valido:
        return "Esse tipo de backup não pode ser excluído."

    caminho = os.path.join(PASTA_BACKUPS, nome_backup)

    if os.path.islink(caminho) or not os.path.isfile(caminho):
        return "Backup não encontrado ou inválido."

    dados = os.stat(caminho)

    try:
        hash_backup = calcular_hash_backup(caminho)
    except OSError:
        return "Não foi possível verificar a integridade do backup."

    PENDENCIA_EXCLUSAO_BACKUP = (
        nome_backup,
        dados.st_size,
        dados.st_mtime_ns,
        hash_backup
    )

    return (
        f"Você solicitou excluir o backup {nome_backup}.\n"
        "Essa operação não poderá ser desfeita.\n"
        f"Para confirmar, digite: confirmo excluir backup {nome_backup}\n"
        "Para desistir, digite: cancelar exclusao backup"
    )


def processar_mensagem(cliente, config, mensagem):
    global PENDENCIA_RESTAURACAO, PENDENCIA_EXCLUSAO, PENDENCIA_EXCLUSAO_CONHECIMENTO, PENDENCIA_APRENDIZADO, PENDENCIA_ATUALIZACAO, PENDENCIA_RESTAURACAO_CONHECIMENTO, PENDENCIA_EXCLUSAO_BACKUP
    texto_comando = mensagem.strip()
    texto_normalizado = normalizar_texto(texto_comando)

    if texto_normalizado.startswith("ultron,"):
        texto_comando = texto_comando.split(",", 1)[1].strip()
        texto_normalizado = normalizar_texto(texto_comando)


    if texto_normalizado in (
        "verifique a integridade da base de conhecimento",
        "audite a base de conhecimento",
        "verifique os conhecimentos"
    ):
        auditoria = auditar_integridade_conhecimentos()

        resposta = [
            "AUDITORIA DA BASE DE CONHECIMENTO",
            f"Status: {auditoria['status']}",
            f"Total de registros: {auditoria['total_registros']}",
        ]

        if "registros_validos" in auditoria:
            resposta.append(
                f"Registros válidos: {auditoria['registros_validos']}"
            )

        if auditoria["erros"]:
            resposta.append("")
            resposta.append("ERROS:")
            resposta.extend(
                f"- {erro}" for erro in auditoria["erros"]
            )

        if auditoria["avisos"]:
            resposta.append("")
            resposta.append("AVISOS:")
            resposta.extend(
                f"- {aviso}" for aviso in auditoria["avisos"]
            )

        if not auditoria["erros"] and not auditoria["avisos"]:
            resposta.append("Nenhum problema encontrado.")

        resposta.append("")
        resposta.append("Nenhum conhecimento foi alterado.")

        return "\n".join(resposta)


    if texto_normalizado in (
        "execute o diagnostico geral",
        "diagnostico geral",
        "verifique o sistema",
        "diagnostico do ultron"
    ):
        return executar_diagnostico()

    if texto_normalizado in (
        "analise de saude",
        "saude do ultron",
        "verifique a saude do sistema",
        "analise inteligente de saude"
    ):
        return gerar_relatorio_saude()

    if texto_normalizado in (
        "iniciar monitoramento",
        "iniciar monitoramento do ultron"
    ):
        return iniciar_monitoramento()

    if texto_normalizado in (
        "parar monitoramento",
        "parar monitoramento do ultron"
    ):
        return parar_monitoramento()

    if texto_normalizado in (
        "status do monitoramento",
        "status do monitoramento do ultron"
    ):
        return obter_status_monitoramento()

    if texto_normalizado in (
        "historico do monitoramento",
        "historico de monitoramento"
    ):
        return consultar_historico_monitoramento()


    # APRENDIZADO CONTROLADO

    if texto_normalizado == "cancelar aprendizado":
        if PENDENCIA_APRENDIZADO is None:
            return "Não existe aprendizado pendente."

        PENDENCIA_APRENDIZADO = None
        return "Proposta de aprendizado cancelada."

    if texto_normalizado == "confirmar aprendizado mesmo assim":
        if PENDENCIA_APRENDIZADO is None:
            return "Não existe aprendizado pendente."

        proposta = PENDENCIA_APRENDIZADO

        resultado = adicionar_conhecimento(
            proposta["titulo"],
            proposta["conteudo"],
            proposta["categoria"]
        )

        PENDENCIA_APRENDIZADO = None
        return resultado

    if texto_normalizado == "confirmar aprendizado":
        if PENDENCIA_APRENDIZADO is None:
            return "Não existe aprendizado pendente."

        proposta = PENDENCIA_APRENDIZADO

        semelhantes = verificar_conhecimentos_semelhantes(
            proposta["titulo"],
            proposta["conteudo"],
            proposta["categoria"]
        )

        contradicoes = verificar_contradicoes(
            proposta["titulo"],
            proposta["conteudo"]
        )

        if semelhantes or contradicoes:
            resposta = [
                "ATENÇÃO: encontrei possíveis problemas no novo conhecimento:"
            ]

            if semelhantes:
                resposta.append("")
                resposta.append("CONHECIMENTOS SEMELHANTES:")

                for item in semelhantes:
                    resposta.append(
                        f"- {item['titulo']} ({item['motivo']})"
                    )

            if contradicoes:
                resposta.append("")
                resposta.append("POSSÍVEIS CONTRADIÇÕES:")

                for item in contradicoes:
                    resposta.append(
                        f"- {item['titulo']} ({item['motivo']})"
                    )

            resposta.append("")
            resposta.append(
                "Para salvar mesmo assim, digite: "
                "confirmar aprendizado mesmo assim"
            )
            resposta.append(
                "Para desistir, digite: cancelar aprendizado"
            )

            return "\n".join(resposta)

        resultado = adicionar_conhecimento(
            proposta["titulo"],
            proposta["conteudo"],
            proposta["categoria"]
        )

        PENDENCIA_APRENDIZADO = None
        return resultado

    if texto_normalizado.startswith("aprender conhecimento:"):
        if PENDENCIA_APRENDIZADO is not None:
            return (
                "Já existe uma proposta pendente. "
                "Confirme ou cancele antes de criar outra."
            )

        dados = texto_comando.split(":", 1)[1].split("|")

        if len(dados) not in (2, 3):
            return (
                "Formato inválido. Use:\n"
                "aprender conhecimento: título | conteúdo | categoria"
            )

        titulo = dados[0].strip()
        conteudo = dados[1].strip()
        categoria = dados[2].strip() if len(dados) == 3 else "geral"

        if not titulo or not conteudo:
            return "Título e conteúdo são obrigatórios."

        PENDENCIA_APRENDIZADO = {
            "titulo": titulo,
            "conteudo": conteudo,
            "categoria": categoria or "geral"
        }

        return (
            "PROPOSTA DE APRENDIZADO:\n"
            f"Título: {titulo}\n"
            f"Conteúdo: {conteudo}\n"
            f"Categoria: {categoria or 'geral'}\n\n"
            "Para salvar, digite: confirmar aprendizado\n"
            "Para cancelar, digite: cancelar aprendizado"
        )

    if texto_normalizado == "cancelar exclusao de conhecimento":
        if PENDENCIA_EXCLUSAO_CONHECIMENTO is None:
            return "Não existe exclusão de conhecimento pendente."
        PENDENCIA_EXCLUSAO_CONHECIMENTO = None
        return "Exclusão de conhecimento cancelada."

    if texto_normalizado == "confirmo excluir conhecimento":
        if PENDENCIA_EXCLUSAO_CONHECIMENTO is None:
            return "Não existe exclusão de conhecimento pendente."

        proposta = PENDENCIA_EXCLUSAO_CONHECIMENTO
        titulo = proposta["titulo"]
        conhecimentos = carregar_conhecimentos()

        encontrados = [
            item for item in conhecimentos
            if isinstance(item, dict)
            and normalizar_texto(item.get("titulo", ""))
            == normalizar_texto(titulo)
        ]

        if len(encontrados) != 1:
            PENDENCIA_EXCLUSAO_CONHECIMENTO = None
            if not encontrados:
                return "O conhecimento não existe mais. Exclusão cancelada."
            return "Existem títulos duplicados. Exclusão cancelada."

        item_atual = encontrados[0]

        if (
            item_atual.get("conteudo", "") != proposta["conteudo"]
            or item_atual.get("categoria", "geral") != proposta["categoria"]
        ):
            PENDENCIA_EXCLUSAO_CONHECIMENTO = None
            return (
                "O conhecimento foi alterado desde a solicitação. "
                "Exclusão cancelada. Faça uma nova solicitação se ainda desejar excluí-lo."
            )

        resultado = excluir_conhecimento(titulo)
        PENDENCIA_EXCLUSAO_CONHECIMENTO = None
        return resultado

    if texto_normalizado == "cancelar exclusao":
        if PENDENCIA_EXCLUSAO is None:
            return "Não existe exclusão pendente."

        PENDENCIA_EXCLUSAO = None
        return "Exclusão cancelada. A memória foi preservada."

    if texto_normalizado == "confirmo excluir":
        if PENDENCIA_EXCLUSAO is None:
            return "Não existe exclusão pendente."

        categoria, item = PENDENCIA_EXCLUSAO
        perfil = carregar_perfil()
        itens = perfil.get(categoria, [])

        encontrados = [
            i for i, valor in enumerate(itens)
            if str(valor) == item
        ]

        if len(encontrados) != 1:
            PENDENCIA_EXCLUSAO = None
            return "A memória mudou ou não está mais disponível. Nenhuma exclusão foi feita."

        del itens[encontrados[0]]
        perfil[categoria] = itens
        salvar_perfil(perfil, permitir_reducao=True)

        PENDENCIA_EXCLUSAO = None
        return "Memória excluída com sucesso!"

    if texto_normalizado in (
        "liste meus backups",
        "listar meus backups",
        "quais backups voce possui"
    ):
        return listar_backups()

    if texto_normalizado.startswith("excluir backup "):
        nome = texto_comando[len("excluir backup "):].strip()
        return solicitar_exclusao_backup(nome)

    if texto_normalizado == "cancelar exclusao backup":
        if PENDENCIA_EXCLUSAO_BACKUP is None:
            return "Não existe exclusão de backup pendente."
        PENDENCIA_EXCLUSAO_BACKUP = None
        return "Exclusão de backup cancelada."

    if texto_normalizado.startswith("confirmo excluir backup "):
        nome = texto_comando[len("confirmo excluir backup "):].strip()

        if PENDENCIA_EXCLUSAO_BACKUP is None:
            return "Não existe exclusão de backup pendente."

        nome_pendente, tamanho, modificacao, hash_original = PENDENCIA_EXCLUSAO_BACKUP

        if nome != nome_pendente:
            return "O nome do backup não corresponde à solicitação pendente."

        caminho = os.path.join(PASTA_BACKUPS, nome)

        try:
            if os.path.islink(caminho) or not os.path.isfile(caminho):
                raise FileNotFoundError("Backup não encontrado ou inválido.")

            dados = os.stat(caminho)
            if (dados.st_size, dados.st_mtime_ns) != (tamanho, modificacao):
                raise ValueError("O backup foi alterado desde a solicitação.")

            hash_atual = calcular_hash_backup(caminho)
            if hash_atual != hash_original:
                raise ValueError("A integridade do backup foi alterada.")

            resultado = excluir_backup_seguro(nome, hash_original)
            PENDENCIA_EXCLUSAO_BACKUP = None
            return resultado

        except Exception as erro:
            PENDENCIA_EXCLUSAO_BACKUP = None
            return f"Falha ao excluir backup: {erro}"

    if texto_normalizado.startswith("restaurar backup visual "):
        try:
            resposta_visual_comando = processar_comando_memoria_visual(
                texto_normalizado
            )
        except Exception as erro:
            print("ERRO AO RESTAURAR BACKUP VISUAL:", erro)
            return (
                "Não foi possível concluir a restauração visual. "
                "Consulte o terminal para verificar o erro."
            )

        if resposta_visual_comando is not None:
            return resposta_visual_comando

    if texto_normalizado.startswith("restaurar backup "):
        nome = texto_comando[len("restaurar backup "):].strip()
        return solicitar_restauracao(nome)

    if texto_normalizado == "cancelar restauracao":
        if PENDENCIA_RESTAURACAO is None:
            return "Não existe restauração pendente."

        PENDENCIA_RESTAURACAO = None
        return "Restauração cancelada."

    if texto_normalizado.startswith("confirmo restaurar "):
        nome = texto_comando[len("confirmo restaurar "):].strip()

        if PENDENCIA_RESTAURACAO is None:
            return "Não existe restauração pendente."

        nome_pendente, destino, tamanho, modificacao, hash_original = PENDENCIA_RESTAURACAO

        if nome != nome_pendente:
            return "O nome do backup não corresponde à solicitação pendente."

        try:
            caminho = os.path.join(PASTA_BACKUPS, nome)

            if os.path.islink(caminho) or not os.path.isfile(caminho):
                raise ValueError("Backup inexistente ou inválido.")

            dados_backup = os.stat(caminho)

            if (dados_backup.st_size, dados_backup.st_mtime_ns) != (tamanho, modificacao):
                raise ValueError("O backup foi alterado desde a solicitação.")

            hash_atual = calcular_hash_backup(caminho)

            if hash_atual != hash_original:
                raise ValueError("A integridade do backup foi alterada desde a solicitação.")

            resultado = restaurar_backup(nome, destino)
            PENDENCIA_RESTAURACAO = None
            return resultado
        except Exception as erro:
            PENDENCIA_RESTAURACAO = None
            return f"Falha ao restaurar backup: {erro}"

    # COMANDOS DA BASE DE CONHECIMENTO
    if texto_normalizado in (
        "liste meus conhecimentos",
        "listar meus conhecimentos",
        "liste os conhecimentos",
        "listar conhecimentos"
    ):
        return listar_conhecimentos()

    if texto_normalizado in (
        "listar conhecimentos pendentes",
        "liste conhecimentos pendentes",
        "listar conhecimentos para revisao"
    ):
        return listar_conhecimentos_pendentes()

    import re

    comando_historico = re.match(
        r"^consultar historico (?:do )?conhecimento (.+)$",
        texto_normalizado
    )

    if comando_historico:
        return consultar_historico_conhecimento(
            comando_historico.group(1).strip()
        )

    comando_consulta = re.match(
        r"^consultar conhecimento (.+)$",
        texto_normalizado
    )

    if comando_consulta:
        return consultar_conhecimento_detalhado(
            comando_consulta.group(1).strip()
        )

    comando_desatualizados = re.match(
        r"^(?:listar|liste) conhecimentos desatualizados(?: (\d+) dias?)?$",
        texto_normalizado
    )

    if comando_desatualizados:
        dias = int(comando_desatualizados.group(1) or 90)

        if dias < 1 or dias > 36500:
            return "Informe um prazo entre 1 e 36500 dias."

        return listar_conhecimentos_desatualizados(dias)

    comando_revisao = re.match(
        r"^marcar conhecimento (.+?) para revisao$",
        texto_normalizado
    )

    if comando_revisao:
        return marcar_conhecimento_para_revisao(
            comando_revisao.group(1).strip()
        )

    comando_revisado = re.match(
        r"^revisar conhecimento (.+)$",
        texto_normalizado
    )

    if comando_revisado:
        return registrar_revisao_conhecimento(
            comando_revisado.group(1).strip()
        )


    # RESTAURACAO DE VERSOES DO CONHECIMENTO

    if texto_normalizado == "cancelar restauracao de conhecimento":
        if PENDENCIA_RESTAURACAO_CONHECIMENTO is None:
            return "Não existe restauração de conhecimento pendente."

        PENDENCIA_RESTAURACAO_CONHECIMENTO = None
        return "Restauração de conhecimento cancelada. Nenhum registro foi alterado."

    if texto_normalizado == "confirmar restauracao de conhecimento":
        if PENDENCIA_RESTAURACAO_CONHECIMENTO is None:
            return "Não existe restauração de conhecimento pendente."

        proposta = PENDENCIA_RESTAURACAO_CONHECIMENTO
        conhecimentos = carregar_conhecimentos()

        encontrados = [
            item for item in conhecimentos
            if normalizar_texto(item.get("titulo", ""))
            == normalizar_texto(proposta["titulo"])
        ]

        if len(encontrados) != 1:
            PENDENCIA_RESTAURACAO_CONHECIMENTO = None
            return "Registro não encontrado ou duplicado. Restauração cancelada."

        item = encontrados[0]

        if (
            item.get("conteudo", "") != proposta["conteudo_atual"]
            or item.get("categoria", "geral") != proposta["categoria_atual"]
        ):
            PENDENCIA_RESTAURACAO_CONHECIMENTO = None
            return "O conhecimento foi alterado desde a solicitação. Restauração cancelada por segurança."

        resultado = atualizar_conhecimento(
            proposta["titulo"],
            proposta["conteudo_restaurado"],
            proposta["categoria_restaurada"]
        )

        PENDENCIA_RESTAURACAO_CONHECIMENTO = None
        return resultado

    restauracao = re.match(
        r"^restaurar versao (\d+) do conhecimento (.+)$",
        texto_normalizado,
        re.IGNORECASE
    )

    if restauracao:
        if PENDENCIA_RESTAURACAO_CONHECIMENTO is not None:
            return "Já existe uma restauração pendente. Confirme ou cancele antes de solicitar outra."

        versao = int(restauracao.group(1))
        titulo = restauracao.group(2).strip()

        conhecimentos = carregar_conhecimentos()

        encontrados = [
            item for item in conhecimentos
            if normalizar_texto(item.get("titulo", "")) == normalizar_texto(titulo)
        ]

        if len(encontrados) != 1:
            return "Conhecimento não encontrado ou existem títulos duplicados."

        versao_desejada = obter_versao_conhecimento(titulo, versao)

        if not isinstance(versao_desejada, dict):
            return versao_desejada

        item = encontrados[0]

        PENDENCIA_RESTAURACAO_CONHECIMENTO = {
            "titulo": item["titulo"],
            "versao": versao,
            "conteudo_atual": item.get("conteudo", ""),
            "categoria_atual": item.get("categoria", "geral"),
            "conteudo_restaurado": versao_desejada["conteudo"],
            "categoria_restaurada": versao_desejada["categoria"]
        }

        return (
            "PROPOSTA DE RESTAURAÇÃO DE CONHECIMENTO:\n\n"
            f"Título: {item['titulo']}\n"
            f"Versão solicitada: {versao}\n"
            f"Conteúdo atual: {item.get('conteudo', '')}\n"
            f"Conteúdo da versão: {versao_desejada['conteudo']}\n"
            f"Categoria da versão: {versao_desejada['categoria']}\n\n"
            "Para restaurar, digite: confirmar restauração de conhecimento\n"
            "Para cancelar, digite: cancelar restauração de conhecimento"
        )

    if texto_normalizado == "cancelar atualizacao de conhecimento":
        if PENDENCIA_ATUALIZACAO is None:
            return "Não existe atualização pendente."

        PENDENCIA_ATUALIZACAO = None
        return "Atualização de conhecimento cancelada. O registro antigo foi preservado."

    if texto_normalizado in (
        "confirmar atualizacao de conhecimento",
        "confirmar atualizacao de conhecimento mesmo assim"
    ):
        if PENDENCIA_ATUALIZACAO is None:
            return "Não existe atualização pendente."

        proposta = PENDENCIA_ATUALIZACAO
        conhecimentos = carregar_conhecimentos()

        encontrados = [
            item for item in conhecimentos
            if normalizar_texto(item.get("titulo", ""))
            == normalizar_texto(proposta["titulo"])
        ]

        if len(encontrados) != 1:
            PENDENCIA_ATUALIZACAO = None
            return "O registro não foi encontrado ou existem títulos duplicados. Atualização cancelada."

        if encontrados[0].get("conteudo", "") != proposta["conteudo_anterior"]:
            PENDENCIA_ATUALIZACAO = None
            return "O registro foi alterado desde a solicitação. Atualização cancelada por segurança."

        if encontrados[0].get("categoria", "geral") != proposta["categoria_anterior"]:
            PENDENCIA_ATUALIZACAO = None
            return "A categoria do registro foi alterada desde a solicitação. Atualização cancelada por segurança."

        if texto_normalizado == "confirmar atualizacao de conhecimento":
            contradicoes = verificar_contradicoes(
                proposta["titulo"],
                proposta["conteudo"]
            )

            if contradicoes:
                resposta = [
                    "ATENÇÃO: encontrei possíveis contradições na atualização:",
                    "",
                    "POSSÍVEIS CONTRADIÇÕES:"
                ]

                for item in contradicoes:
                    resposta.append(
                        f"- {item['titulo']} ({item['motivo']})"
                    )

                resposta.append("")
                resposta.append(
                    "Para atualizar mesmo assim, digite: "
                    "confirmar atualizacao de conhecimento mesmo assim"
                )
                resposta.append(
                    "Para desistir, digite: cancelar atualizacao de conhecimento"
                )

                return "\n".join(resposta)

        resultado = atualizar_conhecimento(
            proposta["titulo"],
            proposta["conteudo"]
        )

        PENDENCIA_ATUALIZACAO = None
        return resultado
    atualizacao = re.match(
        r"^(?:atualize|atualizar)\s+(?:o\s+)?conhecimento\s+(.+?)\s+para\s+(.+)$",
        texto_comando,
        re.IGNORECASE
    )

    if atualizacao:
        if PENDENCIA_ATUALIZACAO is not None:
            return (
                "Já existe uma atualização pendente. "
                "Confirme ou cancele antes de solicitar outra."
            )

        titulo = atualizacao.group(1).strip()
        conteudo = atualizacao.group(2).strip()

        conhecimentos = carregar_conhecimentos()

        encontrados = [
            item for item in conhecimentos
            if normalizar_texto(item.get("titulo", ""))
            == normalizar_texto(titulo)
        ]

        if not encontrados:
            return "Conhecimento não encontrado."

        if len(encontrados) > 1:
            return "Existem títulos duplicados. Atualização cancelada."

        item = encontrados[0]

        if item.get("conteudo", "") == conteudo:
            return "O novo conteúdo é igual ao conteúdo já armazenado."

        PENDENCIA_ATUALIZACAO = {
            "titulo": item["titulo"],
            "conteudo_anterior": item.get("conteudo", ""),
            "categoria_anterior": item.get("categoria", "geral"),
            "conteudo": conteudo
        }

        return (
            "PROPOSTA DE ATUALIZAÇÃO DE CONHECIMENTO:\n\n"
            f"Título: {item['titulo']}\n"
            f"Conteúdo antigo: {item.get('conteudo', '')}\n"
            f"Conteúdo novo: {conteudo}\n\n"
            "Para substituir, digite: confirmar atualização de conhecimento\n"
            "Para preservar o registro antigo, digite: cancelar atualização de conhecimento"
        )

    exclusao = re.match(
        r"^(?:exclua|excluir)\s+(?:o\s+)?conhecimento\s+(.+)$",
        texto_comando,
        re.IGNORECASE
    )

    if exclusao:
        if PENDENCIA_EXCLUSAO_CONHECIMENTO is not None:
            return (
                "Já existe uma exclusão de conhecimento pendente. "
                "Confirme ou cancele antes de solicitar outra."
            )

        titulo = exclusao.group(1).strip()
        conhecimentos = carregar_conhecimentos()

        encontrados = [
            item for item in conhecimentos
            if isinstance(item, dict)
            and normalizar_texto(item.get("titulo", ""))
            == normalizar_texto(titulo)
        ]

        if not encontrados:
            return "Conhecimento não encontrado."

        if len(encontrados) > 1:
            return "Existem títulos duplicados. Exclusão cancelada."

        item = encontrados[0]

        PENDENCIA_EXCLUSAO_CONHECIMENTO = {
            "titulo": item["titulo"],
            "conteudo": item.get("conteudo", ""),
            "categoria": item.get("categoria", "geral")
        }

        return (
            f"Você solicitou excluir o conhecimento: {item['titulo']}.\n"
            f"Conteúdo: {item.get('conteudo', '')}\n"
            f"Categoria: {item.get('categoria') or 'geral'}\n\n"
            "Para confirmar, digite: confirmo excluir conhecimento\n"
            "Para desistir, digite: cancelar exclusão de conhecimento"
        )

    resposta_planejador = processar_comando_planejador(
        texto_comando,
        texto_normalizado
    )
    if resposta_planejador is not None:
        return resposta_planejador

    resposta = consultar_memoria(texto_normalizado)
    if resposta is not None:
        return resposta

    resposta = excluir_memoria(texto_comando, texto_normalizado)
    if resposta is not None:
        return resposta

    resposta = alterar_memoria(texto_comando, texto_normalizado)
    if resposta is not None:
        return resposta

    resposta = salvar_nova_memoria(texto_comando, texto_normalizado)
    if resposta is not None:
        return resposta

    try:
        resposta_visual_comando = processar_comando_memoria_visual(
            texto_normalizado
        )
    except Exception as erro:
        print("ERRO AO PROCESSAR COMANDO DA MEMÓRIA VISUAL:", erro)
        return (
            "Não foi possível executar o comando da memória visual. "
            "Consulte o terminal para verificar o erro."
        )

    if resposta_visual_comando is not None:
        return resposta_visual_comando

    try:
        resposta_visual = consultar_memoria_visual(texto_normalizado)
    except Exception as erro:
        print("ERRO AO CONSULTAR MEMÓRIA VISUAL:", erro)
        resposta_visual = None

    if resposta_visual is not None:
        return resposta_visual

    perfil = carregar_perfil()
    historico = carregar_memoria()
    resumos = carregar_resumo()

    conhecimentos = pesquisar_conhecimentos(mensagem)

    contexto_conhecimento = (
        "\nConhecimentos relevantes: "
        + json.dumps(conhecimentos, ensure_ascii=False)
    )

    contexto_resumo = (
        "\nResumo das conversas anteriores: "
        + json.dumps(resumos, ensure_ascii=False)
    )

    contexto_perfil = (
        "\nInformações importantes sobre o usuário: "
        + json.dumps(perfil, ensure_ascii=False)
    )

    historico = limpar_historico(historico)
    historico = adicionar_mensagem(historico, "user", mensagem)

    resposta = gerar_resposta(
        cliente,
        config["ia"]["modelo"],
        config["ia"]["temperatura"],
        config["ia"]["max_tokens"],
        [
            {
                "role": "system",
                "content": (
                    f"Seu nome é {config['assistente']['nome']}. "
                    "Você é um assistente pessoal inteligente e objetivo. "
                    "Responda sempre em português brasileiro. "
                    "Utilize obrigatoriamente as informações do perfil e o resumo "
                    "das conversas anteriores como sua memória persistente. "
                    "Consulte essa memória para responder perguntas sobre o usuário, "
                    "seus objetivos, preferências e projetos. "
                    "Não afirme que a memória não existe ou não está implementada "
                    "quando houver informações disponíveis no contexto. "
                    "Nunca invente funções ou recursos. "
                    "Informe claramente quando uma função ainda não estiver implementada. "
                    f"Seu modelo configurado é {config['ia']['modelo']}, "
                    "utilizando a API da OpenRouter, não execução local offline. "
                    "A voz do ULTRON é reproduzida pelo aplicativo Android usando "
                    "a função nativa TextToSpeech. "
                    "Você pode responder em texto e o aplicativo pode falar sua resposta em voz alta. "
                    "Nunca diga que é incapaz de falar ou gerar áudio por ser um modelo de texto. "
                    "Quando perguntarem sobre sua voz, explique que a reprodução é feita pelo aplicativo Android, "
                    "não diretamente pelo modelo da OpenRouter. "

                    "MEMÓRIA DO USUÁRIO:\n"
                    + contexto_perfil
                    + contexto_resumo
                    + contexto_conhecimento
                )
            }
        ] + obter_mensagens_recentes(historico)
    )

    escolha = resposta.choices[0]
    texto = escolha.message.content

    if not texto:
        raise ValueError("A inteligência artificial retornou uma resposta vazia.")

    if re.search(
        r"\b(?:crie|criar|monte|montar|elabore|elaborar|prepare|preparar|"
        r"gere|gerar|faca|quero|preciso)\b.{0,100}\bplanos?\b",
        normalizar_texto(mensagem)
    ) or re.match(r"^\s*planos?\s*:", normalizar_texto(mensagem)):
        try:
            complemento_plano = salvar_plano_da_resposta(
                cliente,
                config,
                mensagem,
                texto
            )
            if complemento_plano:
                texto += complemento_plano
        except Exception as erro_plano:
            print("ERRO AO SALVAR PLANO AUTOMATICAMENTE:", erro_plano)
            texto += (
                "\n\nNão foi possível salvar o plano automaticamente. "
                "A resposta original foi preservada."
            )

    historico = adicionar_mensagem(historico, "assistant", texto)

    if len(historico) > 30:
        historico_antigo = obter_historico_antigo(historico)
        resumos = carregar_resumo()

        try:
            novo_resumo = gerar_resumo(
                cliente,
                config,
                historico_antigo,
                resumos
            )

            salvar_resumo(resumos + [novo_resumo])
            historico = reduzir_historico(historico)
            print("MEMÓRIA DE LONGO PRAZO ATUALIZADA.")

        except Exception as erro_resumo:
            print("ERRO AO GERAR RESUMO:", erro_resumo)

    salvar_memoria(historico)

    return texto
