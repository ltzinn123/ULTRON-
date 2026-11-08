import subprocess
from pathlib import Path
from PIL import Image


PASTA_IMAGENS = Path("imagens")
PASTA_IMAGENS.mkdir(exist_ok=True)


def preparar_imagem(
    caminho_entrada,
    caminho_saida=None,
    tamanho_maximo=1280,
    qualidade=85
):
    entrada = Path(caminho_entrada)

    if not entrada.is_file():
        raise FileNotFoundError(
            f"Imagem não encontrada: {entrada}"
        )

    if caminho_saida is None:
        caminho_saida = PASTA_IMAGENS / (
            f"{entrada.stem}_limpa.jpg"
        )

    saida = Path(caminho_saida)

    with Image.open(entrada) as imagem:
        imagem = imagem.convert("RGB")
        imagem.thumbnail((tamanho_maximo, tamanho_maximo))
        largura, altura = imagem.size

        imagem.save(
            saida,
            format="JPEG",
            quality=qualidade,
            optimize=True
        )

    return {
        "caminho": str(saida),
        "largura": largura,
        "altura": altura,
        "formato": "JPEG"
    }


def capturar_imagem(camera_id=0):
    PASTA_IMAGENS.mkdir(exist_ok=True)

    original = PASTA_IMAGENS / "captura_original.jpg"
    processada = PASTA_IMAGENS / "captura_limpa.jpg"

    if original.exists():
        original.unlink()

    comando = [
        "termux-camera-photo",
        "-c", str(camera_id),
        str(original)
    ]

    try:
        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            timeout=60
        )

    except FileNotFoundError as erro:
        raise RuntimeError(
            "Termux:API não está disponível."
        ) from erro

    except subprocess.TimeoutExpired as erro:
        raise RuntimeError(
            "A captura da câmera excedeu o tempo limite."
        ) from erro

    if resultado.returncode != 0:
        raise RuntimeError(
            f"Erro ao capturar imagem: {resultado.stderr}"
        )

    if not original.is_file() or original.stat().st_size == 0:
        raise RuntimeError(
            "A câmera não gerou uma imagem válida."
        )

    try:
        return preparar_imagem(
            original,
            processada
        )

    except Exception:
        if processada.exists():
            processada.unlink()
        raise


def analisar_imagem(cliente, config, caminho_imagem, pergunta):
    import base64
    from modulos.inteligencia import gerar_resposta

    imagem = Path(caminho_imagem)

    if not imagem.is_file():
        raise FileNotFoundError(
            f"Imagem não encontrada: {imagem}"
        )

    if not pergunta.strip():
        pergunta = "Descreva o que você consegue observar nesta imagem."

    imagem_base64 = base64.b64encode(
        imagem.read_bytes()
    ).decode("ascii")

    modelo = config.get("ia", {}).get(
        "modelo",
        "openrouter/free"
    )

    temperatura = config.get("ia", {}).get(
        "temperatura",
        0.7
    )

    max_tokens = config.get("ia", {}).get(
        "max_tokens",
        2000
    )

    mensagens = [
        {
            "role": "system",
            "content": (
                "Você é o módulo de visão do ULTRON. "
                "Responda em português brasileiro. "
                "Descreva apenas elementos visíveis na imagem. "
                "Não invente detalhes. Quando não tiver certeza, "
                "informe claramente a incerteza."
            )
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": pergunta
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": (
                            "data:image/jpeg;base64,"
                            + imagem_base64
                        )
                    }
                }
            ]
        }
    ]

    resposta = gerar_resposta(
        cliente,
        modelo,
        temperatura,
        max_tokens,
        mensagens
    )

    conteudo = resposta.choices[0].message.content

    if not conteudo:
        raise RuntimeError(
            "A inteligência artificial não retornou uma descrição."
        )

    return conteudo
