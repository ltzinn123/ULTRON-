import modulos.processamento as processamento


def test_falha_ao_restaurar_backup_visual(monkeypatch):
    def simular_falha(comando):
        raise RuntimeError("falha simulada")

    monkeypatch.setattr(
        processamento,
        "processar_comando_memoria_visual",
        simular_falha
    )

    resposta = processamento.processar_mensagem(
        cliente=None,
        config={},
        mensagem="restaurar backup visual teste.bak"
    )

    assert resposta == (
        "Não foi possível concluir a restauração visual. "
        "Consulte o terminal para verificar o erro."
    )


def test_falha_ao_processar_comando_memoria_visual(monkeypatch):
    def simular_falha(comando):
        raise RuntimeError("falha simulada")

    monkeypatch.setattr(
        processamento,
        "processar_comando_memoria_visual",
        simular_falha
    )

    monkeypatch.setattr(
        processamento,
        "processar_comando_planejador",
        lambda *args: None
    )

    monkeypatch.setattr(processamento, "consultar_memoria", lambda *args: None)
    monkeypatch.setattr(processamento, "excluir_memoria", lambda *args: None)
    monkeypatch.setattr(processamento, "alterar_memoria", lambda *args: None)
    monkeypatch.setattr(processamento, "salvar_nova_memoria", lambda *args: None)

    resposta = processamento.processar_mensagem(
        cliente=None,
        config={},
        mensagem="listar backups visuais"
    )

    assert resposta == (
        "Não foi possível executar o comando da memória visual. "
        "Consulte o terminal para verificar o erro."
    )


def test_falha_na_consulta_visual_continua_resposta_ia(monkeypatch):
    from types import SimpleNamespace

    chamadas_ia = []

    def simular_falha(comando):
        raise RuntimeError("falha simulada")

    def simular_ia(*args):
        chamadas_ia.append(True)
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="Resposta simulada do ULTRON")
                )
            ]
        )

    monkeypatch.setattr(
        processamento,
        "processar_comando_memoria_visual",
        lambda *args: None
    )
    monkeypatch.setattr(
        processamento,
        "consultar_memoria_visual",
        simular_falha
    )
    monkeypatch.setattr(
        processamento,
        "processar_comando_planejador",
        lambda *args: None
    )

    monkeypatch.setattr(processamento, "consultar_memoria", lambda *args: None)
    monkeypatch.setattr(processamento, "excluir_memoria", lambda *args: None)
    monkeypatch.setattr(processamento, "alterar_memoria", lambda *args: None)
    monkeypatch.setattr(processamento, "salvar_nova_memoria", lambda *args: None)

    monkeypatch.setattr(processamento, "carregar_perfil", lambda: {})
    monkeypatch.setattr(processamento, "carregar_memoria", lambda: [])
    monkeypatch.setattr(processamento, "carregar_resumo", lambda: [])
    monkeypatch.setattr(processamento, "pesquisar_conhecimentos", lambda *args: [])
    monkeypatch.setattr(processamento, "limpar_historico", lambda historico: historico)
    monkeypatch.setattr(
        processamento,
        "adicionar_mensagem",
        lambda historico, papel, conteudo: historico + [
            {"role": papel, "content": conteudo}
        ]
    )
    monkeypatch.setattr(
        processamento,
        "obter_mensagens_recentes",
        lambda historico: historico
    )
    monkeypatch.setattr(processamento, "salvar_memoria", lambda historico: None)
    monkeypatch.setattr(processamento, "gerar_resposta", simular_ia)

    config = {
        "assistente": {"nome": "ULTRON"},
        "ia": {
            "modelo": "openrouter/free",
            "temperatura": 0.7,
            "max_tokens": 2000
        }
    }

    resposta = processamento.processar_mensagem(
        cliente=None,
        config=config,
        mensagem="Olá"
    )

    assert resposta == "Resposta simulada do ULTRON"
    assert chamadas_ia == [True]
