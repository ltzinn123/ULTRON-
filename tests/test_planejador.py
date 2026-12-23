import pytest

from modulos.planejador import validar_planos


def criar_plano(etapas=None, status="em_andamento"):
    if etapas is None:
        etapas = [
            {
                "id": 1,
                "descricao": "Primeira etapa",
                "status": "pendente",
                "concluida_em": None,
                "prioridade": "normal",
                "depende_de": []
            }
        ]

    return [{
        "id": "teste1234",
        "objetivo": "Plano de teste",
        "status": status,
        "criado_em": "2026-11-11T10:00:00",
        "atualizado_em": "2026-11-11T10:00:00",
        "etapas": etapas
    }]


def test_plano_valido():
    assert validar_planos(criar_plano()) is True


def test_lista_vazia():
    assert validar_planos([]) is True


def test_prioridade_invalida():
    planos = criar_plano()
    planos[0]["etapas"][0]["prioridade"] = "urgente"

    with pytest.raises(ValueError):
        validar_planos(planos)


def test_dependencia_inexistente():
    planos = criar_plano()
    planos[0]["etapas"][0]["depende_de"] = [99]

    with pytest.raises(ValueError):
        validar_planos(planos)


def test_dependencias_circulares():
    etapas = [
        {
            "id": 1,
            "descricao": "Etapa um",
            "status": "pendente",
            "concluida_em": None,
            "depende_de": [2]
        },
        {
            "id": 2,
            "descricao": "Etapa dois",
            "status": "pendente",
            "concluida_em": None,
            "depende_de": [1]
        }
    ]

    with pytest.raises(ValueError, match="circulares"):
        validar_planos(criar_plano(etapas))


def test_bloqueia_etapa_com_dependencia_pendente():
    etapas = [
        {
            "id": 1,
            "descricao": "Etapa um",
            "status": "pendente",
            "concluida_em": None
        },
        {
            "id": 2,
            "descricao": "Etapa dois",
            "status": "em_andamento",
            "concluida_em": None,
            "depende_de": [1]
        }
    ]

    with pytest.raises(ValueError, match="dependência pendente"):
        validar_planos(criar_plano(etapas))


def test_status_incompativel():
    planos = criar_plano(status="concluido")

    with pytest.raises(ValueError, match="Status do plano"):
        validar_planos(planos)


def test_prazo_valido():
    planos = criar_plano()
    planos[0]["etapas"][0]["prazo"] = "2026-12-15"
    assert validar_planos(planos) is True


def test_prazo_invalido():
    planos = criar_plano()
    planos[0]["etapas"][0]["prazo"] = "2026-02-30"
    with pytest.raises(ValueError, match="Prazo inválido"):
        validar_planos(planos)


def test_validar_progresso_correto():
    planos = criar_plano()
    planos[0]["progresso"] = 0

    assert validar_planos(planos) is True


def test_rejeitar_progresso_incompativel():
    planos = criar_plano()
    planos[0]["progresso"] = 50

    with pytest.raises(ValueError, match="incompatível com as etapas"):
        validar_planos(planos)


def test_rejeitar_progresso_acima_de_cem():
    planos = criar_plano()
    planos[0]["progresso"] = 101

    with pytest.raises(ValueError, match="Percentual de progresso inválido"):
        validar_planos(planos)


def test_aceitar_plano_antigo_sem_progresso():
    planos = criar_plano()

    assert "progresso" not in planos[0]
    assert validar_planos(planos) is True
