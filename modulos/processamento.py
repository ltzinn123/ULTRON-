import json
import os
from modulos.memoria import (
    carregar_perfil,
    salvar_perfil,
    carregar_memoria,
    salvar_memoria,
    carregar_resumo,
    salvar_resumo,
    restaurar_backup,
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
    obter_versao_conhecimento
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
                itens.append(informacao)
                salvar_perfil(perfil)
                return "Informação salva na minha memória!"

            return "Essa informação já está registrada na minha memória."

    return None

def gerar_resumo(cliente, config, historico_antigo, resumos_anteriores):
    mensagens_usuario = "\n".join(
        m["content"]
        for m in historico_antigo
        if m.get("role") == "user"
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
                    "Você é o módulo de memória permanente do ULTRON. "
                    "Registre somente informações declaradas diretamente pelo usuário. "
                    "Não transforme sugestões, perguntas ou respostas do assistente "
                    "em fatos sobre o usuário. "
                    "Não considere desejos sugeridos pelo assistente como objetivos "
                    "ou decisões confirmadas. "
                    "Não invente informações nem deduza características pessoais. "
                    "Preserve fatos anteriores ainda válidos. "
                    "Remova informações duplicadas ou contraditórias. "
                    "Diferencie claramente informações, projetos, objetivos, "
                    "preferências e decisões. "
                    "Não registre configurações técnicas do ULTRON como preferências "
                    "ou características pessoais do usuário. "
                    "Retorne somente a memória atualizada."
                )
            },
            {
                "role": "user",
                "content": (
                    "MEMÓRIA ANTERIOR:\n"
                    + json.dumps(resumos_anteriores, ensure_ascii=False)
                    + "\n\nNOVAS DECLARAÇÕES DO USUÁRIO:\n"
                    + mensagens_usuario
                )
            }
        ]
    )

    resumo = resposta.choices[0].message.content

    if not resumo or len(resumo.strip()) < 30:
        raise ValueError("A IA retornou um resumo vazio ou insuficiente.")

    return resumo.strip()




def listar_backups():
    if not os.path.isdir(PASTA_BACKUPS):
        return "A pasta de backups não existe."

    arquivos = [
        nome for nome in os.listdir(PASTA_BACKUPS)
        if os.path.isfile(os.path.join(PASTA_BACKUPS, nome))
        and nome.endswith((".json", ".bak"))
    ]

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


def solicitar_restauracao(nome_backup):
    global PENDENCIA_RESTAURACAO

    nome_backup = nome_backup.strip()

    destinos = {
        "perfil_backup.json": "perfil.json",
        "memoria_backup.json": "memoria.json",
        "resumo_backup.json": "resumo_memoria.json"
    }

    if nome_backup.startswith("perfil.json_") and nome_backup.endswith(".bak"):
        destino = "perfil.json"
    else:
        destino = destinos.get(nome_backup)

    if destino is None:
        return "Backup não reconhecido. Consulte a lista de backups."

    if os.path.basename(nome_backup) != nome_backup:
        return "Nome de backup inválido."

    caminho = os.path.join(PASTA_BACKUPS, nome_backup)

    if not os.path.isfile(caminho):
        return "Esse backup não existe."

    PENDENCIA_RESTAURACAO = (nome_backup, destino)

    return (
        f"Você solicitou restaurar {nome_backup}.\n"
        f"O arquivo atual {destino} será substituído.\n"
        f"Para confirmar, digite: confirmo restaurar {nome_backup}\n"
        "Para desistir, digite: cancelar restauração"
    )


def processar_mensagem(cliente, config, mensagem):
    global PENDENCIA_RESTAURACAO, PENDENCIA_EXCLUSAO, PENDENCIA_EXCLUSAO_CONHECIMENTO, PENDENCIA_APRENDIZADO, PENDENCIA_ATUALIZACAO, PENDENCIA_RESTAURACAO_CONHECIMENTO
    texto_comando = mensagem.strip()
    texto_normalizado = normalizar_texto(texto_comando)

    if texto_normalizado.startswith("ultron,"):
        texto_comando = texto_comando.split(",", 1)[1].strip()
        texto_normalizado = normalizar_texto(texto_comando)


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

        titulo = PENDENCIA_EXCLUSAO_CONHECIMENTO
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
        salvar_perfil(perfil)

        PENDENCIA_EXCLUSAO = None
        return "Memória excluída com sucesso!"

    if texto_normalizado in (
        "liste meus backups",
        "listar meus backups",
        "quais backups voce possui"
    ):
        return listar_backups()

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

        nome_pendente, destino = PENDENCIA_RESTAURACAO

        if nome != nome_pendente:
            return "O nome do backup não corresponde à solicitação pendente."

        try:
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
            "PROPOSTA DE RESTAURAÇÃO DE CONHECIMENTO:\\n\\n"
            f"Título: {item['titulo']}\\n"
            f"Versão solicitada: {versao}\\n"
            f"Conteúdo atual: {item.get('conteudo', '')}\\n"
            f"Conteúdo da versão: {versao_desejada['conteudo']}\\n"
            f"Categoria da versão: {versao_desejada['categoria']}\\n\\n"
            "Para restaurar, digite: confirmar restauração de conhecimento\\n"
            "Para cancelar, digite: cancelar restauração de conhecimento"
        )

    if texto_normalizado == "cancelar atualizacao de conhecimento":
        if PENDENCIA_ATUALIZACAO is None:
            return "Não existe atualização pendente."

        PENDENCIA_ATUALIZACAO = None
        return "Atualização de conhecimento cancelada. O registro antigo foi preservado."

    if texto_normalizado == "confirmar atualizacao de conhecimento":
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
        titulo = exclusao.group(1).strip()
        PENDENCIA_EXCLUSAO_CONHECIMENTO = titulo
        return (
            f"Você solicitou excluir o conhecimento: {titulo}.\n"
            "Para confirmar, digite: confirmo excluir conhecimento\n"
            "Para desistir, digite: cancelar exclusão de conhecimento"
        )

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

    resposta_visual_comando = processar_comando_memoria_visual(texto_normalizado)
    if resposta_visual_comando is not None:
        return resposta_visual_comando

    resposta_visual = consultar_memoria_visual(texto_normalizado)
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

            salvar_resumo([novo_resumo])
            historico = reduzir_historico(historico)
            print("MEMÓRIA DE LONGO PRAZO ATUALIZADA.")

        except Exception as erro_resumo:
            print("ERRO AO GERAR RESUMO:", erro_resumo)

    salvar_memoria(historico)

    return texto
