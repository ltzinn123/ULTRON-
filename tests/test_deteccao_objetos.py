import numpy as np
import pytest
from PIL import Image

from modulos import deteccao_objetos as detector


@pytest.fixture
def ambiente(tmp_path):
    return tmp_path


@pytest.fixture
def imagem_teste(ambiente):
    caminho = ambiente / "teste.png"

    Image.new(
        "RGB",
        (300, 200),
        (255, 255, 255)
    ).save(caminho)

    return caminho
def test_sigmoide_converte_logits_em_probabilidades():
    valores = np.array([-10.0, 0.0, 10.0])

    resultado = detector.sigmoide(valores)

    assert resultado.shape == (3,)
    assert resultado[0] < 0.001
    assert resultado[1] == pytest.approx(0.5)
    assert resultado[2] > 0.999


def test_sigmoide_lida_com_valores_extremos():
    valores = np.array([-1000.0, 1000.0])

    resultado = detector.sigmoide(valores)

    assert np.all(np.isfinite(resultado))
    assert np.all(resultado >= 0.0)
    assert np.all(resultado <= 1.0)

def test_calcular_iou_caixas_identicas():
    caixa = (10, 10, 50, 50)

    resultado = detector.calcular_iou(caixa, caixa)

    assert resultado == pytest.approx(1.0)


def test_calcular_iou_caixas_sem_intersecao():
    caixa_a = (0, 0, 10, 10)
    caixa_b = (20, 20, 30, 30)

    resultado = detector.calcular_iou(caixa_a, caixa_b)

    assert resultado == 0.0


def test_calcular_iou_intersecao_parcial():
    caixa_a = (0, 0, 10, 10)
    caixa_b = (5, 5, 15, 15)

    resultado = detector.calcular_iou(caixa_a, caixa_b)

    assert resultado == pytest.approx(25 / 175)
def test_aplicar_nms_remove_caixas_duplicadas():
    deteccoes = [
        {
            "classe_id": 0,
            "confianca": 0.95,
            "caixa": (10, 10, 100, 100)
        },
        {
            "classe_id": 0,
            "confianca": 0.80,
            "caixa": (12, 12, 102, 102)
        },
        {
            "classe_id": 0,
            "confianca": 0.70,
            "caixa": (200, 200, 250, 250)
        }
    ]

    resultado = detector.aplicar_nms(deteccoes)

    assert len(resultado) == 2
    assert resultado[0]["confianca"] == 0.95


def test_aplicar_nms_preserva_classes_diferentes():
    deteccoes = [
        {
            "classe_id": 0,
            "confianca": 0.95,
            "caixa": (10, 10, 100, 100)
        },
        {
            "classe_id": 1,
            "confianca": 0.90,
            "caixa": (10, 10, 100, 100)
        }
    ]

    resultado = detector.aplicar_nms(deteccoes)

    assert len(resultado) == 2
    assert {item["classe_id"] for item in resultado} == {0, 1}
def test_preparar_imagem_redimensiona_e_preserva_proporcao(imagem_teste):
    (
        matriz,
        escala,
        pad_x,
        pad_y,
        largura,
        altura
    ) = detector.preparar_imagem(imagem_teste)

    assert not matriz.empty()
    assert matriz.w == 640
    assert matriz.h == 640

    assert escala == pytest.approx(640 / 300)
    assert pad_x == 0
    assert pad_y == 106

    assert largura == 300
    assert altura == 200


def test_preparar_imagem_arquivo_inexistente(tmp_path):
    caminho = tmp_path / "inexistente.png"

    with pytest.raises(FileNotFoundError):
        detector.preparar_imagem(caminho)


def test_preparar_imagem_rejeita_imagem_corrompida(tmp_path):
    caminho = tmp_path / "corrompida.png"
    caminho.write_text("arquivo inválido")

    with pytest.raises(Exception):
        detector.preparar_imagem(caminho)
@pytest.mark.parametrize(
    "indice,passo,centro_x,centro_y",
    [
        (0, 8, 4, 4),
        (6400, 16, 8, 8),
        (8000, 32, 16, 16),
    ]
)
def test_decodificar_caixa_tres_escalas(
    indice,
    passo,
    centro_x,
    centro_y
):
    candidato = np.zeros(144, dtype=np.float32)

    resultado = detector.decodificar_caixa(
        candidato,
        indice
    )

    distancia = 7.5 * passo

    assert resultado == pytest.approx(
        (
            centro_x - distancia,
            centro_y - distancia,
            centro_x + distancia,
            centro_y + distancia
        )
    )
def test_decodificar_deteccoes_sem_objetos():
    saida = np.full((8400, 144), -10.0, dtype=np.float32)

    resultado = detector.decodificar_deteccoes(
        saida,
        escala=1.0,
        pad_x=0,
        pad_y=0,
        largura_original=640,
        altura_original=640
    )

    assert resultado == []


def test_decodificar_deteccoes_rejeita_formato_invalido():
    saida = np.zeros((100, 144), dtype=np.float32)

    with pytest.raises(ValueError):
        detector.decodificar_deteccoes(
            saida,
            escala=1.0,
            pad_x=0,
            pad_y=0,
            largura_original=640,
            altura_original=640
        )


def test_decodificar_deteccoes_rejeita_limite_invalido():
    saida = np.zeros((8400, 144), dtype=np.float32)

    with pytest.raises(ValueError):
        detector.decodificar_deteccoes(
            saida,
            escala=1.0,
            pad_x=0,
            pad_y=0,
            largura_original=640,
            altura_original=640,
            limiar_confianca=1.5
        )
def test_carregar_modelo_rejeita_parametros_ausentes(
    monkeypatch,
    tmp_path
):
    monkeypatch.setattr(
        detector,
        "ARQUIVO_PARAM",
        tmp_path / "ausente.param"
    )

    monkeypatch.setattr(
        detector,
        "ARQUIVO_BIN",
        tmp_path / "ausente.bin"
    )

    monkeypatch.setattr(
        detector,
        "_MODELO",
        None
    )

    with pytest.raises(FileNotFoundError):
        detector.carregar_modelo()


def test_carregar_modelo_rejeita_pesos_ausentes(
    monkeypatch,
    tmp_path
):
    arquivo_param = tmp_path / "modelo.param"
    arquivo_param.write_text("parametros")

    monkeypatch.setattr(
        detector,
        "ARQUIVO_PARAM",
        arquivo_param
    )

    monkeypatch.setattr(
        detector,
        "ARQUIVO_BIN",
        tmp_path / "ausente.bin"
    )

    monkeypatch.setattr(
        detector,
        "_MODELO",
        None
    )

    with pytest.raises(FileNotFoundError):
        detector.carregar_modelo()
def test_detectar_objetos_executa_inferencia_simulada(
    monkeypatch,
    imagem_teste
):
    saida = np.full((8400, 144), -10.0, dtype=np.float32)

    chamadas = []

    class ExtratorSimulado:
        def input(self, nome, matriz):
            chamadas.append(("input", nome))
            return 0

        def extract(self, nome):
            chamadas.append(("extract", nome))

            class SaidaSimulada:
                def numpy(self):
                    return saida

                def empty(self):
                    return False

            return 0, SaidaSimulada()

    class ModeloSimulado:
        def create_extractor(self):
            return ExtratorSimulado()

    monkeypatch.setattr(
        detector,
        "carregar_modelo",
        lambda: ModeloSimulado()
    )

    resultado = detector.detectar_objetos(imagem_teste)

    assert resultado == []
    assert chamadas == [
        ("input", "in0"),
        ("extract", "out0")
    ]
def test_decodificar_deteccoes_identifica_pessoa():
    saida = np.full(
        (8400, 144),
        -10.0,
        dtype=np.float32
    )

    saida[0, :64] = 0.0
    saida[0, 64] = 10.0

    resultado = detector.decodificar_deteccoes(
        saida,
        escala=1.0,
        pad_x=0,
        pad_y=0,
        largura_original=640,
        altura_original=640,
        limiar_confianca=0.5
    )

    assert len(resultado) == 1
    assert resultado[0]["classe_id"] == 0
    assert resultado[0]["classe"] == "pessoa"
    assert resultado[0]["confianca"] > 0.99
    assert resultado[0]["caixa"][2] > resultado[0]["caixa"][0]
    assert resultado[0]["caixa"][3] > resultado[0]["caixa"][1]
def test_detectar_objetos_rejeita_confianca_invalida(monkeypatch):
    def erro_se_carregar(*args, **kwargs):
        pytest.fail("O modelo não deveria ser carregado.")

    monkeypatch.setattr(
        detector,
        "preparar_imagem",
        erro_se_carregar
    )
    monkeypatch.setattr(
        detector,
        "carregar_modelo",
        erro_se_carregar
    )

    with pytest.raises(ValueError):
        detector.detectar_objetos(
            "imagem_inexistente.jpg",
            limiar_confianca=1.5
        )


def test_detectar_objetos_rejeita_iou_invalido(monkeypatch):
    def erro_se_carregar(*args, **kwargs):
        pytest.fail("O modelo não deveria ser carregado.")

    monkeypatch.setattr(
        detector,
        "preparar_imagem",
        erro_se_carregar
    )
    monkeypatch.setattr(
        detector,
        "carregar_modelo",
        erro_se_carregar
    )

    with pytest.raises(ValueError):
        detector.detectar_objetos(
            "imagem_inexistente.jpg",
            limiar_iou=-0.1
        )
