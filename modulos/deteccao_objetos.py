import threading
from pathlib import Path

import ncnn
import numpy as np
from PIL import Image


PASTA_PROJETO = Path(__file__).resolve().parent.parent
PASTA_MODELOS = PASTA_PROJETO / "modelos" / "visao"

ARQUIVO_PARAM = PASTA_MODELOS / "yolov8n.ncnn.param"
ARQUIVO_BIN = PASTA_MODELOS / "yolov8n.ncnn.bin"

TAMANHO_ENTRADA = 640
CONFIANCA_MINIMA = 0.25
IOU_MAXIMO = 0.45

CLASSES_COCO = [
    "pessoa", "bicicleta", "carro", "motocicleta", "avião",
    "ônibus", "trem", "caminhão", "barco", "semáforo",
    "hidrante", "placa de pare", "parquímetro", "banco",
    "pássaro", "gato", "cachorro", "cavalo", "ovelha",
    "vaca", "elefante", "urso", "zebra", "girafa",
    "mochila", "guarda-chuva", "bolsa", "gravata", "mala",
    "frisbee", "esquis", "snowboard", "bola", "pipa",
    "taco de beisebol", "luva de beisebol", "skate",
    "prancha de surfe", "raquete de tênis", "garrafa",
    "taça", "xícara", "garfo", "faca", "colher",
    "tigela", "banana", "maçã", "sanduíche", "laranja",
    "brócolis", "cenoura", "cachorro-quente", "pizza",
    "rosquinha", "bolo", "cadeira", "sofá", "planta",
    "cama", "mesa", "vaso sanitário", "televisão",
    "laptop", "mouse", "controle remoto", "teclado",
    "celular", "micro-ondas", "forno", "torradeira",
    "pia", "geladeira", "livro", "relógio", "vaso",
    "tesoura", "ursinho de pelúcia", "secador de cabelo",
    "escova de dentes"
]

TRAVA_MODELO = threading.RLock()
_MODELO = None
def carregar_modelo():
    """
    Carrega o modelo YOLOv8n uma única vez.
    """
    global _MODELO

    with TRAVA_MODELO:
        if _MODELO is not None:
            return _MODELO

        if not ARQUIVO_PARAM.is_file():
            raise FileNotFoundError(
                f"Arquivo do modelo não encontrado: {ARQUIVO_PARAM}"
            )

        if not ARQUIVO_BIN.is_file():
            raise FileNotFoundError(
                f"Arquivo de pesos não encontrado: {ARQUIVO_BIN}"
            )

        modelo = ncnn.Net()

        resultado_param = modelo.load_param(str(ARQUIVO_PARAM))

        if resultado_param != 0:
            raise RuntimeError(
                f"Falha ao carregar parâmetros NCNN: {resultado_param}"
            )

        resultado_bin = modelo.load_model(str(ARQUIVO_BIN))

        if resultado_bin != 0:
            modelo.clear()
            raise RuntimeError(
                f"Falha ao carregar pesos NCNN: {resultado_bin}"
            )

        _MODELO = modelo

        return _MODELO
def preparar_imagem(caminho_imagem):
    """
    Prepara uma imagem para a entrada do YOLOv8n.

    Retorna:
        matriz: imagem convertida para NCNN.
        escala: fator de redimensionamento.
        pad_x: preenchimento horizontal.
        pad_y: preenchimento vertical.
        largura_original: largura da imagem original.
        altura_original: altura da imagem original.
    """
    caminho = Path(caminho_imagem)

    if not caminho.is_file():
        raise FileNotFoundError(
            f"Imagem não encontrada: {caminho}"
        )

    with Image.open(caminho) as imagem:
        imagem = imagem.convert("RGB")

        largura_original, altura_original = imagem.size

        if largura_original <= 0 or altura_original <= 0:
            raise ValueError("Dimensões da imagem inválidas.")

        escala = min(
            TAMANHO_ENTRADA / largura_original,
            TAMANHO_ENTRADA / altura_original
        )

        nova_largura = round(largura_original * escala)
        nova_altura = round(altura_original * escala)

        imagem_redimensionada = imagem.resize(
            (nova_largura, nova_altura),
            Image.Resampling.BILINEAR
        )

        tela = Image.new(
            "RGB",
            (TAMANHO_ENTRADA, TAMANHO_ENTRADA),
            (114, 114, 114)
        )

        pad_x = (TAMANHO_ENTRADA - nova_largura) // 2
        pad_y = (TAMANHO_ENTRADA - nova_altura) // 2

        tela.paste(
            imagem_redimensionada,
            (pad_x, pad_y)
        )

        matriz = ncnn.Mat.from_pixels(
            tela.tobytes(),
            ncnn.Mat.PixelType.PIXEL_RGB,
            TAMANHO_ENTRADA,
            TAMANHO_ENTRADA
        )

        matriz.substract_mean_normalize(
            [],
            [1 / 255.0]
        )

    return (
        matriz,
        escala,
        pad_x,
        pad_y,
        largura_original,
        altura_original
    )
def sigmoide(valores):
    """
    Converte logits em probabilidades entre 0 e 1.
    """
    valores = np.clip(valores, -80, 80)

    return 1.0 / (1.0 + np.exp(-valores))
def decodificar_caixa(candidato, indice):
    """
    Decodifica as quatro distâncias DFL de um candidato YOLOv8n.
    """
    distancias = candidato[:64].reshape(4, 16)

    distancias = distancias - np.max(
        distancias,
        axis=1,
        keepdims=True
    )

    probabilidades = np.exp(distancias)

    probabilidades /= np.sum(
        probabilidades,
        axis=1,
        keepdims=True
    )

    distribuicao = np.arange(16, dtype=np.float32)

    distancias_finais = np.sum(
        probabilidades * distribuicao,
        axis=1
    )

    if indice < 6400:
        passo = 8
        lado = 80
        indice_local = indice

    elif indice < 8000:
        passo = 16
        lado = 40
        indice_local = indice - 6400

    else:
        passo = 32
        lado = 20
        indice_local = indice - 8000

    linha, coluna = divmod(indice_local, lado)

    centro_x = (coluna + 0.5) * passo
    centro_y = (linha + 0.5) * passo

    esquerda, topo, direita, base = (
        distancias_finais * passo
    )

    return (
        centro_x - esquerda,
        centro_y - topo,
        centro_x + direita,
        centro_y + base
    )
def calcular_iou(caixa_a, caixa_b):
    """
    Calcula a interseção sobre união entre duas caixas.
    Formato: (esquerda, topo, direita, base).
    """
    esquerda = max(caixa_a[0], caixa_b[0])
    topo = max(caixa_a[1], caixa_b[1])
    direita = min(caixa_a[2], caixa_b[2])
    base = min(caixa_a[3], caixa_b[3])

    largura = max(0.0, direita - esquerda)
    altura = max(0.0, base - topo)

    intersecao = largura * altura

    area_a = max(
        0.0, caixa_a[2] - caixa_a[0]
    ) * max(
        0.0, caixa_a[3] - caixa_a[1]
    )

    area_b = max(
        0.0, caixa_b[2] - caixa_b[0]
    ) * max(
        0.0, caixa_b[3] - caixa_b[1]
    )

    uniao = area_a + area_b - intersecao

    if uniao <= 0:
        return 0.0

    return intersecao / uniao
def aplicar_nms(deteccoes, limiar_iou=IOU_MAXIMO):
    """
    Remove caixas duplicadas usando NMS por classe.
    """
    resultado = []

    classes = sorted({
        deteccao["classe_id"]
        for deteccao in deteccoes
    })

    for classe_id in classes:
        candidatos = [
            deteccao
            for deteccao in deteccoes
            if deteccao["classe_id"] == classe_id
        ]

        candidatos.sort(
            key=lambda item: item["confianca"],
            reverse=True
        )

        while candidatos:
            melhor = candidatos.pop(0)
            resultado.append(melhor)

            candidatos = [
                candidato
                for candidato in candidatos
                if calcular_iou(
                    melhor["caixa"],
                    candidato["caixa"]
                ) <= limiar_iou
            ]

    resultado.sort(
        key=lambda item: item["confianca"],
        reverse=True
    )

    return resultado
def decodificar_deteccoes(
    saida,
    escala,
    pad_x,
    pad_y,
    largura_original,
    altura_original,
    limiar_confianca=CONFIANCA_MINIMA,
    limiar_iou=IOU_MAXIMO
):
    """
    Converte a saída do YOLOv8n em detecções na imagem original.
    """
    saida = np.asarray(saida, dtype=np.float32)

    if saida.shape != (8400, 144):
        raise ValueError(
            f"Formato de saída inválido: {saida.shape}"
        )

    if not 0.0 <= limiar_confianca <= 1.0:
        raise ValueError("Limite de confiança inválido.")

    if not 0.0 <= limiar_iou <= 1.0:
        raise ValueError("Limite de IoU inválido.")

    if escala <= 0:
        raise ValueError("Escala de redimensionamento inválida.")

    probabilidades = sigmoide(saida[:, 64:])

    classes = np.argmax(probabilidades, axis=1)
    confiancas = np.max(probabilidades, axis=1)

    indices = np.flatnonzero(
        confiancas >= limiar_confianca
    )

    deteccoes = []

    for indice in indices:
        classe_id = int(classes[indice])

        caixa = decodificar_caixa(
            saida[indice],
            int(indice)
        )

        esquerda, topo, direita, base = caixa

        esquerda = (esquerda - pad_x) / escala
        topo = (topo - pad_y) / escala
        direita = (direita - pad_x) / escala
        base = (base - pad_y) / escala

        esquerda = max(
            0.0, min(esquerda, largura_original)
        )
        topo = max(
            0.0, min(topo, altura_original)
        )
        direita = max(
            0.0, min(direita, largura_original)
        )
        base = max(
            0.0, min(base, altura_original)
        )

        if direita <= esquerda or base <= topo:
            continue

        deteccoes.append({
            "classe_id": classe_id,
            "classe": CLASSES_COCO[classe_id],
            "confianca": float(confiancas[indice]),
            "caixa": (
                float(esquerda),
                float(topo),
                float(direita),
                float(base)
            )
        })

    return aplicar_nms(
        deteccoes,
        limiar_iou=limiar_iou
    )
def detectar_objetos(
    caminho_imagem,
    limiar_confianca=CONFIANCA_MINIMA,
    limiar_iou=IOU_MAXIMO
):
    """
    Executa a detecção de objetos usando o modelo YOLOv8n.
    """
    if not 0.0 <= limiar_confianca <= 1.0:
        raise ValueError(
            "O limiar de confiança deve estar entre 0 e 1."
        )

    if not 0.0 <= limiar_iou <= 1.0:
        raise ValueError(
            "O limiar de IoU deve estar entre 0 e 1."
        )

    (
        matriz,
        escala,
        pad_x,
        pad_y,
        largura_original,
        altura_original
    ) = preparar_imagem(caminho_imagem)

    modelo = carregar_modelo()
    extrator = modelo.create_extractor()

    codigo = extrator.input("in0", matriz)
    if codigo != 0:
        raise RuntimeError(
            f"Falha ao enviar imagem ao modelo: {codigo}"
        )

    codigo, saida = extrator.extract("out0")
    if codigo != 0:
        raise RuntimeError(
            f"Falha ao executar inferência: {codigo}"
        )

    if saida.empty():
        raise RuntimeError("O modelo retornou uma saída vazia.")

    return decodificar_deteccoes(
        saida.numpy(),
        escala,
        pad_x,
        pad_y,
        largura_original,
        altura_original,
        limiar_confianca=limiar_confianca,
        limiar_iou=limiar_iou
    )
