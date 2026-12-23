import subprocess
import uuid
from pathlib import Path
from PIL import Image


PASTA_PROJETO = Path(__file__).resolve().parent.parent
PASTA_IMAGENS = PASTA_PROJETO / "imagens"


def garantir_pasta_imagens():
    PASTA_IMAGENS.mkdir(parents=True, exist_ok=True)
    return PASTA_IMAGENS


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
        garantir_pasta_imagens()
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
    garantir_pasta_imagens()

    identificador = uuid.uuid4().hex
    original = PASTA_IMAGENS / f"captura_original_{identificador}.jpg"
    processada = PASTA_IMAGENS / f"captura_limpa_{identificador}.jpg"

    sucesso = False

    try:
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

        resultado_imagem = preparar_imagem(original, processada)
        sucesso = True
        return resultado_imagem

    finally:
        original.unlink(missing_ok=True)

        if not sucesso:
            processada.unlink(missing_ok=True)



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

    motivo = str(
        getattr(resposta.choices[0], "finish_reason", "DESCONHECIDO")
    ).upper()

    if motivo in ("LENGTH", "MAX_TOKENS"):
        conteudo += (
            "\n\n"
            "[AVISO: A descrição foi interrompida pelo limite de geração "
            "e pode estar incompleta.]"
        )

    return conteudo

def limpar_texto_ocr(texto):
    import unicodedata

    if not isinstance(texto, str):
        texto = str(texto)

    texto = "".join(
        " " if unicodedata.category(caractere) == "Cc" else caractere
        for caractere in texto
    )

    return " ".join(texto.split())
def selecionar_melhor_candidato_ocr(candidatos):
    if not candidatos:
        return None

    return max(
        candidatos,
        key=lambda item: (
            item[0],
            item[1],
            len(item[2].split())
        )
    )
def reconhecer_texto(caminho_imagem, idioma="por"):
    import tempfile
    from pathlib import Path
    from PIL import Image, ImageOps, ImageFilter

    imagem = Path(caminho_imagem)

    if not imagem.is_file():
        raise FileNotFoundError("Imagem não encontrada.")

    idiomas_permitidos = {"por", "eng", "por+eng"}

    if idioma not in idiomas_permitidos:
        raise ValueError("Idioma OCR não permitido.")

    try:
        with Image.open(imagem) as original:
            original = ImageOps.exif_transpose(original)
            original = original.convert("RGB")

            largura, altura = original.size

            if largura < 1800:
                fator = min(2.5, 1800 / largura)
                original = original.resize(
                    (int(largura * fator), int(altura * fator)),
                    Image.Resampling.LANCZOS
                )

            cinza = ImageOps.grayscale(original)
            cinza = ImageOps.autocontrast(cinza)
            cinza = cinza.filter(ImageFilter.SHARPEN)

            versoes = [
                ("cinza", cinza),
                ("binaria_150", cinza.point(
                    lambda pixel: 255 if pixel > 150 else 0
                )),
                ("binaria_175", cinza.point(
                    lambda pixel: 255 if pixel > 175 else 0
                ))
            ]

    except Exception as erro:
        raise RuntimeError(
            "Não foi possível preparar a imagem para o OCR."
        ) from erro

    candidatos = []
    avisos = []
    pasta = garantir_pasta_imagens()

    with tempfile.TemporaryDirectory(dir=str(pasta)) as temporario:
        temporario = Path(temporario)

        for nome, versao in versoes:
            caminho = temporario / f"{nome}.png"
            versao.save(caminho, format="PNG")

            for modo in (3, 6, 11):
                comando = [
                    "tesseract",
                    str(caminho),
                    "stdout",
                    "-l", idioma,
                    "--oem", "1",
                    "--psm", str(modo),
                    "-c", "preserve_interword_spaces=1",
                    "tsv"
                ]

                try:
                    resultado = subprocess.run(
                        comando,
                        capture_output=True,
                        text=True,
                        timeout=20
                    )

                except FileNotFoundError as erro:
                    raise RuntimeError(
                        "Tesseract não está instalado."
                    ) from erro

                except subprocess.TimeoutExpired:
                    avisos.append(
                        f"Modo {modo} excedeu 20 segundos."
                    )
                    continue

                if resultado.returncode != 0:
                    avisos.append(resultado.stderr.strip())
                    continue

                linhas = resultado.stdout.splitlines()

                if len(linhas) < 2:
                    continue

                grupos = {}
                confiancas = []

                for linha in linhas[1:]:
                    campos = linha.split("\t", 11)

                    if len(campos) < 12:
                        continue

                    palavra = campos[11].strip()

                    if not palavra:
                        continue

                    try:
                        confianca = float(campos[10])
                    except ValueError:
                        continue

                    if confianca < 0:
                        continue

                    chave = tuple(campos[1:5])
                    grupos.setdefault(chave, []).append(palavra)
                    confiancas.append(confianca)

                if not confiancas:
                    continue

                texto = "\n".join(
                    " ".join(palavras)
                    for palavras in grupos.values()
                ).strip()

                if texto:
                    media = sum(confiancas) / len(confiancas)

                    candidatos.append(
                        (media, len(confiancas), texto, nome, modo, resultado.stdout)
                    )

    if not candidatos:
        if avisos:
            raise RuntimeError(
                "Nenhuma leitura OCR foi concluída. "
                + " ".join(avisos)
            )

        return "Nenhum texto foi detectado na imagem."

    melhor = selecionar_melhor_candidato_ocr(
        candidatos
    )

    print(
        "OCR MELHORADO:",
        f"confianca media = {melhor[0]:.1f}%",
        "| palavras =", melhor[1],
        "| versao =", melhor[3],
        "| modo =", melhor[4],
        "| candidatos =", len(candidatos)
    )

    texto_original = melhor[2]

    try:
        regioes = detectar_regioes_ocr(melhor[5])

        if regioes:
            texto_regioes = reconhecer_regioes_ocr(
                imagem, regioes, idioma
            )

            palavras_originais = texto_original.split()
            palavras_regioes = texto_regioes.split()

            if len(palavras_regioes) >= len(palavras_originais) + 2:
                print(
                    "OCR POR REGIOES:",
                    len(palavras_originais), "->",
                    len(palavras_regioes), "palavras"
                )
                return limpar_texto_ocr(texto_regioes)

    except Exception as erro:
        print("AVISO: segunda leitura OCR falhou:", erro)

    return limpar_texto_ocr(texto_original)


def detectar_regioes_ocr(resultado_tsv):
    regioes = {}
    linhas = resultado_tsv.splitlines()

    if len(linhas) < 2:
        return []

    for linha in linhas[1:]:
        campos = linha.split("\t", 11)

        if len(campos) < 12:
            continue

        palavra = campos[11].strip()

        if not palavra:
            continue

        try:
            nivel = int(campos[0])
            bloco = int(campos[2])
            paragrafo = int(campos[3])
            linha_numero = int(campos[4])
            esquerda = int(campos[6])
            topo = int(campos[7])
            largura = int(campos[8])
            altura = int(campos[9])
            confianca = float(campos[10])
        except ValueError:
            continue

        if nivel != 5 or confianca < 0:
            continue

        chave = (bloco, paragrafo, linha_numero)

        if chave not in regioes:
            regioes[chave] = {
                "esquerda": esquerda,
                "topo": topo,
                "direita": esquerda + largura,
                "base": topo + altura,
                "palavras": []
            }

        regiao = regioes[chave]
        regiao["esquerda"] = min(regiao["esquerda"], esquerda)
        regiao["topo"] = min(regiao["topo"], topo)
        regiao["direita"] = max(regiao["direita"], esquerda + largura)
        regiao["base"] = max(regiao["base"], topo + altura)
        regiao["palavras"].append(palavra)

    return list(regioes.values())


def reconhecer_regioes_ocr(imagem, regioes, idioma="por"):
    import tempfile
    from pathlib import Path
    from PIL import Image, ImageOps, ImageFilter

    resultados = []
    pasta = garantir_pasta_imagens()

    with Image.open(imagem) as original:
        original = ImageOps.exif_transpose(original).convert("RGB")

        largura_original, altura_original = original.size

        if largura_original < 1800:
            fator = min(2.5, 1800 / largura_original)
            original = original.resize(
                (
                    int(largura_original * fator),
                    int(altura_original * fator)
                ),
                Image.Resampling.LANCZOS
            )
        else:
            fator = 1.0

        largura, altura = original.size

        with tempfile.TemporaryDirectory(dir=str(pasta)) as temporario:
            temporario = Path(temporario)

            for indice, regiao in enumerate(regioes[:30]):
                margem = 12

                esquerda = max(
                    0, int(regiao["esquerda"] - margem)
                )
                topo = max(
                    0, int(regiao["topo"] - margem)
                )
                direita = min(
                    largura, int(regiao["direita"] + margem)
                )
                base = min(
                    altura, int(regiao["base"] + margem)
                )

                if direita <= esquerda or base <= topo:
                    continue

                recorte = original.crop(
                    (esquerda, topo, direita, base)
                )

                if recorte.width < 700:
                    fator_recorte = min(
                        3.0, 700 / recorte.width
                    )
                    recorte = recorte.resize(
                        (
                            int(recorte.width * fator_recorte),
                            int(recorte.height * fator_recorte)
                        ),
                        Image.Resampling.LANCZOS
                    )

                recorte = ImageOps.grayscale(recorte)
                recorte = ImageOps.autocontrast(recorte)
                recorte = recorte.filter(ImageFilter.SHARPEN)

                caminho = temporario / f"regiao_{indice}.png"
                recorte.save(caminho, format="PNG")

                comando = [
                    "tesseract",
                    str(caminho),
                    "stdout",
                    "-l", idioma,
                    "--oem", "1",
                    "--psm", "7"
                ]

                try:
                    resultado = subprocess.run(
                        comando,
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                except subprocess.TimeoutExpired:
                    continue

                if resultado.returncode != 0:
                    continue

                texto = resultado.stdout.strip()

                if texto:
                    resultados.append(texto)

    return "\n".join(resultados)
