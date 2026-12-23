import io

import pytest

import servidor


@pytest.fixture
def cliente_teste(monkeypatch, tmp_path):
    servidor.app.config["TESTING"] = True
    servidor.app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

    pasta_imagens = tmp_path / "imagens"
    pasta_imagens.mkdir()

    monkeypatch.setattr(
        servidor,
        "garantir_pasta_imagens",
        lambda: pasta_imagens
    )

    with servidor.app.test_client() as cliente:
        yield cliente


def test_rota_analisar_imagem_salva_memoria(
    cliente_teste, monkeypatch
):
    registros = []

    def preparar(caminho):
        return {"caminho": str(caminho)}

    def analisar(cliente, config, caminho, pergunta):
        return "A imagem mostra um cachorro."

    def registrar(pergunta, resposta):
        registros.append((pergunta, resposta))
        return True

    monkeypatch.setattr(servidor, "preparar_imagem", preparar)
    monkeypatch.setattr(servidor, "analisar_imagem", analisar)
    monkeypatch.setattr(servidor, "registrar_analise", registrar)

    resposta = cliente_teste.post(
        "/analisar-imagem",
        data={
            "imagem": (io.BytesIO(b"imagem teste"), "foto.jpg"),
            "pergunta": "O que aparece na foto?"
        },
        content_type="multipart/form-data"
    )

    assert resposta.status_code == 200
    assert resposta.get_json()["resposta"] == "A imagem mostra um cachorro."
    assert registros == [
        ("O que aparece na foto?", "A imagem mostra um cachorro.")
    ]


def test_rota_reconhecer_texto_salva_memoria(
    cliente_teste, monkeypatch
):
    registros = []

    def reconhecer(caminho, idioma):
        return "Texto reconhecido na imagem."

    def registrar(pergunta, resposta):
        registros.append((pergunta, resposta))
        return True

    monkeypatch.setattr(servidor, "reconhecer_texto", reconhecer)
    monkeypatch.setattr(servidor, "registrar_analise", registrar)

    resposta = cliente_teste.post(
        "/reconhecer-texto",
        data={
            "imagem": (io.BytesIO(b"imagem teste"), "documento.png"),
            "idioma": "por"
        },
        content_type="multipart/form-data"
    )

    assert resposta.status_code == 200
    assert resposta.get_json()["resposta"] == "Texto reconhecido na imagem."
    assert registros == [
        ("Reconhecimento OCR em por", "Texto reconhecido na imagem.")
    ]
def test_rota_analisar_imagem_continua_se_memoria_falhar(
    cliente_teste, monkeypatch
):
    def preparar(caminho):
        return {"caminho": str(caminho)}

    def analisar(cliente, config, caminho, pergunta):
        return "A imagem mostra uma árvore."

    def falhar_ao_registrar(pergunta, resposta):
        raise OSError("Falha simulada na memória visual.")

    monkeypatch.setattr(servidor, "preparar_imagem", preparar)
    monkeypatch.setattr(servidor, "analisar_imagem", analisar)
    monkeypatch.setattr(
        servidor,
        "registrar_analise",
        falhar_ao_registrar
    )

    resposta = cliente_teste.post(
        "/analisar-imagem",
        data={
            "imagem": (io.BytesIO(b"imagem teste"), "foto.jpg"),
            "pergunta": "O que aparece?"
        },
        content_type="multipart/form-data"
    )

    assert resposta.status_code == 200
    assert resposta.get_json()["resposta"] == "A imagem mostra uma árvore."
def test_rota_ocr_continua_se_memoria_falhar(
    cliente_teste, monkeypatch
):
    def reconhecer(caminho, idioma):
        return "Texto reconhecido normalmente."

    def falhar_ao_registrar(pergunta, resposta):
        raise OSError("Falha simulada na memória visual.")

    monkeypatch.setattr(servidor, "reconhecer_texto", reconhecer)
    monkeypatch.setattr(
        servidor,
        "registrar_analise",
        falhar_ao_registrar
    )

    resposta = cliente_teste.post(
        "/reconhecer-texto",
        data={
            "imagem": (io.BytesIO(b"imagem teste"), "documento.png"),
            "idioma": "por"
        },
        content_type="multipart/form-data"
    )

    assert resposta.status_code == 200
    assert resposta.get_json()["resposta"] == "Texto reconhecido normalmente."
def test_rota_analisar_imagem_limpa_arquivos_apos_erro(
    cliente_teste, monkeypatch
):
    caminhos = {}

    def preparar(caminho):
        caminhos["temporario"] = caminho
        raise RuntimeError("Falha simulada na preparação.")

    monkeypatch.setattr(servidor, "preparar_imagem", preparar)

    resposta = cliente_teste.post(
        "/analisar-imagem",
        data={
            "imagem": (io.BytesIO(b"imagem teste"), "foto.jpg"),
            "pergunta": "Analise esta foto."
        },
        content_type="multipart/form-data"
    )

    assert resposta.status_code == 500
    assert "Não foi possível analisar a imagem." in resposta.get_json()["erro"]
    assert "temporario" in caminhos
    from pathlib import Path
    assert not Path(caminhos["temporario"]).exists()
def test_rota_ocr_limpa_arquivo_apos_erro(
    cliente_teste, monkeypatch
):
    from pathlib import Path

    caminhos = {}

    def falhar_ao_reconhecer(caminho, idioma):
        caminhos["temporario"] = caminho
        raise RuntimeError("Falha simulada no OCR.")

    monkeypatch.setattr(
        servidor,
        "reconhecer_texto",
        falhar_ao_reconhecer
    )

    resposta = cliente_teste.post(
        "/reconhecer-texto",
        data={
            "imagem": (io.BytesIO(b"imagem teste"), "documento.png"),
            "idioma": "por"
        },
        content_type="multipart/form-data"
    )

    assert resposta.status_code == 500
    assert "Não foi possível" in resposta.get_json()["erro"]
    assert "temporario" in caminhos
    assert not Path(caminhos["temporario"]).exists()
@pytest.mark.parametrize(
    "rota",
    ["/analisar-imagem", "/reconhecer-texto"]
)
def test_rotas_rejeitam_imagem_ausente(cliente_teste, rota):
    resposta = cliente_teste.post(rota, data={})

    assert resposta.status_code == 400
    assert resposta.get_json()["erro"] == "Nenhuma imagem foi enviada."
@pytest.mark.parametrize(
    "rota",
    ["/analisar-imagem", "/reconhecer-texto"]
)
def test_rotas_rejeitam_arquivo_sem_nome(cliente_teste, rota):
    resposta = cliente_teste.post(
        rota,
        data={
            "imagem": (io.BytesIO(b"imagem teste"), "")
        },
        content_type="multipart/form-data"
    )

    assert resposta.status_code == 400
    assert resposta.get_json()["erro"] == "Arquivo sem nome."
