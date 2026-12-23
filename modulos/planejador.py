import os
import uuid
from datetime import datetime

from modulos.memoria import (
    PASTA_PROJETO,
    carregar_json,
    salvar_json
)

ARQUIVO_PLANOS = os.path.join(
    PASTA_PROJETO,
    "memoria",
    "planos.json"
)

STATUS_PLANO = {"em_andamento", "concluido"}
STATUS_ETAPA = {"pendente", "em_andamento", "concluida"}
PRIORIDADES_ETAPA = {"baixa", "normal", "alta", "critica"}


def validar_planos(planos):
    if not isinstance(planos, list):
        raise ValueError("A memória de planos precisa ser uma lista.")

    ids_planos = set()

    for plano in planos:
        if not isinstance(plano, dict):
            raise ValueError("Existe um plano com estrutura inválida.")

        campos = (
            "id", "objetivo", "status",
            "criado_em", "atualizado_em", "etapas"
        )

        if any(campo not in plano for campo in campos):
            raise ValueError("Um plano possui campos obrigatórios ausentes.")

        if not isinstance(plano["id"], str) or not plano["id"].strip():
            raise ValueError("ID de plano inválido.")

        if plano["id"] in ids_planos:
            raise ValueError("Existem IDs de planos duplicados.")

        ids_planos.add(plano["id"])

        if not isinstance(plano["objetivo"], str) or not plano["objetivo"].strip():
            raise ValueError("Objetivo de plano inválido.")

        if not isinstance(plano["status"], str) or plano["status"] not in STATUS_PLANO:
            raise ValueError("Status de plano inválido.")

        for campo in ("criado_em", "atualizado_em"):
            if not isinstance(plano[campo], str) or not plano[campo].strip():
                raise ValueError(f"Data inválida: {campo}.")

        etapas = plano["etapas"]

        if not isinstance(etapas, list) or not etapas:
            raise ValueError("Um plano precisa ter pelo menos uma etapa.")

        ids_etapas = set()

        for etapa in etapas:
            if not isinstance(etapa, dict):
                raise ValueError("Existe uma etapa com estrutura inválida.")

            campos_etapa = ("id", "descricao", "status", "concluida_em")

            if any(campo not in etapa for campo in campos_etapa):
                raise ValueError("Uma etapa possui campos obrigatórios ausentes.")

            id_etapa = etapa["id"]

            if not isinstance(id_etapa, int) or isinstance(id_etapa, bool) or id_etapa < 1:
                raise ValueError("ID de etapa inválido.")

            if id_etapa in ids_etapas:
                raise ValueError("Existem IDs de etapas duplicados.")

            ids_etapas.add(id_etapa)

            if not isinstance(etapa["descricao"], str) or not etapa["descricao"].strip():
                raise ValueError("Descrição de etapa inválida.")

            prioridade = etapa.get("prioridade", "normal")
            if not isinstance(prioridade, str) or prioridade not in PRIORIDADES_ETAPA:
                raise ValueError("Prioridade de etapa inválida.")

            prazo = etapa.get("prazo")
            if prazo is not None:
                if not isinstance(prazo, str):
                    raise ValueError("Prazo de etapa inválido.")
                try:
                    datetime.strptime(prazo, "%Y-%m-%d")
                except ValueError:
                    raise ValueError("Prazo inválido. Use o formato AAAA-MM-DD.")

            if not isinstance(etapa["status"], str) or etapa["status"] not in STATUS_ETAPA:
                raise ValueError("Status de etapa inválido.")

            concluida_em = etapa["concluida_em"]

            if etapa["status"] == "concluida":
                if not isinstance(concluida_em, str) or not concluida_em.strip():
                    raise ValueError("Etapa concluída precisa ter data de conclusão.")
            elif concluida_em is not None:
                raise ValueError("Etapa não concluída não pode ter data de conclusão.")

        etapas_por_id = {etapa["id"]: etapa for etapa in etapas}
        grafo = {}

        for etapa in etapas:
            dependencias = etapa.get("depende_de", [])

            if not isinstance(dependencias, list):
                raise ValueError("Dependências precisam ser uma lista.")

            if len(dependencias) != len(set(
                item for item in dependencias
                if isinstance(item, int) and not isinstance(item, bool)
            )):
                raise ValueError("Existem dependências duplicadas.")

            for dependencia in dependencias:
                if (
                    not isinstance(dependencia, int)
                    or isinstance(dependencia, bool)
                    or dependencia < 1
                ):
                    raise ValueError("ID de dependência inválido.")

                if dependencia == etapa["id"]:
                    raise ValueError("Uma etapa não pode depender de si mesma.")

                if dependencia not in ids_etapas:
                    raise ValueError("Dependência aponta para etapa inexistente.")

                if (
                    etapa["status"] != "pendente"
                    and etapas_por_id[dependencia]["status"] != "concluida"
                ):
                    raise ValueError(
                        "Etapa em andamento ou concluída possui dependência pendente."
                    )

            grafo[etapa["id"]] = dependencias

        visitando = set()
        visitados = set()

        def verificar_ciclo(id_etapa):
            if id_etapa in visitando:
                raise ValueError("Dependências circulares detectadas.")

            if id_etapa in visitados:
                return

            visitando.add(id_etapa)

            for dependencia in grafo[id_etapa]:
                verificar_ciclo(dependencia)

            visitando.remove(id_etapa)
            visitados.add(id_etapa)

        for id_etapa in grafo:
            verificar_ciclo(id_etapa)

        todas_concluidas = all(
            etapa["status"] == "concluida"
            for etapa in etapas
        )

        status_esperado = "concluido" if todas_concluidas else "em_andamento"

        if plano["status"] != status_esperado:
            raise ValueError("Status do plano incompatível com suas etapas.")

        if "progresso" in plano:
            progresso = plano["progresso"]

            if (
                not isinstance(progresso, int)
                or isinstance(progresso, bool)
                or not 0 <= progresso <= 100
            ):
                raise ValueError("Percentual de progresso inválido.")

            progresso_esperado = round(
                sum(
                    1 for etapa in etapas
                    if etapa["status"] == "concluida"
                ) / len(etapas) * 100
            )

            if progresso != progresso_esperado:
                raise ValueError(
                    "Percentual de progresso incompatível com as etapas."
                )

    return True

def carregar_planos():
    planos = carregar_json(ARQUIVO_PLANOS, [])
    validar_planos(planos)
    return planos


def salvar_planos(planos):
    validar_planos(planos)
    salvar_json(ARQUIVO_PLANOS, planos)



def calcular_progresso(plano):
    if not isinstance(plano, dict):
        raise ValueError("Plano inválido.")

    etapas = plano.get("etapas")

    if not isinstance(etapas, list) or not etapas:
        raise ValueError("Plano precisa possuir etapas.")

    concluidas = sum(
        1 for etapa in etapas
        if etapa.get("status") == "concluida"
    )

    return round((concluidas / len(etapas)) * 100)

def criar_plano(objetivo, etapas):
    if not isinstance(objetivo, str):
        raise ValueError("O objetivo precisa ser um texto.")

    objetivo = objetivo.strip()

    if not objetivo:
        raise ValueError("O objetivo não pode estar vazio.")

    if not isinstance(etapas, list) or not 1 <= len(etapas) <= 30:
        raise ValueError("O plano precisa ter entre 1 e 30 etapas.")

    etapas_formatadas = []

    for numero, descricao in enumerate(etapas, start=1):
        if not isinstance(descricao, str) or not descricao.strip():
            raise ValueError("Todas as etapas precisam ter uma descrição.")

        etapas_formatadas.append({
            "id": numero,
            "descricao": descricao.strip(),
            "status": "pendente",
            "concluida_em": None,
            "prazo": None,
            "prioridade": "normal",
            "depende_de": []
        })

    agora = datetime.now().isoformat(timespec="seconds")
    planos = carregar_planos()

    plano = {
        "id": uuid.uuid4().hex[:8],
        "objetivo": objetivo,
        "status": "em_andamento",
        "progresso": 0,
        "criado_em": agora,
        "atualizado_em": agora,
        "etapas": etapas_formatadas
    }

    while any(item["id"] == plano["id"] for item in planos):
        plano["id"] = uuid.uuid4().hex[:8]

    planos.append(plano)
    salvar_planos(planos)

    return plano


def listar_planos():
    return carregar_planos()


def obter_plano(id_plano):
    if not isinstance(id_plano, str):
        raise ValueError("ID de plano inválido.")

    for plano in carregar_planos():
        if plano["id"] == id_plano:
            return plano

    return None


def atualizar_etapa(id_plano, id_etapa, novo_status):
    if not isinstance(id_plano, str) or not id_plano.strip():
        raise ValueError("ID de plano inválido.")

    if not isinstance(id_etapa, int) or isinstance(id_etapa, bool):
        raise ValueError("ID de etapa precisa ser um número inteiro.")

    if not isinstance(novo_status, str) or novo_status not in STATUS_ETAPA:
        raise ValueError("Status de etapa inválido.")

    planos = carregar_planos()

    for plano in planos:
        if plano["id"] != id_plano:
            continue

        for etapa in plano["etapas"]:
            if etapa["id"] != id_etapa:
                continue

            dependencias = etapa.get("depende_de", [])
            etapas_por_id = {
                item["id"]: item for item in plano["etapas"]
            }

            if novo_status != "pendente":
                for dependencia in dependencias:
                    if etapas_por_id[dependencia]["status"] != "concluida":
                        raise ValueError(
                            "Não é possível iniciar ou concluir esta etapa: "
                            "existem dependências pendentes."
                        )

            etapa["status"] = novo_status
            etapa["concluida_em"] = (
                datetime.now().isoformat(timespec="seconds")
                if novo_status == "concluida"
                else None
            )

            plano["status"] = (
                "concluido"
                if all(e["status"] == "concluida" for e in plano["etapas"])
                else "em_andamento"
            )

            plano["progresso"] = calcular_progresso(plano)

            plano["atualizado_em"] = datetime.now().isoformat(
                timespec="seconds"
            )

            salvar_planos(planos)
            return plano

        raise ValueError("Etapa não encontrada.")

    raise ValueError("Plano não encontrado.")


def reabrir_etapa(id_plano, id_etapa):
    if not isinstance(id_plano, str) or not id_plano.strip():
        raise ValueError("ID de plano inválido.")

    if not isinstance(id_etapa, int) or isinstance(id_etapa, bool):
        raise ValueError("ID de etapa precisa ser um número inteiro.")

    planos = carregar_planos()

    for plano in planos:
        if plano["id"] != id_plano:
            continue

        etapas = plano["etapas"]

        etapa_alvo = next(
            (etapa for etapa in etapas if etapa["id"] == id_etapa),
            None
        )

        if etapa_alvo is None:
            raise ValueError("Etapa não encontrada.")

        if etapa_alvo["status"] != "concluida":
            raise ValueError("Somente etapas concluídas podem ser reabertas.")

        for etapa in etapas:
            if (
                id_etapa in etapa.get("depende_de", [])
                and etapa["status"] == "concluida"
            ):
                raise ValueError(
                    "Não é possível reabrir esta etapa: "
                    "existe uma etapa concluída que depende dela."
                )

        etapa_alvo["status"] = "pendente"
        etapa_alvo["concluida_em"] = None

        plano["status"] = "em_andamento"
        plano["progresso"] = calcular_progresso(plano)
        plano["atualizado_em"] = datetime.now().isoformat(
            timespec="seconds"
        )

        salvar_planos(planos)
        return plano

    raise ValueError("Plano não encontrado.")


def definir_dependencias(id_plano, id_etapa, dependencias):
    if not isinstance(id_plano, str) or not id_plano.strip():
        raise ValueError("ID de plano inválido.")

    if not isinstance(id_etapa, int) or isinstance(id_etapa, bool):
        raise ValueError("ID de etapa inválido.")

    if not isinstance(dependencias, list):
        raise ValueError("Dependências precisam ser fornecidas em uma lista.")

    planos = carregar_planos()

    for plano in planos:
        if plano["id"] != id_plano:
            continue

        for etapa in plano["etapas"]:
            if etapa["id"] != id_etapa:
                continue

            etapa["depende_de"] = list(dependencias)

            plano["atualizado_em"] = datetime.now().isoformat(
                timespec="seconds"
            )

            salvar_planos(planos)
            return plano

        raise ValueError("Etapa não encontrada.")

    raise ValueError("Plano não encontrado.")

def definir_prioridade(id_plano, id_etapa, prioridade):
    if not isinstance(id_plano, str) or not id_plano.strip():
        raise ValueError("ID de plano inválido.")
    if not isinstance(id_etapa, int) or isinstance(id_etapa, bool):
        raise ValueError("ID de etapa inválido.")
    if not isinstance(prioridade, str) or prioridade not in PRIORIDADES_ETAPA:
        raise ValueError("Prioridade inválida. Use: baixa, normal, alta ou critica.")
    planos = carregar_planos()
    for plano in planos:
        if plano["id"] != id_plano:
            continue
        for etapa in plano["etapas"]:
            if etapa["id"] != id_etapa:
                continue
            etapa["prioridade"] = prioridade
            plano["atualizado_em"] = datetime.now().isoformat(timespec="seconds")
            salvar_planos(planos)
            return plano
        raise ValueError("Etapa não encontrada.")
    raise ValueError("Plano não encontrado.")


def definir_prazo(id_plano, id_etapa, prazo):
    if not isinstance(id_plano, str) or not id_plano.strip():
        raise ValueError("ID de plano inválido.")

    if not isinstance(id_etapa, int) or isinstance(id_etapa, bool):
        raise ValueError("ID de etapa inválido.")

    if prazo is not None:
        if not isinstance(prazo, str):
            raise ValueError("Prazo inválido. Use o formato AAAA-MM-DD.")
        try:
            data = datetime.strptime(prazo, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Prazo inválido. Use o formato AAAA-MM-DD.")
        if data.strftime("%Y-%m-%d") != prazo:
            raise ValueError("Prazo inválido. Use o formato AAAA-MM-DD.")

    planos = carregar_planos()

    for plano in planos:
        if plano["id"] != id_plano:
            continue

        for etapa in plano["etapas"]:
            if etapa["id"] != id_etapa:
                continue

            etapa["prazo"] = prazo
            plano["atualizado_em"] = datetime.now().isoformat(timespec="seconds")
            salvar_planos(planos)
            return plano

        raise ValueError("Etapa não encontrada.")

    raise ValueError("Plano não encontrado.")
