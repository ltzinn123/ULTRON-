import pytest
import modulos.planejador as planejador
import modulos.memoria as memoria


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    arquivo = tmp_path / "planos.json"
    monkeypatch.setattr(planejador, "ARQUIVO_PLANOS", str(arquivo))
    monkeypatch.setattr(memoria, "criar_backup", lambda caminho: None)
    return arquivo


def test_criar_plano_persiste(ambiente):
    plano = planejador.criar_plano(
        "Plano isolado",
        ["Primeira etapa", "Segunda etapa"]
    )

    assert ambiente.exists()
    assert planejador.obter_plano(plano["id"]) is not None
    assert len(plano["etapas"]) == 2


def test_atualizar_etapa(ambiente):
    plano = planejador.criar_plano(
        "Plano de atualizacao",
        ["Etapa um"]
    )

    resultado = planejador.atualizar_etapa(
        plano["id"], 1, "em_andamento"
    )

    assert resultado["etapas"][0]["status"] == "em_andamento"


def test_definir_dependencias(ambiente):
    plano = planejador.criar_plano(
        "Plano de dependencias",
        ["Inicio", "Segunda etapa"]
    )

    resultado = planejador.definir_dependencias(
        plano["id"], 2, [1]
    )

    assert resultado["etapas"][1]["depende_de"] == [1]


def test_bloqueia_conclusao_com_dependencia_pendente(ambiente):
    plano = planejador.criar_plano(
        "Plano bloqueado",
        ["Inicio", "Etapa dependente"]
    )

    planejador.definir_dependencias(plano["id"], 2, [1])

    with pytest.raises(ValueError, match="pendentes"):
        planejador.atualizar_etapa(
            plano["id"], 2, "concluida"
        )


def test_definir_prazo(ambiente):
    plano = planejador.criar_plano("Plano com prazo", ["Etapa um"])
    resultado = planejador.definir_prazo(plano["id"], 1, "2026-12-15")
    assert resultado["etapas"][0]["prazo"] == "2026-12-15"
    assert planejador.obter_plano(plano["id"])["etapas"][0]["prazo"] == "2026-12-15"


def test_alterar_e_remover_prazo(ambiente):
    plano = planejador.criar_plano("Plano com prazo", ["Etapa um"])
    planejador.definir_prazo(plano["id"], 1, "2026-12-15")
    planejador.definir_prazo(plano["id"], 1, "2026-12-20")
    assert planejador.obter_plano(plano["id"])["etapas"][0]["prazo"] == "2026-12-20"
    planejador.definir_prazo(plano["id"], 1, None)
    assert planejador.obter_plano(plano["id"])["etapas"][0]["prazo"] is None


def test_rejeita_data_invalida(ambiente):
    plano = planejador.criar_plano("Plano com prazo", ["Etapa um"])
    with pytest.raises(ValueError, match="Prazo inválido"):
        planejador.definir_prazo(plano["id"], 1, "2026-02-30")


def test_reabrir_etapa_concluida(ambiente):
    plano = planejador.criar_plano(
        "Plano de reabertura",
        ["Etapa um"]
    )

    planejador.atualizar_etapa(plano["id"], 1, "concluida")
    resultado = planejador.reabrir_etapa(plano["id"], 1)

    assert resultado["etapas"][0]["status"] == "pendente"
    assert resultado["etapas"][0]["concluida_em"] is None
    assert resultado["status"] == "em_andamento"

    recuperado = planejador.obter_plano(plano["id"])
    assert recuperado["etapas"][0]["status"] == "pendente"


def test_bloqueia_reabertura_com_etapa_dependente_concluida(ambiente):
    plano = planejador.criar_plano(
        "Plano com dependencia",
        ["Etapa inicial", "Etapa dependente"]
    )

    planejador.definir_dependencias(plano["id"], 2, [1])
    planejador.atualizar_etapa(plano["id"], 1, "concluida")
    planejador.atualizar_etapa(plano["id"], 2, "concluida")

    with pytest.raises(ValueError, match="depende dela"):
        planejador.reabrir_etapa(plano["id"], 1)


def test_rejeita_reabertura_de_etapa_nao_concluida(ambiente):
    plano = planejador.criar_plano(
        "Plano de etapa pendente",
        ["Etapa um"]
    )

    with pytest.raises(ValueError, match="Somente etapas concluídas"):
        planejador.reabrir_etapa(plano["id"], 1)
