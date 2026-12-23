from PIL import Image, ImageDraw, ImageFont

from modulos.deteccao_objetos import detectar_objetos


IMAGEM = "imagens/teste_real_137.jpg"
SAIDA = "imagens/ultron_deteccoes.jpg"


def visualizar():
    imagem = Image.open(IMAGEM).convert("RGB")

    deteccoes = detectar_objetos(
        IMAGEM,
        limiar_confianca=0.05
    )

    desenho = ImageDraw.Draw(imagem)

    try:
        fonte = ImageFont.truetype(
            "/system/fonts/Roboto-Regular.ttf",
            45
        )
    except OSError:
        fonte = ImageFont.load_default()

    for item in deteccoes:
        esquerda, topo, direita, base = item["caixa"]

        texto = (
            f'{item["classe"]} '
            f'{item["confianca"]:.1%}'
        )

        desenho.rectangle(
            (esquerda, topo, direita, base),
            outline="red",
            width=12
        )

        desenho.text(
            (esquerda, max(0, topo - 55)),
            texto,
            fill="yellow",
            font=fonte
        )

    imagem.save(SAIDA)

    print("Imagem salva:", SAIDA)
    print("Total de detecções:", len(deteccoes))


if __name__ == "__main__":
    visualizar()
