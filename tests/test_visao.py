import pytest
from PIL import Image

import modulos.visao as visao


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    pasta = tmp_path / "imagens"

    monkeypatch.setattr(
        visao,
        "PASTA_IMAGENS",
        pasta
    )

    return pasta


def test_garantir_pasta_imagens(ambiente):
    resultado = visao.garantir_pasta_imagens()

    assert resultado == ambiente
    assert ambiente.is_dir()


def test_preparar_imagem_inexistente(ambiente):
    entrada = ambiente / "inexistente.jpg"

    with pytest.raises(FileNotFoundError):
        visao.preparar_imagem(entrada)


def test_preparar_imagem_converte_para_jpeg(
    ambiente
):
    ambiente.mkdir(parents=True)

    entrada = ambiente / "original.png"
    saida = ambiente / "convertida.jpg"

    Image.new("RGBA", (400, 300), "red").save(entrada)

    resultado = visao.preparar_imagem(
        entrada,
        saida
    )

    assert resultado["caminho"] == str(saida)
    assert resultado["largura"] == 400
    assert resultado["altura"] == 300
    assert resultado["formato"] == "JPEG"

    with Image.open(saida) as imagem:
        assert imagem.format == "JPEG"
        assert imagem.mode == "RGB"


def test_preparar_imagem_redimensiona(
    ambiente
):
    ambiente.mkdir(parents=True)

    entrada = ambiente / "grande.png"
    saida = ambiente / "reduzida.jpg"

    Image.new("RGB", (2400, 1600), "blue").save(entrada)

    resultado = visao.preparar_imagem(
        entrada,
        saida,
        tamanho_maximo=1280
    )

    assert resultado["largura"] == 1280
    assert resultado["altura"] == 853
def test_capturar_imagem_com_sucesso(
    ambiente,
    monkeypatch
):
    def simular_captura(
        comando,
        capture_output,
        text,
        timeout
    ):
        caminho = comando[-1]

        Image.new("RGB", (640, 480), "green").save(caminho)

        class Resultado:
            returncode = 0
            stderr = ""

        return Resultado()

    monkeypatch.setattr(
        visao.subprocess,
        "run",
        simular_captura
    )

    resultado = visao.capturar_imagem()

    assert resultado["formato"] == "JPEG"
    assert resultado["largura"] == 640
    assert resultado["altura"] == 480
    assert not list(ambiente.glob("captura_original_*.jpg"))


def test_capturar_imagem_termux_api_indisponivel(
    ambiente,
    monkeypatch
):
    def simular_ausencia(*args, **kwargs):
        raise FileNotFoundError()

    monkeypatch.setattr(
        visao.subprocess,
        "run",
        simular_ausencia
    )

    with pytest.raises(
        RuntimeError,
        match="Termux:API não está disponível"
    ):
        visao.capturar_imagem()

    assert not list(ambiente.glob("captura_original_*.jpg"))


def test_capturar_imagem_timeout(
    ambiente,
    monkeypatch
):
    def simular_timeout(*args, **kwargs):
        raise visao.subprocess.TimeoutExpired(
            cmd=args[0],
            timeout=60
        )

    monkeypatch.setattr(
        visao.subprocess,
        "run",
        simular_timeout
    )

    with pytest.raises(
        RuntimeError,
        match="excedeu o tempo limite"
    ):
        visao.capturar_imagem()

    assert not list(ambiente.glob("captura_original_*.jpg"))
def test_analisar_imagem_com_sucesso(
    tmp_path,
    monkeypatch
):
    import modulos.inteligencia as inteligencia

    imagem = tmp_path / "teste.jpg"
    Image.new("RGB", (100, 100), "red").save(imagem)

    class Mensagem:
        content = "A imagem mostra uma superfície vermelha."

    class Escolha:
        message = Mensagem()
        finish_reason = "STOP"

    class Resposta:
        choices = [Escolha()]

    chamadas = {}

    def simular_resposta(
        cliente,
        modelo,
        temperatura,
        max_tokens,
        mensagens
    ):
        chamadas["modelo"] = modelo
        chamadas["mensagens"] = mensagens
        return Resposta()

    monkeypatch.setattr(
        inteligencia,
        "gerar_resposta",
        simular_resposta
    )

    config = {
        "ia": {
            "modelo": "modelo-teste",
            "temperatura": 0.5,
            "max_tokens": 500
        }
    }

    resultado = visao.analisar_imagem(
        None,
        config,
        imagem,
        "O que aparece?"
    )

    assert resultado == "A imagem mostra uma superfície vermelha."
    assert chamadas["modelo"] == "modelo-teste"
    assert chamadas["mensagens"][1]["content"][0]["text"] == "O que aparece?"


def test_analisar_imagem_inexistente(tmp_path):
    with pytest.raises(FileNotFoundError):
        visao.analisar_imagem(
            None,
            {},
            tmp_path / "inexistente.jpg",
            "Descreva a imagem"
        )
def test_reconhecer_texto_imagem_inexistente(tmp_path):
    with pytest.raises(
        FileNotFoundError,
        match="Imagem não encontrada"
    ):
        visao.reconhecer_texto(
            tmp_path / "inexistente.png"
        )


@pytest.mark.parametrize(
    "idioma",
    ["fra", "spa", "por+eng+fra"]
)
def test_reconhecer_texto_idioma_nao_permitido(
    tmp_path,
    idioma
):
    imagem = tmp_path / "teste.png"
    Image.new("RGB", (200, 200), "white").save(imagem)

    with pytest.raises(
        ValueError,
        match="Idioma OCR não permitido"
    ):
        visao.reconhecer_texto(imagem, idioma)


@pytest.mark.parametrize(
    "idioma",
    ["por", "eng", "por+eng"]
)
def test_reconhecer_texto_aceita_idiomas(
    tmp_path,
    monkeypatch,
    idioma
):
    imagem = tmp_path / "teste.png"
    Image.new("RGB", (200, 200), "white").save(imagem)

    def simular_tesseract(*args, **kwargs):
        class Resultado:
            returncode = 0
            stdout = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"

            stderr = ""

        return Resultado()

    monkeypatch.setattr(
        visao.subprocess,
        "run",
        simular_tesseract
    )

    resultado = visao.reconhecer_texto(
        imagem,
        idioma
    )

    assert resultado == "Nenhum texto foi detectado na imagem."
def test_detectar_regioes_ocr_sem_dados():
    assert visao.detectar_regioes_ocr("") == []


def test_detectar_regioes_ocr_ignora_linhas_invalidas():
    resultado = (
        "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
        "linha_invalida\n"
    )

    assert visao.detectar_regioes_ocr(resultado) == []


def test_detectar_regioes_ocr_agrupa_palavras():
    resultado = (
        "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
        "5\t1\t1\t1\t1\t1\t10\t20\t30\t15\t95\tULTRON\n"
        "5\t1\t1\t1\t1\t2\t45\t18\t40\t20\t90\tONLINE\n"
        "5\t1\t1\t1\t2\t1\t10\t60\t25\t15\t85\tTESTE\n"
    )

    regioes = visao.detectar_regioes_ocr(resultado)

    assert len(regioes) == 2

    assert regioes[0] == {
        "esquerda": 10,
        "topo": 18,
        "direita": 85,
        "base": 38,
        "palavras": ["ULTRON", "ONLINE"]
    }

    assert regioes[1]["palavras"] == ["TESTE"]
def test_reconhecer_regioes_ocr_com_sucesso(
    ambiente,
    monkeypatch
):
    ambiente.mkdir(parents=True)

    imagem = ambiente / "original.png"
    Image.new("RGB", (400, 300), "white").save(imagem)

    chamadas = []

    def simular_tesseract(comando, **kwargs):
        chamadas.append(comando)

        class Resultado:
            returncode = 0
            stdout = "ULTRON ONLINE"

        return Resultado()

    monkeypatch.setattr(
        visao.subprocess,
        "run",
        simular_tesseract
    )

    regioes = [{
        "esquerda": 10,
        "topo": 10,
        "direita": 100,
        "base": 40
    }]

    resultado = visao.reconhecer_regioes_ocr(
        imagem,
        regioes
    )

    assert resultado == "ULTRON ONLINE"
    assert len(chamadas) == 1
    assert chamadas[0][-1] == "7"


def test_reconhecer_regioes_ocr_ignora_regiao_invalida(
    ambiente,
    monkeypatch
):
    ambiente.mkdir(parents=True)

    imagem = ambiente / "original.png"
    Image.new("RGB", (400, 300), "white").save(imagem)

    chamadas = []

    def simular_tesseract(*args, **kwargs):
        chamadas.append(args)

    monkeypatch.setattr(
        visao.subprocess,
        "run",
        simular_tesseract
    )

    regioes = [{
        "esquerda": 100,
        "topo": 100,
        "direita": 50,
        "base": 40
    }]

    resultado = visao.reconhecer_regioes_ocr(
        imagem,
        regioes
    )

    assert resultado == ""
    assert chamadas == []


def test_reconhecer_regioes_ocr_timeout(
    ambiente,
    monkeypatch
):
    ambiente.mkdir(parents=True)

    imagem = ambiente / "original.png"
    Image.new("RGB", (400, 300), "white").save(imagem)

    def simular_timeout(*args, **kwargs):
        raise visao.subprocess.TimeoutExpired(
            cmd="tesseract",
            timeout=10
        )

    monkeypatch.setattr(
        visao.subprocess,
        "run",
        simular_timeout
    )

    regioes = [{
        "esquerda": 10,
        "topo": 10,
        "direita": 100,
        "base": 40
    }]

    resultado = visao.reconhecer_regioes_ocr(
        imagem,
        regioes
    )

    assert resultado == ""


def test_reconhecer_regioes_ocr_limite_30_regioes(
    ambiente,
    monkeypatch
):
    ambiente.mkdir(parents=True)

    imagem = ambiente / "original.png"
    Image.new("RGB", (400, 300), "white").save(imagem)

    chamadas = []

    def simular_tesseract(comando, **kwargs):
        chamadas.append(comando)

        class Resultado:
            returncode = 0
            stdout = "TEXTO"

        return Resultado()

    monkeypatch.setattr(
        visao.subprocess,
        "run",
        simular_tesseract
    )

    regiao = {
        "esquerda": 10,
        "topo": 10,
        "direita": 100,
        "base": 40
    }

    regioes = [regiao.copy() for _ in range(35)]

    resultado = visao.reconhecer_regioes_ocr(
        imagem,
        regioes
    )

    assert len(chamadas) == 30
    assert len(resultado.splitlines()) == 30
def test_selecionar_melhor_candidato_ocr_maior_confianca():
    candidatos = [
        (82.0, 8, "TEXTO INCOMPLETO", "cinza", 3, ""),
        (95.0, 6, "TEXTO MAIS CONFIAVEL", "binaria_150", 6, ""),
    ]

    resultado = visao.selecionar_melhor_candidato_ocr(
        candidatos
    )

    assert resultado[0] == 95.0
    assert resultado[2] == "TEXTO MAIS CONFIAVEL"


def test_selecionar_melhor_candidato_ocr_desempate_palavras():
    candidatos = [
        (90.0, 5, "ULTRON ONLINE", "cinza", 3, ""),
        (90.0, 8, "ULTRON ONLINE TESTE", "binaria_150", 6, ""),
    ]

    resultado = visao.selecionar_melhor_candidato_ocr(
        candidatos
    )

    assert resultado[1] == 8
    assert resultado[2] == "ULTRON ONLINE TESTE"


def test_selecionar_melhor_candidato_ocr_sem_candidatos():
    assert visao.selecionar_melhor_candidato_ocr([]) is None
def test_limpar_texto_ocr_remove_caracteres_de_controle():
    texto = "ULTRON\x00 ONLINE\x01"
    resultado = visao.limpar_texto_ocr(texto)

    assert resultado == "ULTRON ONLINE"


def test_limpar_texto_ocr_normaliza_espacos():
    texto = "ULTRON    ONLINE\n\nTESTE"
    resultado = visao.limpar_texto_ocr(texto)

    assert resultado == "ULTRON ONLINE TESTE"


def test_limpar_texto_ocr_preserva_acentos_numeros_e_pontuacao():
    texto = "INFORMAÇÃO, ATENÇÃO E PRECISÃO. 123"
    resultado = visao.limpar_texto_ocr(texto)

    assert resultado == texto
