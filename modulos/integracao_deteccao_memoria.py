from pathlib import Path

from modulos.deteccao_objetos import detectar_objetos
from modulos.memoria_visual import registrar_analise


def analisar_e_memorizar_objetos(
    caminho_imagem,
    limiar_confianca=0.25
):
    """
    Detecta objetos em uma imagem e registra o resultado
    na memória visual do ULTRON.
    """

    caminho = Path(caminho_imagem)

    if not caminho.is_file():
        return {
            "sucesso": False,
            "erro": "Arquivo de imagem não encontrado.",
            "deteccoes": [],
            "memoria_registrada": False
        }

    try:
        deteccoes = detectar_objetos(
            str(caminho),
            limiar_confianca=limiar_confianca
        )

        if not isinstance(deteccoes, list):
            raise TypeError(
                "O detector retornou um resultado inválido."
            )

        if deteccoes:
            objetos = []

            for deteccao in deteccoes:
                classe = deteccao["classe"]
                confianca = deteccao["confianca"] * 100

                objetos.append(
                    f"{classe} ({confianca:.1f}%)"
                )

            resposta = (
                "Objetos identificados pelo YOLOv8n: "
                + "; ".join(objetos)
            )
        else:
            resposta = (
                "Nenhum objeto foi detectado pelo YOLOv8n "
                f"com limiar de confiança de "
                f"{limiar_confianca:.2f}."
            )

        pergunta = (
            "Detecção de objetos na imagem: "
            f"{caminho.name}"
        )

        memoria_registrada = registrar_analise(
            pergunta,
            resposta
        )

        return {
            "sucesso": True,
            "arquivo": str(caminho),
            "quantidade": len(deteccoes),
            "deteccoes": deteccoes,
            "resposta": resposta,
            "memoria_registrada": bool(memoria_registrada)
        }

    except Exception as erro:
        return {
            "sucesso": False,
            "erro": str(erro),
            "deteccoes": [],
            "memoria_registrada": False
        }
