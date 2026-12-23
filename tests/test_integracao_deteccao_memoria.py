from modulos import integracao_deteccao_memoria as integracao


def test_integracao_registra_objetos_detectados(
    tmp_path,
    monkeypatch
):
    imagem = tmp_path / "imagem.jpg"
    imagem.write_bytes(b"imagem simulada")

    deteccoes = [
        {
            "classe_id": 0,
            "classe": "pessoa",
            "confianca": 0.95,
            "caixa": (10.0, 20.0, 100.0, 200.0)
        }
    ]

    registros = []

    monkeypatch.setattr(
        integracao,
        "detectar_objetos",
        lambda *args, **kwargs: deteccoes
    )

    def registrar(pergunta, resposta):
        registros.append((pergunta, resposta))
        return True

    monkeypatch.setattr(
        integracao,
        "registrar_analise",
        registrar
    )

    resultado = integracao.analisar_e_memorizar_objetos(
        imagem
    )

    assert resultado["sucesso"] is True
    assert resultado["quantidade"] == 1
    assert resultado["deteccoes"] == deteccoes
    assert resultado["memoria_registrada"] is True
    assert "pessoa (95.0%)" in resultado["resposta"]
    assert len(registros) == 1
    assert "imagem.jpg" in registros[0][0]


def test_integracao_registra_imagem_sem_deteccoes(
    tmp_path,
    monkeypatch
):
    imagem = tmp_path / "vazia.jpg"
    imagem.write_bytes(b"imagem simulada")

    registros = []

    monkeypatch.setattr(
        integracao,
        "detectar_objetos",
        lambda *args, **kwargs: []
    )

    monkeypatch.setattr(
        integracao,
        "registrar_analise",
        lambda pergunta, resposta: (
            registros.append((pergunta, resposta)) or True
        )
    )

    resultado = integracao.analisar_e_memorizar_objetos(
        imagem
    )

    assert resultado["sucesso"] is True
    assert resultado["quantidade"] == 0
    assert resultado["deteccoes"] == []
    assert resultado["memoria_registrada"] is True
    assert "Nenhum objeto foi detectado" in resultado["resposta"]
    assert len(registros) == 1


def test_integracao_rejeita_imagem_inexistente(monkeypatch):
    chamada = []

    monkeypatch.setattr(
        integracao,
        "detectar_objetos",
        lambda *args, **kwargs: chamada.append(True)
    )

    resultado = integracao.analisar_e_memorizar_objetos(
        "imagem_inexistente.jpg"
    )

    assert resultado["sucesso"] is False
    assert resultado["deteccoes"] == []
    assert resultado["memoria_registrada"] is False
    assert chamada == []


def test_integracao_trata_erro_na_deteccao(
    tmp_path,
    monkeypatch
):
    imagem = tmp_path / "imagem.jpg"
    imagem.write_bytes(b"imagem simulada")

    registros = []

    def falhar(*args, **kwargs):
        raise RuntimeError("Falha simulada na detecção")

    monkeypatch.setattr(
        integracao,
        "detectar_objetos",
        falhar
    )

    monkeypatch.setattr(
        integracao,
        "registrar_analise",
        lambda *args: registros.append(args)
    )

    resultado = integracao.analisar_e_memorizar_objetos(
        imagem
    )

    assert resultado["sucesso"] is False
    assert "Falha simulada na detecção" in resultado["erro"]
    assert resultado["memoria_registrada"] is False
    assert registros == []


def test_integracao_trata_falha_ao_salvar_memoria(
    tmp_path,
    monkeypatch
):
    imagem = tmp_path / "imagem.jpg"
    imagem.write_bytes(b"imagem simulada")

    deteccoes = [
        {
            "classe_id": 0,
            "classe": "pessoa",
            "confianca": 0.95,
            "caixa": (10.0, 20.0, 100.0, 200.0)
        }
    ]

    monkeypatch.setattr(
        integracao,
        "detectar_objetos",
        lambda *args, **kwargs: deteccoes
    )

    def falhar(*args, **kwargs):
        raise OSError("Falha simulada na memória")

    monkeypatch.setattr(
        integracao,
        "registrar_analise",
        falhar
    )

    resultado = integracao.analisar_e_memorizar_objetos(
        imagem
    )

    assert resultado["sucesso"] is False
    assert "Falha simulada na memória" in resultado["erro"]
    assert resultado["memoria_registrada"] is False
def test_integracao_rejeita_resultado_invalido(
    tmp_path,
    monkeypatch
):
    imagem = tmp_path / "imagem.jpg"
    imagem.write_bytes(b"imagem simulada")

    registros = []

    monkeypatch.setattr(
        integracao,
        "detectar_objetos",
        lambda *args, **kwargs: {"classe": "pessoa"}
    )

    monkeypatch.setattr(
        integracao,
        "registrar_analise",
        lambda *args: registros.append(args)
    )

    resultado = integracao.analisar_e_memorizar_objetos(
        imagem
    )

    assert resultado["sucesso"] is False
    assert "resultado inválido" in resultado["erro"]
    assert resultado["memoria_registrada"] is False
    assert registros == []
