import json
import os
import tempfile
import unicodedata
from datetime import datetime

from modulos.memoria import criar_backup

PASTA_PROJETO = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

ARQUIVO_CONHECIMENTO = os.path.join(
    PASTA_PROJETO,
    "conhecimento.json"
)

ARQUIVO_HISTORICO_CONHECIMENTO = os.path.join(
    PASTA_PROJETO,
    "historico_conhecimento.json"
)


def normalizar(texto):
    texto = str(texto or '').casefold()
    texto = unicodedata.normalize("NFD", texto)

    return "".join(
        caractere
        for caractere in texto
        if unicodedata.category(caractere) != "Mn"
    )


def auditar_integridade_conhecimentos():
    problemas = []
    avisos = []

    try:
        with open(
            ARQUIVO_CONHECIMENTO,
            "r",
            encoding="utf-8"
        ) as arquivo:
            dados = json.load(arquivo)

    except FileNotFoundError:
        return {
            "status": "arquivo_ausente",
            "total_registros": 0,
            "erros": ["Arquivo de conhecimento não encontrado."],
            "avisos": []
        }

    except json.JSONDecodeError as erro:
        return {
            "status": "json_corrompido",
            "total_registros": 0,
            "erros": [f"JSON inválido: {erro}"],
            "avisos": []
        }

    if not isinstance(dados, list):
        return {
            "status": "estrutura_invalida",
            "total_registros": 0,
            "erros": ["A raiz do arquivo precisa ser uma lista."],
            "avisos": []
        }

    titulos_encontrados = {}
    registros_validos = 0

    for numero, item in enumerate(dados, start=1):
        if not isinstance(item, dict):
            problemas.append(
                f"Registro {numero}: esperado um dicionário."
            )
            continue

        titulo = item.get("titulo")
        conteudo = item.get("conteudo")
        categoria = item.get("categoria")

        if not isinstance(titulo, str) or not titulo.strip():
            problemas.append(
                f"Registro {numero}: título ausente, vazio ou inválido."
            )
        else:
            titulo_normalizado = normalizar(titulo.strip())

            if titulo_normalizado in titulos_encontrados:
                avisos.append(
                    f"Registros {titulos_encontrados[titulo_normalizado]} "
                    f"e {numero}: título duplicado ({titulo.strip()})."
                )
            else:
                titulos_encontrados[titulo_normalizado] = numero

        if not isinstance(conteudo, str):
            problemas.append(
                f"Registro {numero}: conteúdo ausente ou não textual."
            )
        elif not conteudo.strip():
            avisos.append(
                f"Registro {numero}: conteúdo vazio."
            )

        if not isinstance(categoria, str):
            avisos.append(
                f"Registro {numero}: categoria ausente ou inválida."
            )
        elif not categoria.strip():
            avisos.append(
                f"Registro {numero}: categoria vazia."
            )

        if (
            isinstance(titulo, str)
            and titulo.strip()
            and isinstance(conteudo, str)
            and conteudo.strip()
        ):
            registros_validos += 1

    status = "integra"

    if problemas:
        status = "com_erros"
    elif avisos:
        status = "com_avisos"

    return {
        "status": status,
        "total_registros": len(dados),
        "registros_validos": registros_validos,
        "erros": problemas,
        "avisos": avisos
    }


def carregar_conhecimentos():
    try:
        with open(
            ARQUIVO_CONHECIMENTO,
            "r",
            encoding="utf-8"
        ) as arquivo:
            dados = json.load(arquivo)

        if not isinstance(dados, list):
            raise ValueError("Formato inválido na base de conhecimento.")

        return dados

    except FileNotFoundError:
        return []
    except (json.JSONDecodeError, ValueError) as erro:
        print(f"ERRO AO CARREGAR BASE DE CONHECIMENTO: {erro}")
        return []


def validar_arquivo_antes_de_salvar(caminho, descricao):
    if not os.path.exists(caminho):
        return

    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)

        if not isinstance(dados, list):
            raise ValueError("Formato JSON inválido.")

    except (json.JSONDecodeError, ValueError) as erro:
        raise ValueError(
            f"Salvamento cancelado: {descricao} está corrompido. "
            "O arquivo original foi preservado."
        ) from erro


def salvar_conhecimentos(conhecimentos):
    if not isinstance(conhecimentos, list):
        raise ValueError("A base de conhecimento precisa ser uma lista.")

    for numero, item in enumerate(conhecimentos, start=1):
        if not isinstance(item, dict):
            raise ValueError(
                f"Registro {numero} inválido: esperado um dicionário."
            )

        if not str(item.get("titulo") or "").strip():
            raise ValueError(
                f"Registro {numero} inválido: título obrigatório."
            )

    validar_arquivo_antes_de_salvar(
        ARQUIVO_CONHECIMENTO,
        "base de conhecimento"
    )

    criar_backup(ARQUIVO_CONHECIMENTO)

    arquivo_temporario = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=PASTA_PROJETO,
            suffix=".tmp",
            delete=False
        ) as temporario:
            arquivo_temporario = temporario.name
            json.dump(
                conhecimentos,
                temporario,
                ensure_ascii=False,
                indent=2
            )
            temporario.flush()
            os.fsync(temporario.fileno())

        with open(arquivo_temporario, "r", encoding="utf-8") as temporario:
            json.load(temporario)

        os.replace(arquivo_temporario, ARQUIVO_CONHECIMENTO)
        arquivo_temporario = None

    finally:
        if arquivo_temporario and os.path.exists(arquivo_temporario):
            os.remove(arquivo_temporario)


def adicionar_conhecimento(titulo, conteudo, categoria="geral"):
    titulo = str(titulo or '').strip()
    conteudo = str(conteudo or '').strip()
    categoria = str(categoria or '').strip()

    if not titulo or not conteudo:
        return "Título e conteúdo são obrigatórios."

    conhecimentos = carregar_conhecimentos()

    for item in conhecimentos:
        if not isinstance(item, dict):
            continue

        titulo_existente = str(item.get("titulo", ""))

        if normalizar(titulo_existente) == normalizar(titulo):
            return "Esse conhecimento já está registrado."

    agora = datetime.now().astimezone().isoformat(timespec="seconds")

    conhecimentos.append({
        "titulo": titulo,
        "conteudo": conteudo,
        "categoria": categoria or "geral",
        "criado_em": agora,
        "revisado_em": agora,
        "status_revisao": "atual"
    })

    salvar_conhecimentos(conhecimentos)

    return "Conhecimento registrado com sucesso!"


def verificar_conhecimentos_semelhantes(titulo, conteudo, categoria=None):
    import re
    from difflib import SequenceMatcher

    titulo_novo = normalizar(str(titulo or "").strip())
    conteudo_novo = normalizar(str(conteudo or "").strip())

    palavras_ignoradas = {
        "que", "para", "com", "uma", "uns", "das",
        "dos", "por", "sobre", "como", "mais", "ser",
        "sua", "seu", "sao", "nos", "nas", "entre"
    }

    def extrair_palavras(texto):
        return {
            palavra
            for palavra in re.findall(r"\w+", texto)
            if len(palavra) > 2 and palavra not in palavras_ignoradas
        }

    palavras_conteudo_novo = extrair_palavras(conteudo_novo)
    semelhantes = []

    for item in carregar_conhecimentos():
        if not isinstance(item, dict):
            continue

        if not str(item.get("titulo") or "").strip():
            continue

        titulo_existente = normalizar(str(item.get("titulo") or ""))
        conteudo_existente = normalizar(str(item.get("conteudo") or ""))

        motivo = None

        if titulo_novo == titulo_existente:
            motivo = "Título idêntico"

        elif SequenceMatcher(
            None, titulo_novo, titulo_existente
        ).ratio() >= 0.75:
            motivo = "Título muito parecido"

        else:
            palavras_existentes = extrair_palavras(conteudo_existente)
            intersecao = palavras_conteudo_novo & palavras_existentes

            if (
                len(intersecao) >= 4
                and min(
                    len(palavras_conteudo_novo),
                    len(palavras_existentes)
                ) > 0
                and len(intersecao) / min(
                    len(palavras_conteudo_novo),
                    len(palavras_existentes)
                ) >= 0.55
            ):
                motivo = "Conteúdo com muitas palavras em comum"

        if motivo:
            semelhantes.append({
                "titulo": item.get("titulo", ""),
                "conteudo": item.get("conteudo", ""),
                "categoria": item.get("categoria", "geral"),
                "motivo": motivo
            })

    return semelhantes


def pesquisar_conhecimentos(termo):
    import re

    termo = normalizar(str(termo or "").strip())

    palavras_ignoradas = {
        "o", "a", "os", "as", "e", "de", "da", "do",
        "que", "qual", "quais", "como", "por", "para",
        "me", "um", "uma", "sobre", "explique", "defina",
        "eh", "ser", "sao", "uma", "um"
    }

    sinonimos = {
        "ia": {"inteligencia", "artificial"},
        "inteligencia": {"inteligencia", "artificial"},
        "artificial": {"inteligencia", "artificial"},
        "programar": {"programacao"},
        "programador": {"programacao"},
        "programadores": {"programacao"},
        "programacao": {"programacao"},
        "robo": {"robotica"},
        "robos": {"robotica"},
        "robotica": {"robotica"},
        "circuito": {"eletronica"},
        "circuitos": {"eletronica"},
        "eletronico": {"eletronica"},
        "eletronica": {"eletronica"},
        "componentes": {"eletronica"}
    }

    palavras = {
        palavra
        for palavra in re.findall(r"\w+", termo)
        if len(palavra) > 1 and palavra not in palavras_ignoradas
    }

    if not palavras:
        return []

    conceitos = set()

    for palavra in palavras:
        conceitos.update(sinonimos.get(palavra, {palavra}))

    conhecimentos = carregar_conhecimentos()
    resultados = []

    for item in conhecimentos:
        if not isinstance(item, dict):
            continue
        if not str(item.get("titulo") or "").strip():
            continue

        titulo = normalizar(str(item.get("titulo") or ""))
        conteudo = normalizar(str(item.get("conteudo") or ""))
        categoria = normalizar(str(item.get("categoria") or ""))

        palavras_titulo = set(re.findall(r"\w+", titulo))
        palavras_conteudo = set(re.findall(r"\w+", conteudo))
        palavras_categoria = set(re.findall(r"\w+", categoria))

        pontuacao = 0

        for conceito in conceitos:
            if conceito in palavras_titulo:
                pontuacao += 5
            if conceito in palavras_categoria:
                pontuacao += 3
            if conceito in palavras_conteudo:
                pontuacao += 2

        if pontuacao >= 2:
            resultados.append((pontuacao, item))

    resultados.sort(
        key=lambda resultado: resultado[0],
        reverse=True
    )

    return [
        item
        for pontuacao, item in resultados[:5]
    ]


def listar_conhecimentos():
    conhecimentos = carregar_conhecimentos()

    if not conhecimentos:
        return "A base de conhecimentos está vazia."

    resultado = ["CONHECIMENTOS CADASTRADOS:"]
    numero = 0

    for item in conhecimentos:
        if not isinstance(item, dict):
            continue

        if not str(item.get("titulo") or "").strip():
            continue

        numero += 1
        resultado.append(
            f"\\n{numero}. {item.get('titulo', 'Sem título')}"
            f"\\nCategoria: {item.get('categoria', 'geral')}"
            f"\\nConteúdo: {item.get('conteudo', '')}"
        )

    if numero == 0:
        return "Nenhum registro válido encontrado na base."

    return "\\n".join(resultado)

def atualizar_conhecimento(titulo, novo_conteudo, nova_categoria=None):
    titulo = str(titulo or '').strip()
    novo_conteudo = str(novo_conteudo or '').strip()

    if not titulo or not novo_conteudo:
        return "Título e novo conteúdo são obrigatórios."

    conhecimentos = carregar_conhecimentos()
    encontrados = [
        item for item in conhecimentos
        if isinstance(item, dict)
        and str(item.get("titulo") or "").strip()
        and normalizar(str(item.get("titulo") or "")) == normalizar(titulo)
    ]

    if not encontrados:
        return "Conhecimento não encontrado."
    if len(encontrados) > 1:
        return "Existem títulos duplicados. Atualização cancelada."

    item = encontrados[0]
    conteudo_anterior = str(item.get("conteudo") or "")
    categoria_anterior = str(item.get("categoria") or "geral")
    categoria_nova = categoria_anterior

    if nova_categoria is not None and str(nova_categoria).strip():
        categoria_nova = str(nova_categoria).strip()

    if conteudo_anterior == novo_conteudo and categoria_anterior == categoria_nova:
        return "Nenhuma alteração necessária."

    item["conteudo"] = novo_conteudo
    item["categoria"] = categoria_nova

    salvar_conhecimentos(conhecimentos)

    try:
        registrar_historico_conhecimento(
            titulo,
            conteudo_anterior,
            novo_conteudo,
            categoria_anterior,
            categoria_nova
        )
    except Exception as erro:
        return (
            "Conhecimento atualizado, mas ocorreu um erro "
            f"ao registrar o histórico: {erro}"
        )

    return "Conhecimento atualizado e histórico registrado com sucesso!"


def excluir_conhecimento(titulo):
    titulo = str(titulo or '').strip()

    if not titulo:
        return "Informe o título do conhecimento."

    conhecimentos = carregar_conhecimentos()
    encontrados = [
        item for item in conhecimentos
        if isinstance(item, dict)
        and str(item.get("titulo") or "").strip()
        and normalizar(str(item.get("titulo") or "")) == normalizar(titulo)
    ]

    if not encontrados:
        return "Conhecimento não encontrado."
    if len(encontrados) > 1:
        return "Existem títulos duplicados. Exclusão cancelada."

    conhecimentos.remove(encontrados[0])
    salvar_conhecimentos(conhecimentos)

    return "Conhecimento excluído com sucesso!"


def verificar_contradicoes(titulo, conteudo):
    import re

    titulo_normalizado = normalizar(titulo)
    conteudo_novo = normalizar(str(conteudo).strip())

    palavras_ignoradas = {
        "que", "para", "com", "uma", "uns", "das",
        "dos", "por", "sobre", "como", "mais", "ser",
        "sua", "seu", "sao", "nos", "nas", "entre",
        "the", "and"
    }

    negacoes = {"nao", "nunca", "jamais", "nem", "impossivel"}

    opostos = {
        ("aumenta", "diminui"),
        ("aumentar", "diminuir"),
        ("positivo", "negativo"),
        ("verdadeiro", "falso"),
        ("permite", "impede"),
        ("permitir", "impedir"),
        ("liga", "desliga"),
        ("ligado", "desligado"),
        ("maior", "menor"),
        ("superior", "inferior"),
        ("aceita", "rejeita"),
        ("aceitar", "rejeitar")
    }

    def extrair_palavras(texto):
        return {
            palavra
            for palavra in re.findall(r"\w+", texto)
            if len(palavra) > 2
            and palavra not in palavras_ignoradas
            and palavra not in negacoes
        }

    palavras_novas = extrair_palavras(conteudo_novo)
    negacao_nova = bool(
        set(re.findall(r"\w+", conteudo_novo)) & negacoes
    )

    contradicoes = []

    for item in carregar_conhecimentos():
        if not isinstance(item, dict):
            continue

        titulo_existente = normalizar(item.get("titulo", ""))

        if titulo_existente == titulo_normalizado:
            continue

        conteudo_existente = normalizar(
            str(item.get("conteudo", ""))
        )
        palavras_existentes = extrair_palavras(conteudo_existente)

        intersecao = palavras_novas & palavras_existentes

        if len(intersecao) < 2:
            continue

        palavras_texto_existente = set(
            re.findall(r"\w+", conteudo_existente)
        )
        negacao_existente = bool(
            palavras_texto_existente & negacoes
        )

        motivo = None

        if negacao_nova != negacao_existente:
            motivo = "Possível contradição por negação"
        else:
            for positivo, negativo in opostos:
                if (
                    (positivo in palavras_novas and negativo in palavras_existentes)
                    or
                    (negativo in palavras_novas and positivo in palavras_existentes)
                ):
                    motivo = "Possível contradição por termos opostos"
                    break

        if motivo:
            contradicoes.append({
                "titulo": item.get("titulo", ""),
                "conteudo": item.get("conteudo", ""),
                "categoria": item.get("categoria", "geral"),
                "motivo": motivo
            })

    return contradicoes


def marcar_conhecimento_para_revisao(titulo):
    titulo = str(titulo or '').strip()

    if not titulo:
        return "Informe o título do conhecimento."

    conhecimentos = carregar_conhecimentos()
    encontrados = [
        item for item in conhecimentos
        if isinstance(item, dict)
        and str(item.get("titulo") or "").strip()
        and normalizar(str(item.get("titulo") or "")) == normalizar(titulo)
    ]

    if not encontrados:
        return "Conhecimento não encontrado."
    if len(encontrados) > 1:
        return "Existem títulos duplicados. Operação cancelada."

    item = encontrados[0]
    if item.get("status_revisao") == "pendente":
        return "Esse conhecimento já está aguardando revisão."

    item["status_revisao"] = "pendente"
    salvar_conhecimentos(conhecimentos)

    return "Conhecimento marcado para revisão."


def registrar_revisao_conhecimento(titulo):
    titulo = str(titulo or '').strip()

    if not titulo:
        return "Informe o título do conhecimento."

    conhecimentos = carregar_conhecimentos()
    encontrados = [
        item for item in conhecimentos
        if isinstance(item, dict)
        and str(item.get("titulo") or "").strip()
        and normalizar(str(item.get("titulo") or "")) == normalizar(titulo)
    ]

    if not encontrados:
        return "Conhecimento não encontrado."
    if len(encontrados) > 1:
        return "Existem títulos duplicados. Operação cancelada."

    item = encontrados[0]
    agora = datetime.now().astimezone().isoformat(timespec="seconds")
    item["status_revisao"] = "atual"
    item["revisado_em"] = agora

    salvar_conhecimentos(conhecimentos)

    return "Revisão registrada com sucesso!"

def listar_conhecimentos_pendentes():
    conhecimentos = carregar_conhecimentos()

    pendentes = [
        item for item in conhecimentos
        if isinstance(item, dict)
        and str(item.get("titulo") or "").strip()
        and item.get("status_revisao", "pendente") != "atual"
    ]

    if not pendentes:
        return "Não existem conhecimentos aguardando revisão."

    resultado = ["CONHECIMENTOS AGUARDANDO REVISÃO:"]

    for numero, item in enumerate(pendentes, start=1):
        resultado.append(
            f"\\n{numero}. {item.get('titulo', 'Sem título')}"
            f"\\nCategoria: {item.get('categoria', 'geral')}"
            f"\\nConteúdo: {item.get('conteudo', '')}"
            f"\\nÚltima revisão: {item.get('revisado_em', 'Não registrada')}"
        )

    return "\\n".join(resultado)


def listar_conhecimentos_desatualizados(dias=90):
    if not isinstance(dias, int) or isinstance(dias, bool) or dias < 0:
        return "O limite de dias deve ser um número inteiro maior ou igual a zero."

    conhecimentos = carregar_conhecimentos()
    agora = datetime.now().astimezone()
    resultado = []

    for item in conhecimentos:
        if not isinstance(item, dict):
            continue
        if not str(item.get("titulo") or "").strip():
            continue

        data_texto = item.get("revisado_em") or item.get("criado_em")

        if not data_texto:
            resultado.append((item, "Sem data registrada"))
            continue

        try:
            data = datetime.fromisoformat(str(data_texto))

            if data.tzinfo is None:
                data = data.astimezone()

            idade = (agora - data).days

            if idade >= dias:
                resultado.append((item, f"Sem revisão há {idade} dias"))

        except (ValueError, TypeError, OverflowError):
            resultado.append((item, "Data inválida"))

    if not resultado:
        return f"Nenhum conhecimento com mais de {dias} dias sem revisão."

    saida = [
        f"CONHECIMENTOS QUE PRECISAM DE ATENÇÃO (LIMITE: {dias} DIAS):"
    ]

    for numero, (item, motivo) in enumerate(resultado, start=1):
        saida.append(
            f"\\n{numero}. {item.get('titulo', 'Sem título')}"
            f"\\nMotivo: {motivo}"
            f"\\nCategoria: {item.get('categoria', 'geral')}"
        )

    return "\\n".join(saida)

def consultar_conhecimento_detalhado(titulo, dias=90):
    titulo = str(titulo or "").strip()

    if not isinstance(dias, int) or isinstance(dias, bool) or dias < 0:
        return "O limite de dias deve ser um número inteiro maior ou igual a zero."

    if not titulo:
        return "Informe o título do conhecimento."

    conhecimentos = carregar_conhecimentos()

    encontrados = [
        item for item in conhecimentos
        if isinstance(item, dict)
        and str(item.get("titulo") or "").strip()
        and normalizar(str(item.get("titulo") or "")) == normalizar(titulo)
    ]

    if not encontrados:
        return "Conhecimento não encontrado."

    if len(encontrados) > 1:
        return "Existem títulos duplicados. Consulta cancelada."

    item = encontrados[0]
    data_texto = item.get("revisado_em") or item.get("criado_em")
    agora = datetime.now().astimezone()

    if not data_texto:
        situacao = "Sem data registrada"
        idade_texto = "Não disponível"
    else:
        try:
            data = datetime.fromisoformat(str(data_texto))

            if data.tzinfo is None:
                data = data.astimezone()

            idade = (agora - data).days
            idade_texto = f"{idade} dias"

            if item.get("status_revisao", "pendente") != "atual":
                situacao = "Pendente de revisão"
            elif idade >= dias:
                situacao = "Desatualizado"
            else:
                situacao = "Atual"

        except (ValueError, TypeError, OverflowError):
            situacao = "Data inválida"
            idade_texto = "Não disponível"

    return (
        "DETALHES DO CONHECIMENTO"
        f"\nTítulo: {item.get('titulo', 'Sem título')}"
        f"\nCategoria: {item.get('categoria', 'geral')}"
        f"\nConteúdo: {item.get('conteudo', '')}"
        f"\nCriado em: {item.get('criado_em', 'Não registrado')}"
        f"\nÚltima revisão: {item.get('revisado_em', 'Não registrada')}"
        f"\nTempo desde a revisão: {idade_texto}"
        f"\nSituação: {situacao}"
    )


def carregar_historico_conhecimento():
    try:
        with open(
            ARQUIVO_HISTORICO_CONHECIMENTO,
            "r",
            encoding="utf-8"
        ) as arquivo:
            dados = json.load(arquivo)

        if not isinstance(dados, list):
            raise ValueError("Formato inválido no histórico.")

        return [
            item for item in dados
            if isinstance(item, dict)
            and str(item.get("titulo") or "").strip()
        ]

    except FileNotFoundError:
        return []
    except (json.JSONDecodeError, ValueError) as erro:
        print(f"ERRO AO CARREGAR HISTÓRICO DE CONHECIMENTO: {erro}")
        return []

def salvar_historico_conhecimento(historico):
    if not isinstance(historico, list):
        raise ValueError("O histórico precisa ser uma lista.")

    for numero, item in enumerate(historico, start=1):
        if not isinstance(item, dict):
            raise ValueError(
                f"Registro de histórico {numero} inválido: esperado um dicionário."
            )

        if not str(item.get("titulo") or "").strip():
            raise ValueError(
                f"Registro de histórico {numero} inválido: título obrigatório."
            )

    validar_arquivo_antes_de_salvar(
        ARQUIVO_HISTORICO_CONHECIMENTO,
        "histórico de conhecimento"
    )

    criar_backup(ARQUIVO_HISTORICO_CONHECIMENTO)

    arquivo_temporario = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=PASTA_PROJETO,
            suffix=".tmp",
            delete=False
        ) as temporario:
            arquivo_temporario = temporario.name
            json.dump(
                historico,
                temporario,
                ensure_ascii=False,
                indent=2
            )
            temporario.flush()
            os.fsync(temporario.fileno())

        with open(arquivo_temporario, "r", encoding="utf-8") as temporario:
            json.load(temporario)

        os.replace(arquivo_temporario, ARQUIVO_HISTORICO_CONHECIMENTO)
        arquivo_temporario = None

    finally:
        if arquivo_temporario and os.path.exists(arquivo_temporario):
            os.remove(arquivo_temporario)


def registrar_historico_conhecimento(
    titulo,
    conteudo_anterior,
    conteudo_novo,
    categoria_anterior,
    categoria_nova
):
    titulo = str(titulo or "").strip()

    if not titulo:
        return "Informe o título do conhecimento."

    historico = carregar_historico_conhecimento()

    registro = {
        "titulo": titulo,
        "conteudo_anterior": str(conteudo_anterior or ""),
        "conteudo_novo": str(conteudo_novo or ""),
        "categoria_anterior": str(categoria_anterior or "geral"),
        "categoria_nova": str(categoria_nova or "geral"),
        "alterado_em": datetime.now().astimezone().isoformat()
    }

    historico.append(registro)
    salvar_historico_conhecimento(historico)

    return "Histórico registrado com sucesso!"

def consultar_historico_conhecimento(titulo):
    titulo = str(titulo or "").strip()

    if not titulo:
        return "Informe o título do conhecimento."

    historico = carregar_historico_conhecimento()

    encontrados = [
        item for item in historico
        if isinstance(item, dict)
        and str(item.get("titulo") or "").strip()
        and normalizar(str(item.get("titulo") or "")) == normalizar(titulo)
    ]

    if not encontrados:
        return "Não existem alterações registradas para esse conhecimento."

    resultado = ["HISTÓRICO DE ALTERAÇÕES"]

    for numero, item in enumerate(encontrados, start=1):
        resultado.append(
            f"\nAlteração {numero}"
            f"\nData: {item.get('alterado_em', 'Não registrada')}"
            f"\nConteúdo anterior: {item.get('conteudo_anterior', '')}"
            f"\nConteúdo novo: {item.get('conteudo_novo', '')}"
            f"\nCategoria anterior: {item.get('categoria_anterior', 'geral')}"
            f"\nCategoria nova: {item.get('categoria_nova', 'geral')}"
        )

    return "\n".join(resultado)

def obter_versao_conhecimento(titulo, versao):
    titulo = str(titulo or "").strip()

    if not titulo:
        return "Informe o título do conhecimento."

    if not isinstance(versao, int) or isinstance(versao, bool) or versao < 1:
        return "Número de versão inválido."

    historico = carregar_historico_conhecimento()

    encontrados = [
        item for item in historico
        if isinstance(item, dict)
        and str(item.get("titulo") or "").strip()
        and normalizar(str(item.get("titulo") or "")) == normalizar(titulo)
    ]

    if not encontrados:
        return "Não existe histórico para esse conhecimento."

    primeira = encontrados[0]

    versoes = [{
        "conteudo": str(primeira.get("conteudo_anterior") or ""),
        "categoria": str(primeira.get("categoria_anterior") or "geral")
    }]

    for item in encontrados:
        versoes.append({
            "conteudo": str(item.get("conteudo_novo") or ""),
            "categoria": str(item.get("categoria_nova") or "geral")
        })

    if versao > len(versoes):
        return (
            f"Versão inexistente. "
            f"Versões disponíveis: 1 até {len(versoes)}."
        )

    return {
        "titulo": titulo,
        "versao": versao,
        "conteudo": versoes[versao - 1]["conteudo"],
        "categoria": versoes[versao - 1]["categoria"]
    }
