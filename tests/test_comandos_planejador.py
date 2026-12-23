import pytest
import modulos.planejador as planejador
import modulos.memoria as memoria
from modulos.processamento import processar_comando_planejador


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    arquivo = tmp_path / "planos.json"
    monkeypatch.setattr(planejador, "ARQUIVO_PLANOS", str(arquivo))
    monkeypatch.setattr(memoria, "criar_backup", lambda caminho: None)
    return arquivo


def test_comando_define_dependencias(ambiente):
    plano = planejador.criar_plano(
        "Teste do comando integrado",
        ["Inicio", "Etapa dependente"]
    )
    comando = f"definir dependencias {plano['id']} | 2 | 1"

    resposta = processar_comando_planejador(comando, comando)
    salvo = planejador.obter_plano(plano["id"])

    assert "Dependencias da etapa 2 atualizadas" in resposta
    assert salvo["etapas"][1]["depende_de"] == [1]


def test_comando_rejeita_id_nao_inteiro():
    comando = "definir dependencias teste | abc | 1"
    resposta = processar_comando_planejador(comando, comando)

    assert resposta == "Os IDs das etapas precisam ser numeros inteiros."


def test_comando_rejeita_formato_incompleto():
    comando = "definir dependencias teste | 2"
    resposta = processar_comando_planejador(comando, comando)

    assert resposta.startswith("Formato: definir dependencias")


def test_comando_define_prioridade(ambiente):
    plano = planejador.criar_plano(
        "Teste de prioridade integrada",
        ["Inicio", "Etapa prioritária"]
    )

    comando = f"definir prioridade {plano['id']} | 2 | alta"
    resposta = processar_comando_planejador(comando, comando)
    salvo = planejador.obter_plano(plano["id"])

    assert "Prioridade da etapa 2 atualizada para alta" in resposta
    assert salvo["etapas"][1]["prioridade"] == "alta"


def test_comando_rejeita_prioridade_invalida(ambiente):
    plano = planejador.criar_plano(
        "Teste de prioridade inválida",
        ["Inicio"]
    )

    comando = f"definir prioridade {plano['id']} | 1 | urgente"
    resposta = processar_comando_planejador(comando, comando)

    assert "Prioridade inválida" in resposta


def test_comando_rejeita_id_etapa_nao_inteiro():
    comando = "definir prioridade teste | abc | alta"
    resposta = processar_comando_planejador(comando, comando)

    assert resposta == "O ID da etapa precisa ser um numero inteiro."


def test_comando_rejeita_formato_prioridade_incompleto():
    comando = "definir prioridade teste | 2"
    resposta = processar_comando_planejador(comando, comando)

    assert resposta.startswith("Formato: definir prioridade")


def test_comando_reabre_etapa_concluida(ambiente):
    plano = planejador.criar_plano(
        "Teste de reabertura integrada",
        ["Etapa inicial"]
    )

    planejador.atualizar_etapa(plano["id"], 1, "concluida")

    comando = f"reabrir etapa {plano['id']} | 1"
    resposta = processar_comando_planejador(comando, comando)

    salvo = planejador.obter_plano(plano["id"])

    assert "reaberta com sucesso" in resposta
    assert salvo["etapas"][0]["status"] == "pendente"
    assert salvo["etapas"][0]["concluida_em"] is None


def test_comando_bloqueia_reabertura_com_dependente_concluida(ambiente):
    plano = planejador.criar_plano(
        "Teste de dependência na reabertura",
        ["Etapa inicial", "Etapa dependente"]
    )

    planejador.definir_dependencias(plano["id"], 2, [1])
    planejador.atualizar_etapa(plano["id"], 1, "concluida")
    planejador.atualizar_etapa(plano["id"], 2, "concluida")

    comando = f"reabrir etapa {plano['id']} | 1"
    resposta = processar_comando_planejador(comando, comando)

    assert "existe uma etapa concluída que depende dela" in resposta


def test_comando_rejeita_reabertura_com_formato_incompleto():
    comando = "reabrir etapa teste"
    resposta = processar_comando_planejador(comando, comando)

    assert resposta == "Formato: reabrir etapa ID_PLANO | ID_ETAPA"
