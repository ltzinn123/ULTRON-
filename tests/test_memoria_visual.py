import pytest

import modulos.memoria_visual as visual


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    arquivo = tmp_path / "memoria_visual.json"
    backups = tmp_path / "backups"

    monkeypatch.setattr(visual, "ARQUIVO", arquivo)
    monkeypatch.setattr(visual, "PASTA_BACKUPS", backups)

    monkeypatch.setattr(
        visual,
        "PENDENCIA_EXCLUSAO_VISUAL",
        None
    )
    monkeypatch.setattr(
        visual,
        "PENDENCIA_LIMPEZA_VISUAL",
        None
    )
    monkeypatch.setattr(
        visual,
        "PENDENCIA_RESTAURACAO_VISUAL",
        None
    )

    return arquivo, backups


def test_normalizar_texto():
    assert visual.normalizar("Fotografia da Árvore") == (
        "fotografia da arvore"
    )


def test_validar_lista_vazia():
    assert visual.validar_registros_visuais([]) is None


def test_validar_registros_invalidos():
    with pytest.raises(visual.MemoriaVisualInvalidaError):
        visual.validar_registros_visuais("registro inválido")


def test_validar_elemento_invalido():
    with pytest.raises(visual.MemoriaVisualInvalidaError):
        visual.validar_registros_visuais(["registro inválido"])


def test_carregar_memoria_inexistente(ambiente):
    assert visual.carregar_memoria_visual() == []


def test_salvar_e_carregar_memoria(ambiente):
    registros = [
        {
            "data": "2026-11-12T10:00:00",
            "pergunta": "Analise esta foto",
            "resposta": "A imagem mostra uma árvore."
        }
    ]

    visual.salvar_memoria_visual(registros)

    assert visual.carregar_memoria_visual() == registros


def test_registrar_analise(ambiente):
    resultado = visual.registrar_analise(
        "Analise esta foto",
        "A imagem mostra um cachorro."
    )

    registros = visual.carregar_memoria_visual()

    assert resultado is True
    assert len(registros) == 1
    assert registros[0]["pergunta"] == "Analise esta foto"
    assert registros[0]["resposta"] == "A imagem mostra um cachorro."


def test_consultar_sem_gatilho_visual(ambiente):
    assert visual.consultar_memoria_visual(
        "Qual é a capital do Brasil?"
    ) is None
def test_consultar_memoria_por_nome_de_objeto(ambiente):
    visual.registrar_analise(
        "Detecção de objetos na imagem: teste_visao.jpg",
        "Objetos identificados pelo YOLOv8n: planta (22.9%)"
    )

    resposta = visual.consultar_memoria_visual("planta")

    assert resposta is not None
    assert "teste_visao.jpg" in resposta
    assert "planta (22.9%)" in resposta

def test_carregar_memoria_corrompida(ambiente):
    arquivo, _ = ambiente
    arquivo.write_text("{json inválido", encoding="utf-8")

    with pytest.raises(visual.MemoriaVisualInvalidaError):
        visual.carregar_memoria_visual()


def test_salvar_memoria_com_registros_invalidos(ambiente):
    with pytest.raises(visual.MemoriaVisualInvalidaError):
        visual.salvar_memoria_visual(["registro inválido"])


def test_salvar_cria_backup_da_memoria_anterior(ambiente):
    registros_antigos = [
        {
            "data": "2026-11-12T09:00:00",
            "pergunta": "Foto antiga",
            "resposta": "Uma árvore."
        }
    ]

    registros_novos = [
        {
            "data": "2026-11-12T10:00:00",
            "pergunta": "Foto nova",
            "resposta": "Um cachorro."
        }
    ]

    visual.salvar_memoria_visual(registros_antigos)
    visual.salvar_memoria_visual(registros_novos)

    _, backups = ambiente
    arquivos_backup = list(backups.glob("memoria_visual_*.bak"))

    assert len(arquivos_backup) == 1

    import json

    dados_backup = json.loads(
        arquivos_backup[0].read_text(encoding="utf-8")
    )

    assert dados_backup == registros_antigos
    assert visual.carregar_memoria_visual() == registros_novos


def test_restaurar_memoria_segura(ambiente):
    registros = [
        {
            "data": "2026-11-12T10:00:00",
            "pergunta": "Foto recuperada",
            "resposta": "Uma montanha."
        }
    ]

    visual.restaurar_memoria_visual_segura(registros)

    assert visual.carregar_memoria_visual() == registros


def test_limite_de_100_registros(ambiente):
    for numero in range(105):
        visual.registrar_analise(
            f"Foto {numero}",
            f"Análise {numero}"
        )

    registros = visual.carregar_memoria_visual()

    assert len(registros) == 100
    assert registros[0]["pergunta"] == "Foto 5"
    assert registros[-1]["pergunta"] == "Foto 104"


def criar_registro(numero):
    return {
        "data": f"2026-11-12T10:{numero:02d}:00",
        "pergunta": f"Foto {numero}",
        "resposta": f"Análise da foto {numero}."
    }


def test_listar_imagens_salvas(ambiente):
    registros = [criar_registro(1), criar_registro(2)]
    visual.salvar_memoria_visual(registros)

    resposta = visual.processar_comando_memoria_visual(
        "listar imagens salvas"
    )

    assert "2 registro(s)" in resposta
    assert "Foto 2" in resposta
    assert "Foto 1" in resposta


def test_contar_imagens_salvas(ambiente):
    visual.salvar_memoria_visual([criar_registro(1)])

    resposta = visual.processar_comando_memoria_visual(
        "contar imagens salvas"
    )

    assert resposta == "Tenho 1 análise(s) de imagem salva(s)."


def test_listar_memoria_vazia(ambiente):
    resposta = visual.processar_comando_memoria_visual(
        "listar imagens salvas"
    )

    assert resposta == "A memória visual está vazia."


def test_consultar_imagem_por_numero(ambiente):
    visual.salvar_memoria_visual([
        criar_registro(1),
        criar_registro(2)
    ])

    resposta = visual.processar_comando_memoria_visual(
        "consultar imagem 1"
    )

    assert "Foto 2" in resposta
    assert "Análise da foto 2." in resposta


def test_consultar_imagem_inexistente(ambiente):
    resposta = visual.processar_comando_memoria_visual(
        "consultar imagem 5"
    )

    assert resposta == "Não existe imagem de número 5."


def test_excluir_imagem_exige_confirmacao(ambiente):
    registros = [criar_registro(1), criar_registro(2)]
    visual.salvar_memoria_visual(registros)

    resposta = visual.processar_comando_memoria_visual(
        "excluir imagem 1"
    )

    assert "Para confirmar" in resposta
    assert visual.carregar_memoria_visual() == registros


def test_confirmar_exclusao_de_imagem(ambiente):
    registros = [criar_registro(1), criar_registro(2)]
    visual.salvar_memoria_visual(registros)

    visual.processar_comando_memoria_visual("excluir imagem 1")

    resposta = visual.processar_comando_memoria_visual(
        "confirmar exclusão de imagem"
    )

    assert "excluída" in resposta
    assert visual.carregar_memoria_visual() == [criar_registro(1)]


def test_cancelar_exclusao_de_imagem(ambiente):
    registros = [criar_registro(1)]
    visual.salvar_memoria_visual(registros)

    visual.processar_comando_memoria_visual("excluir imagem 1")

    resposta = visual.processar_comando_memoria_visual(
        "cancelar exclusão visual"
    )

    assert "cancelada" in resposta.lower()
    assert visual.carregar_memoria_visual() == registros


def test_limpeza_exige_confirmacao(ambiente):
    registros = [criar_registro(1), criar_registro(2)]
    visual.salvar_memoria_visual(registros)

    resposta = visual.processar_comando_memoria_visual(
        "limpar memoria visual"
    )

    assert "Para confirmar" in resposta
    assert visual.carregar_memoria_visual() == registros


def test_confirmar_limpeza_visual(ambiente):
    visual.salvar_memoria_visual([
        criar_registro(1),
        criar_registro(2)
    ])

    visual.processar_comando_memoria_visual(
        "limpar memoria visual"
    )

    resposta = visual.processar_comando_memoria_visual(
        "confirmar limpeza visual"
    )

    assert "2 registro(s) removido(s)" in resposta
    assert visual.carregar_memoria_visual() == []


def test_cancelar_limpeza_visual(ambiente):
    registros = [criar_registro(1)]
    visual.salvar_memoria_visual(registros)

    visual.processar_comando_memoria_visual(
        "limpar memoria visual"
    )

    resposta = visual.processar_comando_memoria_visual(
        "cancelar exclusão visual"
    )

    assert "cancelada" in resposta.lower()
    assert visual.carregar_memoria_visual() == registros


def test_listar_backups_visuais(ambiente):
    visual.salvar_memoria_visual([criar_registro(1)])
    visual.salvar_memoria_visual([criar_registro(2)])

    resposta = visual.processar_comando_memoria_visual(
        "listar backups visuais"
    )

    assert "Backups visuais: 1." in resposta
    assert ".bak" in resposta


def test_restaurar_backup_numero_inexistente(ambiente):
    resposta = visual.processar_comando_memoria_visual(
        "restaurar backup visual 1"
    )

    assert resposta == "Não existe backup visual de número 1."


def test_restaurar_backup_exige_confirmacao(ambiente):
    antigo = [criar_registro(1)]
    novo = [criar_registro(2)]

    visual.salvar_memoria_visual(antigo)
    visual.salvar_memoria_visual(novo)

    resposta = visual.processar_comando_memoria_visual(
        "restaurar backup visual 1"
    )

    assert "Você solicitou restaurar" in resposta
    assert visual.carregar_memoria_visual() == novo


def test_confirmar_restauracao_backup(ambiente):
    antigo = [criar_registro(1)]
    novo = [criar_registro(2)]

    visual.salvar_memoria_visual(antigo)
    visual.salvar_memoria_visual(novo)

    visual.processar_comando_memoria_visual(
        "restaurar backup visual 1"
    )

    resposta = visual.processar_comando_memoria_visual(
        "confirmar restauracao visual"
    )

    assert "Backup restaurado com sucesso" in resposta
    assert visual.carregar_memoria_visual() == antigo


def test_cancelar_restauracao_backup(ambiente):
    antigo = [criar_registro(1)]
    novo = [criar_registro(2)]

    visual.salvar_memoria_visual(antigo)
    visual.salvar_memoria_visual(novo)

    visual.processar_comando_memoria_visual(
        "restaurar backup visual 1"
    )

    resposta = visual.processar_comando_memoria_visual(
        "cancelar restauracao visual"
    )

    assert "cancelada" in resposta.lower()
    assert visual.carregar_memoria_visual() == novo


def test_restauracao_bloqueia_backup_alterado(ambiente):
    antigo = [criar_registro(1)]
    novo = [criar_registro(2)]

    visual.salvar_memoria_visual(antigo)
    visual.salvar_memoria_visual(novo)

    visual.processar_comando_memoria_visual(
        "restaurar backup visual 1"
    )

    _, backups = ambiente
    arquivo_backup = next(backups.glob("memoria_visual_*.bak"))
    arquivo_backup.write_text("[]", encoding="utf-8")

    resposta = visual.processar_comando_memoria_visual(
        "confirmar restauracao visual"
    )

    assert "O backup mudou" in resposta
    assert visual.carregar_memoria_visual() == novo


def test_recuperacao_guarda_memoria_corrompida(ambiente):
    arquivo, backups = ambiente
    conteudo_corrompido = "{conteúdo inválido"
    arquivo.write_text(conteudo_corrompido, encoding="utf-8")

    registros = [criar_registro(1)]
    visual.restaurar_memoria_visual_segura(registros)

    quarentena = list(
        backups.glob("memoria_visual_corrompida_*.corrompido")
    )

    assert len(quarentena) == 1
    assert quarentena[0].read_text(encoding="utf-8") == conteudo_corrompido
    assert visual.carregar_memoria_visual() == registros


def test_carregar_memoria_bloqueia_link_simbolico(ambiente, tmp_path):
    arquivo, _ = ambiente
    alvo = tmp_path / "alvo.json"

    alvo.write_text("[]", encoding="utf-8")
    arquivo.symlink_to(alvo)

    with pytest.raises(
        visual.MemoriaVisualInvalidaError,
        match="link simbólico"
    ):
        visual.carregar_memoria_visual()


def test_salvar_memoria_bloqueia_link_simbolico(ambiente, tmp_path):
    arquivo, _ = ambiente
    alvo = tmp_path / "alvo.json"

    alvo.write_text("[]", encoding="utf-8")
    arquivo.symlink_to(alvo)

    with pytest.raises(
        visual.MemoriaVisualInvalidaError,
        match="link simbólico"
    ):
        visual.salvar_memoria_visual([{"pergunta": "teste"}])

    assert alvo.read_text(encoding="utf-8") == "[]"


def test_salvar_memoria_bloqueia_pasta_backups_com_link_simbolico(
    ambiente, tmp_path
):
    _, backups = ambiente
    alvo = tmp_path / "backups_reais"
    alvo.mkdir()

    backups.symlink_to(alvo, target_is_directory=True)

    with pytest.raises(
        visual.MemoriaVisualInvalidaError,
        match="link simbólico"
    ):
        visual.salvar_memoria_visual([{"pergunta": "teste"}])

    assert list(alvo.iterdir()) == []


def test_salvar_memoria_bloqueia_temporario_com_link_simbolico(
    ambiente, tmp_path
):
    arquivo, _ = ambiente
    temporario = arquivo.with_suffix(".tmp")
    alvo = tmp_path / "alvo_temporario.txt"

    alvo.write_text("conteudo protegido", encoding="utf-8")
    temporario.symlink_to(alvo)

    with pytest.raises(
        visual.MemoriaVisualInvalidaError,
        match="link simbólico"
    ):
        visual.salvar_memoria_visual([{"pergunta": "teste"}])

    assert alvo.read_text(encoding="utf-8") == "conteudo protegido"


def test_salvar_memoria_bloqueia_temporario_que_seja_diretorio(ambiente):
    arquivo, _ = ambiente
    temporario = arquivo.with_suffix(".tmp")
    temporario.mkdir()

    with pytest.raises(
        visual.MemoriaVisualInvalidaError,
        match="não é um arquivo regular"
    ):
        visual.salvar_memoria_visual([{"pergunta": "teste"}])

    assert temporario.is_dir()
    assert list(temporario.iterdir()) == []


def test_restaurar_memoria_bloqueia_link_simbolico(
    ambiente, tmp_path
):
    arquivo, _ = ambiente
    alvo = tmp_path / "memoria_original.json"

    alvo.write_text("[]", encoding="utf-8")
    arquivo.symlink_to(alvo)

    with pytest.raises(
        visual.MemoriaVisualInvalidaError,
        match="link simbólico"
    ):
        visual.restaurar_memoria_visual_segura(
            [{"pergunta": "teste"}]
        )

    assert alvo.read_text(encoding="utf-8") == "[]"


def test_restaurar_memoria_bloqueia_pasta_backups_com_link_simbolico(
    ambiente, tmp_path
):
    arquivo, backups = ambiente
    alvo = tmp_path / "backups_originais"
    alvo.mkdir()

    arquivo.write_text("{conteudo invalido", encoding="utf-8")
    backups.symlink_to(alvo, target_is_directory=True)

    with pytest.raises(
        visual.MemoriaVisualInvalidaError,
        match="pasta de backups é um link simbólico"
    ):
        visual.restaurar_memoria_visual_segura(
            [{"pergunta": "teste"}]
        )

    assert arquivo.read_text(encoding="utf-8") == "{conteudo invalido"
    assert list(alvo.iterdir()) == []
